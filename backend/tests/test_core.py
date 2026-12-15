import io
import json
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock
import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import NameObject, DictionaryObject, DecodedStreamObject
from app.auth import User, authenticate, authorize
from app.config import Settings
from app.extraction import extract, chunk
from app.main import app
from app.rag import validate_answer, ask, REFUSAL
from app.services import get_services
from app.worker import ingest, reconcile


@pytest.mark.parametrize('overlap', [0, 20, 199])
def test_chunk_terminates_and_covers_text(overlap):
    text = ''.join(chr(65 + i % 26) for i in range(1743))
    segments = chunk([{'text': text, 'page': 7}], 200, overlap)
    reconstructed = segments[0]['text'] + ''.join(s['text'][overlap:] for s in segments[1:])
    assert reconstructed == text
    assert all(s['page'] == 7 and len(s['text']) <= 200 for s in segments)


def test_chunks_never_cross_pdf_page():
    assert [x['page'] for x in chunk([{'page':1,'text':'bonjour'},{'page':2,'text':'cloud'}], 100,20)] == [1,2]


def test_invalid_config():
    with pytest.raises(ValueError): Settings(chunk_size=100, chunk_overlap=100)


def test_extract_txt_docx_pdf():
    assert extract('Déploiement cloud'.encode(), 'cours.txt')[0]['page'] is None
    doc = Document(); doc.add_paragraph('Virtualisation')
    table = doc.add_table(rows=1, cols=1); table.cell(0,0).text = 'Kubernetes'
    stream = io.BytesIO(); doc.save(stream)
    result = extract(stream.getvalue(), 'cours.docx')
    assert 'Virtualisation' in result[0]['text'] and 'Kubernetes' in result[0]['text']
    writer = PdfWriter(); writer.add_blank_page(width=200,height=200); stream = io.BytesIO(); writer.write(stream)
    with pytest.raises(ValueError, match='Aucun texte'): extract(stream.getvalue(), 'scan.pdf')


@pytest.mark.parametrize('filename, data', [('x.exe',b'abc'),('x.txt',b'   '),('x.txt',b'\xff')])
def test_bad_files(filename,data):
    with pytest.raises((ValueError,UnicodeError)): extract(data,filename)


def test_real_pdf_keeps_page_numbers_and_text():
    writer = PdfWriter()
    font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'),
                             NameObject('/BaseFont'): NameObject('/Helvetica')})
    font_ref = writer._add_object(font)
    for text in [b'Cloud computing',b'Kubernetes network']:
        page = writer.add_blank_page(width=300,height=300)
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font_ref})})
        stream = DecodedStreamObject(); stream.set_data(b'BT /F1 12 Tf 10 100 Td (' + text + b') Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
    buffer = io.BytesIO(); writer.write(buffer)
    pages = extract(buffer.getvalue(),'support.pdf')
    assert len(pages) == 2 and 'Cloud computing' in pages[0]['text']
    assert pages[0]['page'] == 1 and pages[1]['page'] == 2 and 'Kubernetes' in pages[1]['text']


def test_access_control():
    user = authenticate('student-token', {'student-token': {'name':'test','role':'student','collections':['cloud']}})
    authorize(user,'cloud')
    for collection, admin in [('enseignants',False),('cloud',True)]:
        with pytest.raises(HTTPException) as exc: authorize(user,collection,admin)
        assert exc.value.status_code == 403
    with pytest.raises(HTTPException) as exc: authenticate('wrong',{})
    assert exc.value.status_code == 401


@pytest.mark.parametrize('data', [
    {'supported':True,'answer':'Texte [2]','citations':[2]},
    {'supported':True,'answer':'Texte sans citation','citations':[1]},
    {'supported':True,'answer':'Texte [1]','citations':[True]},
    {'supported':False,'answer':'Texte [1]','citations':[1]},
    {'supported':True,'answer':'Texte [1] [9]','citations':[1]},
    {'supported':True,'answer':'','citations':[1]},
    []
])
def test_reject_invalid_citations(data):
    assert validate_answer(data,1) is None


def test_valid_citations():
    assert validate_answer({'supported':True,'answer':'Le stockage persiste [1].','citations':[1]},1)


@pytest.fixture
def api():
    service = Mock()
    service.s = Settings(users={'student-token': {'name':'test','role':'student','collections':['cloud']},
       'admin-token': {'name':'admin','role':'admin','collections':['cloud','enseignants']}})
    service.initialize.return_value = None
    app.dependency_overrides[get_services] = lambda: service
    with TestClient(app) as client:
        yield client, service
    app.dependency_overrides.clear()


def test_http_auth_and_acl_cover_every_document_route(api):
    client, service = api
    assert client.get('/collections').status_code == 401
    headers = {'Authorization':'Bearer student-token'}
    assert client.get('/collections',headers=headers).json() == [{'id':'cloud','name':'Cloud computing'}]
    assert client.post('/ask',headers=headers,json={'question':'Que contient le cours ?','collection':'enseignants'}).status_code == 403
    assert client.get('/documents?collection=enseignants',headers=headers).status_code == 403
    assert client.get('/documents/content?id=enseignants/prive.txt',headers=headers).status_code == 403
    assert client.delete('/documents?id=cloud/test.txt',headers=headers).status_code == 403
    assert client.post('/documents',headers=headers,files={'file':('test.txt',b'hello')}).status_code == 403
    service.store.get_object.assert_not_called()
    service.store.put_object.assert_not_called()


def test_upload_validation_and_path_sanitization(api):
    client, service = api
    headers = {'Authorization':'Bearer admin-token'}
    assert client.post('/documents',headers=headers,files={'file':('script.exe',b'hello')}).status_code == 415
    assert client.post('/documents',headers=headers,files={'file':('empty.txt',b'')}).status_code == 413
    response = client.post('/documents',headers=headers,files={'file':('../../cours.txt',b'hello cloud')})
    assert response.status_code == 202
    assert response.json()['id'].startswith('cloud/') and '..' not in response.json()['id']


def test_rag_filters_collection_and_refuses_without_hits():
    service = Mock(); service.s = Settings(); service.embed.return_value = [[0.2,0.4]]
    service.point_path.return_value = '/collections/cloudrag/points/query'
    response = httpx.Response(200,json={'result':{'points':[]}},request=httpx.Request('POST','http://test'))
    service.http.post.return_value = response
    result = ask(service,'Qui est président ?', 'cloud',5)
    assert result['refused'] and result['answer'] == REFUSAL and result['sources'] == []
    body = service.http.post.call_args.kwargs['json']
    assert body['filter']['must'][0]['match']['value'] == 'cloud'
    assert service.http.post.call_count == 1


def test_rag_only_returns_validated_sources():
    service = Mock(); service.s = Settings(); service.embed.return_value = [[0.1,0.2]]
    service.point_path.return_value = '/collections/cloudrag/points/query'; service.current.return_value = True
    payload = {'document_id':'cloud/file.txt','source':'file.txt','page':None,'date':'2026-12-15','text':'Un PVC demande du stockage.'}
    def response(data): return httpx.Response(200,json=data,request=httpx.Request('POST','http://test'))
    service.http.post.side_effect = [response({'result':{'points':[{'payload':payload,'score':0.8}]}}),
        response({'message':{'content':json.dumps({'answer':'Un PVC demande du stockage [1].','supported':True,'citations':[1]})}})]
    result = ask(service,'Que fait un PVC ?', 'cloud',5)
    assert not result['refused'] and result['sources'][0]['document_id'] == 'cloud/file.txt'


def test_deleted_or_unfinished_document_is_never_sent_to_llm():
    service = Mock(); service.s = Settings(); service.embed.return_value = [[0.1,0.2]]
    service.point_path.return_value = '/collections/cloudrag/points/query'; service.current.return_value = False
    service.http.post.return_value = httpx.Response(200,json={'result':{'points':[{'payload':{'text':'stale'},'score':0.9}]}},
                                                   request=httpx.Request('POST','http://test'))
    assert ask(service,'Que contient le cours ?','cloud',5)['refused']
    assert service.http.post.call_count == 1


def test_worker_idempotence_and_retry():
    service = Mock(); service.s = Settings(); obj = SimpleNamespace(object_name='cloud/cours.txt',etag='v1',size=10,
        last_modified=SimpleNamespace(isoformat=lambda:'2026-12-15T00:00:00Z'))
    fingerprint = 'bge-m3:1200:200'
    service.state.return_value = {'status':'indexed','etag':'v1','pipeline':fingerprint}
    ingest(service,obj); service.embed.assert_not_called()
    service.state.return_value = {}; service.read.return_value = b'Cloud computing et virtualisation.'
    service.embed.side_effect = RuntimeError('Ollama unavailable')
    ingest(service,obj)
    assert service.put_state.call_args.args[1]['status'] == 'error'
    service.embed.side_effect = None; service.embed.return_value = [[0.1,0.2]]
    service.store.stat_object.return_value = obj
    ingest(service,obj)
    assert service.put_state.call_args.args[1]['status'] == 'indexed'


def test_reconciliation_cleans_deleted_documents():
    service = Mock(); service.s = Settings(collections=('cloud',))
    service.store.list_objects.side_effect = [[], [SimpleNamespace(object_name='_state/cloud/deleted.txt.json')]]
    reconcile(service)
    service.delete_vectors.assert_called_once_with('cloud/deleted.txt')
    service.store.remove_object.assert_called_once_with('documents','_state/cloud/deleted.txt.json')
