# Répartition et travail individuel sur GitHub

La notation inclut l’historique Git et l’explication du travail. Les fichiers préparés ici constituent une base commune à étudier, adapter et tester. Ne pas créer de commits avec le nom ou l’adresse d’une autre personne. Chacune pousse elle-même sa contribution depuis son compte. Aucun commit artificiellement attribué n’a été créé dans la livraison.

| Compte | Branche suggérée | Périmètre | Démonstration individuelle |
|---|---|---|---|
| hfsmtk | `feature/ingestion-corpus` | `backend/app/extraction.py`, `worker.py`, `corpus/` et tests ingestion | Dépôt, traitement automatique, reprise d’un échec, métadonnées et suppression |
| Ayakmaiti | `feature/api-rag` | `config.py`, `auth.py`, `services.py`, `rag.py`, `main.py`, tests API et `evaluation/` | Recherche filtrée, réponse sourcée, refus et accès 403 |
| yassmine-soufary | `feature/react-devops` | `frontend/`, `compose*.yaml`, `k8s/`, `.github/` | Chat, bibliothèque, persistance, pipeline et déploiement |

Le rapport, les questions d’évaluation et la soutenance sont relus à trois. Membre 3 porte le déploiement, mais les autres doivent comprendre le trajet de leurs données. Répartir les modifications de fichiers communs avant de coder et utiliser des PR courtes.

## Créer le dépôt

Le dépôt retenu est **https://github.com/hfsmtk/cloudrag-souverain**. La propriétaire pourra inviter les deux autres dans Settings → Collaborators. Les liens Ayakmaiti/Ayakmaiti et yassmine-soufary/yassmine-soufary transmis au départ désignent des dépôts de profil.

Deux modes honnêtes sont possibles :

1. Importer l’ensemble comme **base fournie**, puis chacune crée des améliorations réelles, des tests ou une intégration sur sa branche. C’est le mode recommandé pour conserver un projet fonctionnel dès le départ.
2. Initialiser seulement la documentation commune, puis intégrer les trois périmètres depuis leurs branches, en convenant ensemble des fichiers partagés et de l’ordre des PR. Les pipelines peuvent échouer tant que tous les composants ne sont pas intégrés.

## Import de la base commune

Depuis la racine `cloudrag`, la responsable du dépôt exécute, avec sa propre identité :

```powershell
git init -b main
git config user.name "VOTRE NOM"
git config user.email "VOTRE ADRESSE GITHUB OU NOREPLY"
git add .
git status
git commit -m "chore: importer la base commune CloudRAG"
git remote add origin https://github.com/hfsmtk/cloudrag-souverain.git
git push -u origin main
```

Vérifier avant le commit que `.env`, les jetons, le corpus privé et les résultats locaux ne sont pas suivis. Les fiches pédagogiques fournies peuvent être versionnées ; les supports de cours privés ne doivent pas être ajoutés sans autorisation.

## Contributions de chacune

Chacune clone le dépôt, configure **son** identité, crée sa branche et fait un travail réel. Exemple pour hfsmtk :

```powershell
git clone https://github.com/hfsmtk/cloudrag-souverain.git
cd cloudrag-souverain
git config user.name "VOTRE NOM"
git config user.email "VOTRE ADRESSE GITHUB OU NOREPLY"
git switch -c feature/ingestion-corpus
# Modifier et tester les fichiers de sa partie.
git add backend/app/extraction.py backend/app/worker.py corpus
git diff --cached --stat
git commit -m "feat(ingestion): décrire le changement réellement réalisé"
git push -u origin feature/ingestion-corpus
```

Ayakmaiti et yassmine-soufary utilisent leurs branches et leurs chemins du tableau. Si la base est déjà importée, un commit nécessite de vrais changements : ajouter les mêmes fichiers inchangés ne constitue pas une contribution. Ouvrir ensuite une Pull Request vers `main` et demander la revue d’une autre membre. Le fichier CODEOWNERS facilite l’attribution des revues.

## Organisation concrète des améliorations

- hfsmtk : importer et documenter le vrai corpus du cours autorisé, vérifier les PDF/DOCX, expérimenter deux découpages et documenter leurs effets.
- Ayakmaiti : exécuter les 16 cas, corriger les réponses ou refus problématiques, calibrer le seuil et vérifier les accès par collection.
- yassmine-soufary : déployer sur la machine choisie, vérifier l’interface sur mobile, collecter les captures réelles et faire fonctionner le runner local.

Configurer les règles de branche : PR obligatoire, au moins une approbation et vérifications CI obligatoires. CODEOWNERS seul ne protège pas `main`. Ne pas exécuter de PR non fiable sur le runner de déploiement.

Pour la preuve de contribution, conserver les liens des PR, les checks et les commits ; utiliser `git shortlog -sn --all` comme vue d’ensemble, sans confondre nombre de commits et qualité du travail.
