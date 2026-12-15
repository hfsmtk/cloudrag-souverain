"""Real local RAG measurements; no external evaluator and no fabricated scores."""
import argparse
import csv
import json
import os
import statistics
from datetime import datetime, timezone
from pathlib import Path
import httpx

parser = argparse.ArgumentParser()
parser.add_argument('--url',default='http://localhost:8080/api')
parser.add_argument('--top-k',type=int,default=5)
parser.add_argument('--label',default='baseline')
args = parser.parse_args()
token = os.getenv('CLOUDRAG_TOKEN')
if not token:
    raise SystemExit('Définir CLOUDRAG_TOKEN avec un jeton local avant de lancer cette évaluation.')
root = Path(__file__).resolve().parent
questions = json.loads((root/'questions.json').read_text(encoding='utf-8'))
rows = []
with httpx.Client(timeout=360,headers={'Authorization':f'Bearer {token}'}) as client:
    for q in questions:
        response = client.post(args.url+'/ask',json={'question':q['question'],'collection':'cloud','top_k':args.top_k})
        response.raise_for_status()
        r = response.json()
        rows.append({**q,'result':r,'refusal_correct':r['refused']==q['refuse'],
                     'expected_source_cited':q['source'] in [s['source'] for s in r['sources']] if q['source'] else None,
                     'keyword_coverage':sum(k.casefold() in r['answer'].casefold() for k in q['keywords']) / len(q['keywords']) if q['keywords'] else None})
        print(q['id'],'refused=',r['refused'],'latency_ms=',r['latency_ms'])
latencies = sorted(row['result']['latency_ms'] for row in rows)
answerable = [r for r in rows if not r['refuse']]
unanswerable = [r for r in rows if r['refuse']]
summary = {'executed_at':datetime.now(timezone.utc).isoformat(),'label':args.label,'top_k':args.top_k,
    'n':len(rows),'answerable_n':len(answerable),'unanswerable_n':len(unanswerable),
    'expected_source_cited_rate':sum(r['expected_source_cited'] for r in answerable)/len(answerable),
    'correct_refusal_rate':sum(r['result']['refused'] for r in unanswerable)/len(unanswerable),
    'false_refusal_rate':sum(r['result']['refused'] for r in answerable)/len(answerable),
    'median_latency_ms':statistics.median(latencies),'p95_latency_ms':latencies[max(0, int(.95*len(latencies)+.999)-1)]}
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
out = root/'runs'/stamp; out.mkdir(parents=True,exist_ok=True)
(out/'results.json').write_text(json.dumps({'summary':summary,'cases':rows},ensure_ascii=False,indent=2),encoding='utf-8')
with (out/'human-review.csv').open('w',newline='',encoding='utf-8-sig') as stream:
    writer = csv.writer(stream); writer.writerow(['id','pertinence_0_2','fidelite_0_2','citations_0_2','hallucination_oui_non','commentaire'])
    writer.writerows([[r['id'],'','','','',''] for r in rows])
print(json.dumps(summary,ensure_ascii=False,indent=2)); print('Résultats locaux :',out)
