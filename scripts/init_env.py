"""Generate local credentials. Never commit .env or share tokens in screenshots."""
import argparse
import json
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--k8s', action='store_true', help='Write a Secret manifest from existing .env')
args = parser.parse_args()
env = ROOT / '.env'
if args.k8s:
    if not env.exists():
        raise SystemExit('Générer .env avant le Secret Kubernetes')
    values = dict(line.split('=', 1) for line in env.read_text(encoding='utf-8').splitlines()
                  if line and not line.startswith('#'))
    secret = {'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'name': 'cloudrag-secrets', 'namespace': 'cloudrag'},
              'type': 'Opaque', 'stringData': {k: values[k] for k in
                  ['MINIO_ROOT_USER', 'MINIO_ROOT_PASSWORD', 'AUTH_USERS_JSON']}}
    (ROOT / 'secrets.local.json').write_text(json.dumps(secret, indent=2), encoding='utf-8')
    print('Secret créé : secrets.local.json (exclu de Git).')
else:
    if env.exists():
        raise SystemExit('.env existe déjà : aucun secret remplacé.')
    users = {}
    for name in ['hfsmtk', 'Ayakmaiti', 'yassmine-soufary', 'etudiante']:
        users[secrets.token_urlsafe(32)] = {'name': name, 'role': 'student' if name == 'etudiante' else 'admin',
                                         'collections': ['cloud'] if name == 'etudiante' else ['cloud', 'enseignants']}
    content = (ROOT / '.env.example').read_text(encoding='utf-8').splitlines()
    replacements = {'MINIO_ROOT_PASSWORD': secrets.token_urlsafe(36), 'AUTH_USERS_JSON': json.dumps(users, separators=(',', ':'))}
    env.write_text('\n'.join(k.split('=', 1)[0] + '=' + replacements[k.split('=', 1)[0]]
                   if '=' in k and k.split('=', 1)[0] in replacements else k for k in content) + '\n', encoding='utf-8')
    print('.env créé. Ouvrir ce fichier localement pour retrouver les jetons par nom. Ne pas le pousser.')
