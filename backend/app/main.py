import io
import logging
import uuid
from pathlib import PurePosixPath
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator
from minio.error import S3Error
from .auth import User, authenticate, authorize
from .services import get_services, Services
from .extraction import SUPPORTED
from .rag import ask

app = FastAPI(title='CloudRAG · API souveraine', version='1.0.0')
bearer = HTTPBearer(auto_error=False)
log = logging.getLogger('api')


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                 s: Services = Depends(get_services)):
    return authenticate(credentials.credentials if credentials else '', s.s.users)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    collection: str = 'cloud'
    top_k: int = Field(default=5, ge=1, le=8)

    @field_validator('question', mode='before')
    @classmethod
    def trim_question(cls, value):
        # Keep non-strings unchanged so Pydantic can report a proper type error.
        # The Field length checks run after trimming, before calling the RAG.
        return value.strip() if isinstance(value, str) else value


@app.get('/health/live')
def live():
    return {'status': 'ok'}


@app.get('/health/ready')
def ready(s: Services = Depends(get_services)):
    try:
        s.initialize()
        s.http.get(s.s.qdrant_url + '/readyz', timeout=5).raise_for_status()
        response = s.http.get(s.s.ollama_url + '/api/tags', timeout=5)
        response.raise_for_status()
        names = {x['name'] for x in response.json()['models']}
        if any(m not in names and m + ':latest' not in names for m in [s.s.embed_model, s.s.chat_model]):
            raise ValueError('Modèles non chargés')
        return {'status': 'ready'}
    except Exception:
        raise HTTPException(503, 'Stockage, index ou modèles non disponibles')


@app.get('/me')
def me(user: User = Depends(current_user)):
    return user


@app.get('/collections')
def collections(user: User = Depends(current_user)):
    return [{'id': c, 'name': 'Cloud computing' if c == 'cloud' else 'Espace enseignants'} for c in user.collections]


@app.post('/ask')
def question(body: Question, user: User = Depends(current_user), s: Services = Depends(get_services)):
    authorize(user, body.collection)
    try:
        return ask(s, body.question, body.collection, body.top_k)
    except Exception:
        log.exception('Échec RAG')
        raise HTTPException(503, 'Moteur local indisponible. Vérifiez les services et les modèles.')


@app.get('/documents')
def documents(collection: str = 'cloud', user: User = Depends(current_user), s: Services = Depends(get_services)):
    authorize(user, collection)
    try:
        s.initialize()
        result = []
        for obj in s.store.list_objects(s.s.bucket, prefix=collection + '/', recursive=True):
            if obj.is_dir:
                continue
            state = s.state(obj.object_name)
            result.append({'id': obj.object_name, 'name': obj.object_name.split('/')[-1].split('--', 1)[-1],
                'size': obj.size, 'date': obj.last_modified.isoformat(), 'status': state.get('status', 'pending')
                if state.get('etag') in (None, obj.etag) else 'pending',
                'chunks': state.get('chunks', 0), 'error': state.get('error')})
        return result
    except Exception:
        raise HTTPException(503, 'Stockage local indisponible')


@app.post('/documents', status_code=202)
def upload(collection: str = 'cloud', file: UploadFile = File(...), user: User = Depends(current_user),
           s: Services = Depends(get_services)):
    authorize(user, collection, admin=True)
    name = PurePosixPath((file.filename or '').replace('\\', '/')).name
    if PurePosixPath(name).suffix.lower() not in SUPPORTED:
        raise HTTPException(415, 'Utilisez PDF, DOCX ou TXT')
    if len(name) > 180 or any(ord(c) < 32 for c in name):
        raise HTTPException(400, 'Nom de fichier invalide')
    data = file.file.read(s.s.max_bytes + 1)
    if not data or len(data) > s.s.max_bytes:
        raise HTTPException(413, 'Le fichier doit contenir entre 1 octet et 20 Mio')
    key = f'{collection}/{uuid.uuid4()}--{name}'
    try:
        s.initialize()
        s.store.put_object(s.s.bucket, key, io.BytesIO(data), len(data), content_type='application/octet-stream')
    except Exception:
        raise HTTPException(503, 'Dépôt impossible ; stockage indisponible')
    return {'id': key, 'status': 'pending'}


def check_key(key, user, admin=False):
    parts = key.split('/')
    if len(parts) != 2 or parts[1] in ('', '.', '..'):
        raise HTTPException(400, 'Identifiant de document invalide')
    authorize(user, parts[0], admin)


@app.get('/documents/content')
def content(id: str, user: User = Depends(current_user), s: Services = Depends(get_services)):
    check_key(id, user)
    try:
        data = s.read(id)
    except S3Error as exc:
        if exc.code in ('NoSuchKey', 'NoSuchObject'):
            raise HTTPException(404, 'Document introuvable')
        raise HTTPException(503, 'Stockage indisponible')
    filename = id.split('/')[-1].split('--', 1)[-1]
    from urllib.parse import quote
    return Response(data, media_type='application/octet-stream', headers={
        'Content-Disposition': "attachment; filename*=UTF-8''" + quote(filename, safe='')})


@app.delete('/documents', status_code=204)
def delete(id: str, user: User = Depends(current_user), s: Services = Depends(get_services)):
    check_key(id, user, admin=True)
    try:
        s.store.remove_object(s.s.bucket, id)
        s.delete_vectors(id)
    except Exception:
        raise HTTPException(503, 'Suppression incomplète ; le worker réessaiera automatiquement')
