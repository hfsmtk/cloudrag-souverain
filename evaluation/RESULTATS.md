# Évaluation : état des résultats

Branche : `feature/api-rag`. Modifications préparées à la demande du groupe avec le compte hfsmtk ; les résultats ne sont pas attribués artificiellement à une autre membre.

## Validation logicielle exécutée

Python 3.12 : **49 tests réussis** (26 de base, 13 cas API/RAG, 10 cas du protocole d'évaluation). La compilation Python et `python evaluation/run.py --check` ont réussi ; les 16 questions sont valides.

Les cas API contrôlent le rejet des questions vides/blanches/non textuelles et trop longues, le nettoyage avant appel au RAG, les bornes de top-k, le refus d'accès à enseignants, l'erreur 503 et le rejet d'une citation inexistante. Ils simulent les services pour vérifier ces contrats.

Les tests d'évaluation vérifient les métriques avec des réponses de fixture, les identifiants dupliqués, le schéma du jeu, les catégories absentes et l'arrêt en cas d'erreur HTTP. Une catégorie absente produit `null`, pas une division par zéro ou un score de réussite inventé. Le mode `--check` n'appelle aucun modèle. Ces scores de fixture ne sont pas des mesures de qualité du LLM.

## Comparaison réelle top-k 3 / 5

| Configuration | Source attendue citée | Refus corrects | Faux refus | Médiane / p95 |
|---|---|---|---|---|
| top-k = 3 | Non mesuré | Non mesuré | Non mesuré | Non mesuré |
| top-k = 5 | Non mesuré | Non mesuré | Non mesuré | Non mesuré |

Blocage observé : le moteur Docker est inaccessible (« Accès refusé »), et le service existant sur localhost:8080 répond HTTP 404 sur `/api/health/ready`. Aucun jeton ou modèle de cette autre application n'a été récupéré. Il n'existe donc pas de réponse LLM réelle à présenter comme exemple correct ou problématique.

Après démarrage de la bonne pile et indexation des cinq fiches :

```powershell
$env:CLOUDRAG_TOKEN = "VOTRE_JETON_LOCAL"
python evaluation/run.py --label topk3 --top-k 3
python evaluation/run.py --label topk5 --top-k 5
```

Conserver le même matériel, corpus, modèle, seuil et découpage. Reporter les vrais résultats depuis `evaluation/runs/`, noter le matériel et les versions, puis remplir la grille humaine. Ajouter un exemple correct et un exemple d'échec seulement après observation. Les données brutes restent locales et ignorées par Git ; ne publier aucun extrait privé ni jeton.
