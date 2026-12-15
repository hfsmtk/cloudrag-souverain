# Publication GitHub

Dépôt du groupe : https://github.com/hfsmtk/cloudrag-souverain

Les sources constituent une base commune préparée dans cette session, publiée avec la connexion autorisée de **hfsmtk**, sans attribuer fictivement de commits aux autres membres. Trois branches sont prévues : `feature/ingestion-corpus` pour hfsmtk, `feature/api-rag` pour Ayakmaiti et `feature/react-devops` pour yassmine-soufary.

Le gestionnaire d’identifiants Git local a refusé l’accès pendant la préparation ; la connexion GitHub de ChatGPT permet la publication par le service GitHub. Aucun secret de cette connexion n’est placé dans le code. Le fichier `.env`, les dépendances installées et les caches sont exclus de la publication.

Pour travailler depuis votre terminal habituel :

```powershell
git clone https://github.com/hfsmtk/cloudrag-souverain.git
cd cloudrag-souverain
git switch feature/ingestion-corpus
# Faire une modification réelle, la tester, puis la commiter et la pousser.
```

Chaque membre modifie et teste sa partie puis pousse ses propres commits. Le guide GITHUB_EQUIPE.md décrit les périmètres. La propriétaire doit donner l’accès en écriture aux deux autres dans Settings → Collaborators si elles n’ont pas encore cet accès. CODEOWNERS ne remplace pas les permissions GitHub. Consulter Actions pour le statut réel de la CI ; le déploiement exige un runner campus, un cluster, les secrets et les modèles préparés localement.
