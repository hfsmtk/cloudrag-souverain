# CloudRAG · Votre savoir, en local

Assistant RAG souverain pour la **documentation technique du module cloud computing**. React, FastAPI, MinIO, Qdrant et Ollama ; API et worker distincts ; déploiements Compose et Kubernetes ; interface de chat et bibliothèque ; contrôle d’accès par collection ; citations et refus explicite.

**État de livraison : code et configurations fournis.** Les vérifications réalisées sont consignées dans [VERIFICATION.md](docs/VERIFICATION.md). Un déploiement Kubernetes effectif et les mesures de qualité du LLM doivent être exécutés sur votre infrastructure. Les fiches du corpus sont pédagogiques, pas les supports officiels du cours.

## Groupe

| Membre | Compte | Responsabilité principale |
|---|---|---|
| 1 | [hfsmtk](https://github.com/hfsmtk) | Ingestion, extraction, découpage, MinIO, corpus |
| 2 | [Ayakmaiti](https://github.com/Ayakmaiti) | FastAPI, autorisations, Qdrant, génération et citations, évaluation |
| 3 | [yassmine-soufary](https://github.com/yassmine-soufary) | React, design, Compose, Kubernetes et CI/CD |

Le [guide des contributions](docs/GITHUB_EQUIPE.md) explique comment chacune pousse sa partie avec son identité réelle. Dépôt du groupe : [hfsmtk/cloudrag-souverain](https://github.com/hfsmtk/cloudrag-souverain). Les trois branches partent d’une base commune ; les contributions individuelles doivent correspondre à de vrais changements.

## Démarrage Docker Compose

Prévoir Docker Desktop démarré en mode conteneurs Linux, Docker Compose v2 et Python 3.12. **16 Go de RAM recommandés**, environ 15 Go de disque libres pour commencer, davantage pour le stockage du corpus. Le modèle 3B peut être lent sur CPU. Aucun service d’IA payant n’est nécessaire. La préparation télécharge des images et des modèles ; l’utilisation du corpus se fait ensuite localement.

Depuis ce dossier, dans PowerShell :

```powershell
python scripts/init_env.py
docker compose -f compose.yaml -f compose.setup.yaml up -d minio qdrant ollama
docker compose -f compose.yaml -f compose.setup.yaml --profile setup run --rm models
docker compose -f compose.yaml -f compose.setup.yaml down
docker compose up -d --build
```

Ne pas ajouter `-v` à `down` : cette option supprimerait les volumes. L’accès réseau temporaire de préparation est retiré lors du redémarrage avec `compose.yaml` seul. Les modèles restent dans le volume Ollama.

Ouvrir **http://localhost:8080**, puis utiliser un jeton du fichier `.env` : `AUTH_USERS_JSON` associe chaque jeton à un nom, un rôle et des collections. Les jetons ne s’affichent pas dans les logs du script. Les trois membres disposent d’un compte administratrice ; `etudiante` dispose uniquement de la collection `cloud` en lecture. Ne pas publier `.env`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe scripts/seed.py
docker compose logs -f worker
```

Le script importe les cinq fiches sans redéposer celles dont le nom existe déjà. Attendre le statut « Indexé » dans la bibliothèque. Vous pouvez ensuite ajouter vos vrais PDF/DOCX/TXT. Depuis MinIO, déposer directement sous `cloud/nom.pdf` ou `enseignants/nom.pdf` : le worker écoute les événements et rattrape les arrivées par scan toutes les 15 secondes. MinIO n’est pas exposé à l’hôte dans la configuration normale.

Exemples : « Quelles sont les différences entre IaaS, PaaS et SaaS ? », « Quelle différence entre PV et PVC ? », puis « Quel est le mot de passe Wi-Fi de l’établissement ? » pour tester un refus. Chaque demande est autonome ; l’interface affiche la conversation, mais l’API n’envoie pas d’historique au modèle.

## Développement et tests

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Pour l’API hors Docker, charger les paramètres `.env` dans votre environnement et rendre les dépendances locales accessibles sur les endpoints configurés. Le chemin normal de démonstration est Compose ; ne pas exposer les services sans autorisation.

```powershell
cd frontend
npm ci
npm run dev
npm run build
```

Le proxy Vite vise `127.0.0.1:8000`. En production, Nginx sert React et relaie `/api` vers FastAPI. Aucun CDN, police externe ou appel cloud n’est nécessaire au frontend. La documentation OpenAPI est accessible via `/api/docs` à travers Nginx.

## Livrables et documentation

- [Matrice de couverture du cahier des charges](docs/CONFORMITE.md)
- [Architecture et décisions techniques](docs/ARCHITECTURE.md)
- [Déploiement Kubernetes, persistance et CI/CD](docs/DEPLOIEMENT.md)
- [Répartition et contributions GitHub](docs/GITHUB_EQUIPE.md)
- [Rapport de projet](docs/RAPPORT.md)
- [Rapport PDF](Rapport_CloudRAG.pdf)
- [Protocole d’évaluation](evaluation/PROTOCOLE.md) et 16 questions reproductibles
- [Scénario de soutenance](docs/SOUTENANCE.md)
- [Vérifications de cette livraison](docs/VERIFICATION.md)

## Paramètres

`CHUNK_SIZE` et `CHUNK_OVERLAP` sont exprimés en caractères, pas en tokens. `MIN_SCORE` est un seuil cosinus initial à calibrer. `EMBED_MODEL=bge-m3` est multilingue, `CHAT_MODEL=qwen2.5:3b` est servi localement. Modifier la taille ou le chevauchement déclenche une réingestion par le worker. Changer de modèle d’embeddings nécessite de reconstruire un index cohérent, même si les dimensions sont identiques ; voir le guide de déploiement. `POLL_SECONDS` règle le scan de rattrapage. Le corps des requêtes n’est pas journalisé par l’application.

Ce projet pédagogique utilise une authentification par jetons statiques et un seul worker. Pour un service institutionnel, prévoir notamment SSO, TLS, gestion centralisée des secrets, sauvegardes testées, analyse des dépendances et supervision. Ces évolutions ne sont pas présentées comme déjà implémentées.
