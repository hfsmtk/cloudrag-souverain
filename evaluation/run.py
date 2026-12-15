"""Real local RAG measurements; no external evaluator and no fabricated scores."""
import argparse
import csv
import json
import os
import statistics
from datetime import datetime, timezone
from pathlib import Path
import httpx

def load_questions(path):
    questions = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(questions, list) or not questions:
        raise ValueError('Le jeu doit contenir au moins une question.')
    seen = set()
    for q in questions:
        if not isinstance(q, dict) or not {'id', 'question', 'source', 'keywords', 'refuse'} <= q.keys():
            raise ValueError('Chaque cas exige id, question, source, keywords et refuse.')
        if not isinstance(q['id'], str) or not q['id'] or q['id'] in seen:
            raise ValueError('Les identifiants doivent être non vides et uniques.')
        seen.add(q['id'])
        if not isinstance(q['question'], str) or not 3 <= len(q['question'].strip()) <= 2000:
            raise ValueError('Question vide, trop courte ou trop longue.')
        if type(q['refuse']) is not bool:
            raise ValueError('refuse doit être un booléen.')
        if not isinstance(q['keywords'], list) or any(not isinstance(k, str) or not k.strip() for k in q['keywords']):
            raise ValueError('keywords doit contenir des chaînes non vides.')
        if (q['refuse'] and q['source'] is not None) or (not q['refuse'] and (not isinstance(q['source'], str) or not q['source'])):
            raise ValueError('Une question répondable exige une source ; un cas hors corpus utilise null.')
    return questions


def evaluate(client, questions, url, top_k):
    rows = []
    for q in questions:
        response = client.post(url.rstrip('/') + '/ask', json={
            'question': q['question'], 'collection': 'cloud', 'top_k': top_k})
        response.raise_for_status()
        result = response.json()
        rows.append({**q, 'result': result, 'refusal_correct': result['refused'] == q['refuse'],
            'expected_source_cited': q['source'] in [s['source'] for s in result['sources']] if q['source'] else None,
            'keyword_coverage': sum(k.casefold() in result['answer'].casefold() for k in q['keywords']) / len(q['keywords']) if q['keywords'] else None})
        print(q['id'], 'refused=', result['refused'], 'latency_ms=', result['latency_ms'])
    return rows


def summarize(rows, label, top_k):
    if not rows:
        raise ValueError('Aucune réponse mesurée ; impossible de produire des scores.')
    latencies = sorted(row['result']['latency_ms'] for row in rows)
    answerable = [row for row in rows if not row['refuse']]
    unanswerable = [row for row in rows if row['refuse']]
    return {'executed_at': datetime.now(timezone.utc).isoformat(), 'label': label, 'top_k': top_k,
        'n': len(rows), 'answerable_n': len(answerable), 'unanswerable_n': len(unanswerable),
        'expected_source_cited_rate': sum(r['expected_source_cited'] for r in answerable) / len(answerable) if answerable else None,
        'correct_refusal_rate': sum(r['result']['refused'] for r in unanswerable) / len(unanswerable) if unanswerable else None,
        'false_refusal_rate': sum(r['result']['refused'] for r in answerable) / len(answerable) if answerable else None,
        'median_latency_ms': statistics.median(latencies),
        'p95_latency_ms': latencies[max(0, int(.95 * len(latencies) + .999) - 1)]}


def main(argv=None):
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:8080/api')
    parser.add_argument('--top-k', type=int, choices=range(1, 9), default=5)
    parser.add_argument('--label', default='baseline')
    parser.add_argument('--questions', type=Path, default=root / 'questions.json')
    parser.add_argument('--check', action='store_true', help='Valider le jeu sans appeler de modèle')
    args = parser.parse_args(argv)
    try:
        questions = load_questions(args.questions)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.check:
        print(f'{len(questions)} cas valides ; aucun appel au LLM ni score généré.')
        return
    token = os.getenv('CLOUDRAG_TOKEN')
    if not token:
        parser.error('Définir CLOUDRAG_TOKEN avec un jeton local avant cette évaluation.')
    try:
        with httpx.Client(timeout=360, headers={'Authorization': f'Bearer {token}'}) as client:
            rows = evaluate(client, questions, args.url, args.top_k)
    except httpx.HTTPError as exc:
        parser.error(f'Évaluation interrompue ({type(exc).__name__}) ; aucun résultat complet enregistré.')
    summary = summarize(rows, args.label, args.top_k)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = root / 'runs' / stamp
    out.mkdir(parents=True, exist_ok=False)
    (out / 'results.json').write_text(json.dumps({'summary': summary, 'cases': rows}, ensure_ascii=False, indent=2), encoding='utf-8')
    with (out / 'human-review.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.writer(stream)
        writer.writerow(['id', 'pertinence_0_2', 'fidelite_0_2', 'citations_0_2', 'hallucination_oui_non', 'commentaire'])
        writer.writerows([[row['id'], '', '', '', '', ''] for row in rows])
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print('Résultats locaux :', out)


if __name__ == '__main__':
    main()
