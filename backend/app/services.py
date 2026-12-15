import io
import json
from functools import lru_cache
import httpx
from minio import Minio
from minio.error import S3Error
from .config import Settings


class Services:
    def __init__(self, settings: Settings):
        self.s = settings
        self.http = httpx.Client(timeout=httpx.Timeout(240, connect=10))
        self.store = Minio(settings.minio_endpoint, access_key=settings.minio_access,
                           secret_key=settings.minio_secret, secure=False)

    def initialize(self):
        if not self.store.bucket_exists(self.s.bucket):
            try:
                self.store.make_bucket(self.s.bucket)
            except S3Error as exc:
                if exc.code not in ('BucketAlreadyOwnedByYou', 'BucketAlreadyExists'):
                    raise

    def request(self, method, path, **kwargs):
        response = self.http.request(method, self.s.qdrant_url + path, **kwargs)
        response.raise_for_status()
        return response.json()

    def embed(self, texts):
        response = self.http.post(self.s.ollama_url + '/api/embed', json={
            'model': self.s.embed_model, 'input': texts, 'truncate': False})
        response.raise_for_status()
        vectors = response.json()['embeddings']
        if len(vectors) != len(texts) or not vectors:
            raise ValueError('Nombre de vecteurs incorrect')
        return vectors

    def ensure_index(self, dimension):
        path = '/collections/' + self.s.vector_collection
        response = self.http.get(self.s.qdrant_url + path)
        if response.status_code == 404:
            self.request('PUT', path, json={'vectors': {'size': dimension, 'distance': 'Cosine'}})
            for key in ('collection', 'document_id', 'etag'):
                self.request('PUT', path + '/index', json={'field_name': key, 'field_schema': 'keyword'})
        else:
            response.raise_for_status()
            if response.json()['result']['config']['params']['vectors']['size'] != dimension:
                raise ValueError('Dimension incompatible ; recréer un index et réingérer après changement de modèle')

    def point_path(self, tail):
        return '/collections/' + self.s.vector_collection + '/points' + tail

    def delete_vectors(self, key, except_etag=None):
        filt = {'must': [{'key': 'document_id', 'match': {'value': key}}]}
        if except_etag:
            filt['must_not'] = [{'key': 'etag', 'match': {'value': except_etag}}]
        response = self.http.post(self.s.qdrant_url + self.point_path('/delete?wait=true'), json={'filter': filt})
        if response.status_code != 404:
            response.raise_for_status()

    def read(self, key):
        response = self.store.get_object(self.s.bucket, key)
        try:
            return response.read(self.s.max_bytes + 1)
        finally:
            response.close()
            response.release_conn()

    def state(self, key):
        try:
            return json.loads(self.read('_state/' + key + '.json'))
        except S3Error as exc:
            if exc.code in ('NoSuchKey', 'NoSuchObject'):
                return {}
            raise

    def put_state(self, key, value):
        data = json.dumps(value, ensure_ascii=False).encode()
        self.store.put_object(self.s.bucket, '_state/' + key + '.json', io.BytesIO(data), len(data),
                              content_type='application/json')

    def current(self, payload):
        try:
            obj = self.store.stat_object(self.s.bucket, payload['document_id'])
            state = self.state(payload['document_id'])
            return obj.etag == payload['etag'] and state.get('status') == 'indexed' and state.get('etag') == obj.etag
        except S3Error as exc:
            if exc.code in ('NoSuchKey', 'NoSuchObject'):
                return False
            raise


@lru_cache
def get_services():
    return Services(Settings())
