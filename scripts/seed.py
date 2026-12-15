"""Upload the included corpus through the authenticated API."""
import argparse
import json
import os
from pathlib import Path
import httpx

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://localhost:8080/api')
args = parser.parse_args()
token = os.getenv('CLOUDRAG_TOKEN')
if not token:
    values = dict(line.split('=', 1) for line in (root / '.env').read_text(encoding='utf-8').splitlines()
                  if line and not line.startswith('#'))
    token = next(k for k, v in json.loads(values['AUTH_USERS_JSON']).items() if v['role'] == 'admin')
with httpx.Client(timeout=60, headers={'Authorization': f'Bearer {token}'}) as client:
    response = client.get(args.url + '/documents?collection=cloud')
    response.raise_for_status()
    names = {d['name'] for d in response.json()}
    for file in sorted((root / 'corpus').glob('*.txt')):
        if file.name in names:
            print('Déjà présent :', file.name)
            continue
        with file.open('rb') as stream:
            response = client.post(args.url + '/documents?collection=cloud', files={'file': (file.name, stream, 'text/plain')})
        response.raise_for_status()
        print('Déposé :', file.name)
