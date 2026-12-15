import logging
import threading
import time
import uuid
from urllib.parse import unquote_plus
from datetime import datetime, timezone
from minio.error import S3Error
from .services import get_services
from .extraction import extract, chunk, SUPPORTED

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
log = logging.getLogger('ingestion')


def ingest(s, obj):
    key = obj.object_name
    previous = s.state(key)
    fingerprint = f'{s.s.embed_model}:{s.s.chunk_size}:{s.s.chunk_overlap}'
    if (previous.get('etag') == obj.etag and previous.get('pipeline') == fingerprint
            and previous.get('status') == 'indexed'):
        return
    s.put_state(key, {'status': 'processing', 'etag': obj.etag})
    try:
        if obj.size > s.s.max_bytes:
            raise ValueError('Document supérieur à 20 Mio')
        data = s.read(key)
        if len(data) > s.s.max_bytes:
            raise ValueError('Document supérieur à 20 Mio')
        segments = chunk(extract(data, key, s.s.max_text_chars), s.s.chunk_size, s.s.chunk_overlap)
        timestamp = datetime.now(timezone.utc).isoformat()
        dimension = None
        for offset in range(0, len(segments), 16):
            batch = segments[offset:offset + 16]
            vectors = s.embed([c['text'] for c in batch])
            if dimension is None:
                dimension = len(vectors[0])
                s.ensure_index(dimension)
            points = []
            for c, vector in zip(batch, vectors, strict=True):
                identity = f'{key}:{obj.etag}:{fingerprint}:{c["index"]}'
                points.append({'id': str(uuid.uuid5(uuid.NAMESPACE_URL, identity)), 'vector': vector,
                    'payload': {**c, 'document_id': key, 'collection': key.split('/')[0],
                      'source': key.split('/')[-1].split('--', 1)[-1], 'etag': obj.etag,
                      'date': obj.last_modified.isoformat(), 'indexed_at': timestamp}})
            s.request('PUT', s.point_path('?wait=true'), json={'points': points})
        if s.store.stat_object(s.s.bucket, key).etag != obj.etag:
            raise ValueError('Document modifié pendant son indexation ; nouvel essai automatique')
        # Reindex changes delete all points before this ingestion (see reconcile).
        s.delete_vectors(key, except_etag=obj.etag)
        s.put_state(key, {'status': 'indexed', 'etag': obj.etag, 'chunks': len(segments),
                         'pipeline': fingerprint, 'indexed_at': timestamp})
        log.info('Document indexé : %d segments', len(segments))
    except Exception as exc:
        s.put_state(key, {'status': 'error', 'etag': obj.etag, 'error': str(exc)[:240] if isinstance(exc, ValueError)
                        else 'Échec ingestion ; consulter les journaux du worker'})
        log.exception('Échec ingestion (%s)', type(exc).__name__)


def reconcile(s):
    # Single worker replica; periodic full scan recovers missed events and restarts.
    for collection in s.s.collections:
        objects = {o.object_name: o for o in s.store.list_objects(s.s.bucket, prefix=collection + '/', recursive=True)
                   if not o.is_dir and any(o.object_name.lower().endswith(e) for e in SUPPORTED)}
        for key, obj in objects.items():
            state = s.state(key)
            fingerprint = f'{s.s.embed_model}:{s.s.chunk_size}:{s.s.chunk_overlap}'
            if state.get('status') != 'indexed' or state.get('etag') != obj.etag or state.get('pipeline') != fingerprint:
                # Make stale chunks invisible before rebuilding, including config changes.
                s.put_state(key, {'status': 'pending', 'etag': obj.etag})
                s.delete_vectors(key)
            ingest(s, obj)
        for obj in s.store.list_objects(s.s.bucket, prefix='_state/' + collection + '/', recursive=True):
            key = obj.object_name[len('_state/'):-len('.json')]
            if key not in objects:
                s.delete_vectors(key)
                s.store.remove_object(s.s.bucket, obj.object_name)


def events(s, wake):
    while True:
        try:
            with s.store.listen_bucket_notification(s.s.bucket, events=['s3:ObjectCreated:*', 's3:ObjectRemoved:*']) as stream:
                for event in stream:
                    if any(not unquote_plus(r.get('s3', {}).get('object', {}).get('key', '')).startswith('_state/')
                           for r in event.get('Records', [])):
                        wake.set()
        except Exception:
            log.warning('Flux événements indisponible ; réconciliation périodique active')
            time.sleep(10)


def main():
    s = get_services()
    wake = threading.Event()
    initialized = False
    while True:
        try:
            s.initialize()
            if not initialized:
                threading.Thread(target=events, args=(s, wake), daemon=True).start()
                initialized = True
            reconcile(s)
        except Exception:
            log.exception('Services indisponibles ; nouvel essai automatique')
        wake.wait(s.s.poll_seconds)
        wake.clear()


if __name__ == '__main__':
    main()
