# Architecture

```mermaid
flowchart LR
  U[React : chat et bibliothèque] --> N[Nginx : /api]
  N --> A[FastAPI : jeton et ACL]
  A -->|Dépôt| M[(MinIO : documents)]
  M -->|Événements et scan de rattrapage| W[Worker unique]
  W --> X[PDF / DOCX / TXT → segments]
  X -->|Embeddings bge-m3| O[Ollama local]
  X --> Q[(Qdrant : vecteurs et métadonnées)]
  A -->|Question + filtre collection| Q
  A -->|Extraits + question| O
  O -->|JSON structuré| A
  A -->|Validation citations ou refus| U
```

## Ingestion

Chaque fichier est déposé sous `<collection>/<uuid>--<nom>`. Le dépôt direct dans MinIO accepte également `<collection>/<nom>`. Le worker écoute les créations et suppressions, puis réconcilie le contenu du bucket au démarrage et périodiquement. Les notifications raccourcissent l’attente ; le scan récupère les événements manqués. Une seule réplique du worker évite les traitements concurrents ; ce choix est explicite pour cette version pédagogique.

L’état persistant MinIO contient l’ETag, le statut, le nombre de segments et une empreinte des paramètres. Un traitement échoué est réessayé. Les points possèdent des identifiants UUID déterministes. Avant reconstruction, l’état devient pending et les anciens points sont retirés ; en cas d’échec, les résultats partiels ne sont pas consultables. Les changements de découpage déclenchent automatiquement une reconstruction. L’embedding est traité par lots de 16 passages pour limiter la mémoire.

Les PDF conservent leur numéro de page. DOCX et TXT portent `page: null`, car leur pagination n’est pas stable. Chaque segment conserve son texte, sa source, sa collection, son identifiant de document, son ETag, sa date et sa position. Les PDF sans texte sont refusés avec un message OCR. Le découpage travaille en caractères et respecte les pages ; sa longueur reste une approximation des tokens.

## Interrogation et citations

L’API vérifie le jeton puis la collection avant toute recherche. Qdrant utilise un filtre sur `collection`. Les points d’un document supprimé, modifié ou non complètement indexé sont écartés par vérification de l’objet et de son état. Les passages admissibles sont envoyés au LLM avec des numéros de source.

Le LLM retourne `answer`, `supported` et `citations`. L’API refuse si la recherche est vide, si le modèle indique une insuffisance ou si les numéros sont invalides ou incohérents. Une erreur d’infrastructure produit HTTP 503, sans inventer de réponse. La validation des numéros garantit leur correspondance aux passages fournis ; **elle ne prouve pas la fidélité sémantique de chaque phrase**, mesurée dans la grille humaine.

L’API ne transmet pas d’historique conversationnel. Cette décision évite d’introduire des réponses précédentes comme fausses sources ; les questions doivent être autonomes. La recherche hybride et le reranking sont des extensions possibles, facultatives dans le cahier des charges.

## Accès et souveraineté

Les jetons restent côté serveur dans une configuration locale. Le navigateur conserve son jeton dans sessionStorage ; il n’est pas placé dans les URL. Les téléchargements utilisent aussi une requête authentifiée. L’API bloque lecture, recherche, téléchargement et écriture pour les collections non autorisées. Seules les administratrices écrivent. Qdrant et MinIO ne sont pas exposés sur un port de l’hôte en mode normal.

Le LLM et les embeddings s’exécutent localement. Les documents ne sont pas utilisés pour télécharger les modèles ; la préparation réseau est distincte. Compose isole les services internes après préparation. Kubernetes nécessite un CNI appliquant réellement les NetworkPolicy pour assurer le blocage des sorties. Un test réseau et une revue de la configuration de l’établissement restent nécessaires avant d’affirmer la souveraineté d’un déploiement précis.

Le modèle reçoit des instructions explicites contre les injections dans les documents. Il n’exécute aucun outil, commande ou lien. Une injection peut néanmoins dégrader une réponse ; elle doit être incluse dans les essais adversariaux. Ne pas confondre consignes du document et demande de l’utilisateur.

## Références des interfaces

Les clients utilisent les API documentées : [Ollama embeddings](https://docs.ollama.com/api/embed), [Ollama chat](https://docs.ollama.com/api/chat), [Qdrant Query](https://api.qdrant.tech/api-reference/search/query-points/) et [SDK MinIO Python](https://minio-py.min.io/). Le schéma Qdrant indexe les champs de filtrage `collection`, `document_id` et `etag`.
