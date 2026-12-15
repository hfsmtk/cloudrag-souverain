"""API contract regressions for the RAG branch, isolated from model servers."""
from unittest.mock import Mock, patch
import httpx
import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import app
from app.rag import ask, REFUSAL
from app.services import get_services


@pytest.fixture
def api_client():
    services = Mock()
    services.s = Settings(users={
        'reader-test': {'name': 'reader', 'role': 'student', 'collections': ['cloud']},
        'admin-test': {'name': 'admin', 'role': 'admin', 'collections': ['cloud', 'enseignants']}})
    app.dependency_overrides[get_services] = lambda: services
    with TestClient(app) as client:
        yield client, services, {'Authorization': 'Bearer reader-test'}
    app.dependency_overrides.clear()


@pytest.mark.parametrize('value', ['', '   ', '\t\n ', ' a ', 'x' * 2001, None, 123])
def test_invalid_question_never_calls_rag(api_client, value):
    client, services, headers = api_client
    with patch('app.main.ask') as engine:
        response = client.post('/ask', headers=headers, json={'question': value})
    assert response.status_code == 422
    engine.assert_not_called()
    services.embed.assert_not_called()


def test_trimmed_question_is_sent_to_rag(api_client):
    client, services, headers = api_client
    with patch('app.main.ask', return_value={'answer': 'résultat de test', 'sources': []}) as engine:
        response = client.post('/ask', headers=headers, json={'question': ' \tExplique Kubernetes\n '})
    assert response.status_code == 200
    engine.assert_called_once_with(services, 'Explique Kubernetes', 'cloud', 5)


@pytest.mark.parametrize('top_k', [0, 9])
def test_top_k_bounds_are_enforced_before_rag(api_client, top_k):
    client, _, headers = api_client
    with patch('app.main.ask') as engine:
        response = client.post('/ask', headers=headers, json={'question': 'Explique le cloud', 'top_k': top_k})
    assert response.status_code == 422
    engine.assert_not_called()


def test_private_collection_is_never_queried_by_reader(api_client):
    client, services, headers = api_client
    with patch('app.main.ask') as engine:
        response = client.post('/ask', headers=headers, json={'question': 'Explique Kubernetes', 'collection': 'enseignants'})
    assert response.status_code == 403
    engine.assert_not_called()
    services.embed.assert_not_called()


def test_model_outage_is_reported_as_service_unavailable(api_client):
    client, _, headers = api_client
    with patch('app.main.ask', side_effect=httpx.ConnectError('private upstream details')):
        response = client.post('/ask', headers=headers, json={'question': 'Explique Kubernetes'})
    assert response.status_code == 503
    assert 'Moteur local indisponible' in response.json()['detail']
    assert 'private upstream details' not in response.text


def test_unknown_citation_returns_explicit_refusal_without_sources():
    services = Mock()
    services.s = Settings()
    services.embed.return_value = [[0.1, 0.2]]
    services.current.return_value = True
    services.point_path.return_value = '/collections/cloudrag/points/query'
    payload = {'document_id': 'cloud/course.txt', 'source': 'course.txt', 'page': None,
               'text': 'Le cloud fournit des ressources.', 'date': '2026-12-15'}
    def response(data):
        return httpx.Response(200, json=data, request=httpx.Request('POST', 'http://test'))
    services.http.post.side_effect = [response({'result': {'points': [{'payload': payload, 'score': .9}]}}),
        response({'message': {'content': '{"supported":true,"answer":"Fait inventé [99]","citations":[99]}'}})]
    result = ask(services, 'Explique le cloud', 'cloud', 5)
    assert result['refused'] is True and result['sources'] == [] and result['answer'] == REFUSAL
