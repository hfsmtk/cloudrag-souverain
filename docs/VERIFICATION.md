# Vérifications de la livraison — 15 décembre 2026

## Exécuté avec succès

| Vérification | Résultat observé | Portée |
|---|---|---|
| Tests backend sous Python 3.12 | **26 tests réussis** | Extraction TXT/DOCX et PDF de deux pages, découpage/recouvrement, jetons, autorisations des routes, formats et limites d’upload, citations invalides, filtrage collection, refus sans passages, exclusion des documents obsolètes, idempotence/reprise et nettoyage des suppressions |
| Compilation Python | Réussie | Syntaxe de l’API, du worker, des scripts et de l’évaluation |
| Build React/Vite | Réussi | Bundle de production ; Vite 6.4.6 |
| Audit npm | **0 vulnérabilité signalée** au moment du contrôle | Dépendances du frontend ; ne constitue pas un audit de tout le système |
| Tests de navigateur Chromium | Connexion, question, dialogue source, recherche documentaire, upload, confirmation de suppression et écran mobile validés | API simulée pour ces parcours ; aucune mesure du LLM |
| `docker compose config --quiet` | Réussi | Configuration normale et combinaison de préparation avec profil setup ; aucun conteneur lancé |
| `kubectl kustomize k8s` | Réussi | Rendu des ressources, namespace, ConfigMap, 6 Deployments, 5 Services et 3 PVC ; aucun apply au cluster |
| Rapport PDF | Généré et rendu pour revue visuelle | Rapport avec les cinq sections demandées ; absence de mesures réelles explicitée |
| CI GitHub de la base publiée | **Backend, frontend et images : succès** | [Exécution 49523241154](https://github.com/hfsmtk/cloudrag-souverain/actions/runs/49523241154), commit `37ff2dfe6fc1eea07c5965f907ee8622e0fed0a9` ; tests Python, builds React/Docker, Compose et validation kubeconform réussis |

Les dépendances Python du test ont été installées dans un répertoire de travail, en utilisant Python 3.12 et les bibliothèques du runtime. Certains téléchargements ont été interrompus puis repris avec les dépendances nécessaires explicitement installées. Le chemin d’installation recommandé au groupe demeure une venv Python 3.12 et `backend/requirements.txt`.

## À exécuter sur votre infrastructure

- Démarrage des images et ingestion avec MinIO/Qdrant/Ollama réels ; les images ont été construites avec succès dans la CI GitHub.
- Réponses du LLM et évaluation des 16 questions ; les refus et la fidélité sémantique ne sont pas validés par un test de format de citations.
- Persistance après redémarrage des conteneurs et des Pods.
- Installation Kubernetes, attribution des PV/PVC et téléchargement des modèles.
- Efficacité de la politique réseau avec un CNI compatible et fonctionnement hors ligne.
- Exécution du workflow CD sur le runner local ; la CI GitHub a été exécutée avec succès.

Le moteur Docker renvoie « Accès refusé » dans cette session. Aucun déploiement réel n’est déclaré à partir de la seule présence de manifestes. kubeconform a réussi dans la CI GitHub ; le rendu Kustomize a également été exécuté localement.

Les captures `docs/apercus/` montrent le frontend réellement rendu avec des données de test. Le modèle « fixture-ui » visible dans la capture de source est une fixture de test et non un modèle génératif utilisé.
