"""Deterministic checks of metric calculations, not measurements of an LLM."""
import importlib.util
import json
from pathlib import Path
import httpx
import pytest

spec = importlib.util.spec_from_file_location('cloudrag_evaluation', Path(__file__).resolve().parents[2] / 'evaluation/run.py')
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)


def case(id='q1', refuse=False):
    return {'id': id, 'question': 'Explique le cloud', 'source': None if refuse else 'course.txt',
            'keywords': [] if refuse else ['cloud'], 'refuse': refuse}


@pytest.mark.parametrize('cases', [[], [case(), case()], [{**case(), 'question': '   '}],
    [{**case(), 'refuse': 'false'}], [{**case(), 'source': None}]])
def test_invalid_dataset_is_rejected(tmp_path, cases):
    file = tmp_path / 'questions.json'
    file.write_text(json.dumps(cases), encoding='utf-8')
    with pytest.raises(ValueError):
        evaluation.load_questions(file)


def test_evaluation_preserves_top_k_and_computes_metrics():
    calls = []
    def respond(request):
        calls.append(json.loads(request.content))
        refused = len(calls) == 2
        return httpx.Response(200, json={'answer': 'Information absente' if refused else 'Le CLOUD [1]',
            'refused': refused, 'sources': [] if refused else [{'source': 'course.txt'}],
            'latency_ms': 200 if refused else 100})
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        rows = evaluation.evaluate(client, [case(), case('q2', True)], 'http://local/api/', 3)
    summary = evaluation.summarize(rows, 'fixture-only', 3)
    assert all(c['top_k'] == 3 and c['collection'] == 'cloud' for c in calls)
    assert summary['expected_source_cited_rate'] == summary['correct_refusal_rate'] == 1
    assert summary['false_refusal_rate'] == 0
    assert summary['median_latency_ms'] == 150 and summary['p95_latency_ms'] == 200
    assert rows[0]['keyword_coverage'] == 1


def test_single_category_produces_null_for_unmeasurable_rate():
    row = {**case('q1', True), 'result': {'refused': True, 'latency_ms': 42}, 'expected_source_cited': None}
    result = evaluation.summarize([row], 'fixture-only', 5)
    assert result['expected_source_cited_rate'] is None
    assert result['false_refusal_rate'] is None and result['correct_refusal_rate'] == 1


def test_empty_run_never_produces_scores():
    with pytest.raises(ValueError, match='Aucune réponse'):
        evaluation.summarize([], 'empty', 5)


def test_service_error_stops_evaluation_instead_of_fabricating_result():
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(503))) as client:
        with pytest.raises(httpx.HTTPStatusError):
            evaluation.evaluate(client, [case()], 'http://local/api', 5)


def test_check_mode_does_not_require_token_or_call_network(monkeypatch, capsys):
    monkeypatch.delenv('CLOUDRAG_TOKEN', raising=False)
    evaluation.main(['--check'])
    assert '16 cas valides' in capsys.readouterr().out
