# Partie ingestion — correction et validation

Branche : `feature/ingestion-corpus`. Modifications préparées à la demande du groupe avec le compte hfsmtk ; ce périmètre est destiné à être étudié et présenté par la responsable ingestion.

## Correction

L'ancien extracteur DOCX concaténait la liste des paragraphes puis celle des tableaux. Il déplaçait donc un tableau placé entre deux explications. Le parcours séquentiel des éléments du corps DOCX conserve maintenant leur ordre. Les cellules restent séparées par ` | ` et les lignes par un saut de ligne. Les numéros de page ne sont pas inventés pour les DOCX.

## Tests exécutés

Python 3.12 : **34 tests réussis**, dont 8 nouveaux cas : ordre paragraphe/tableau/paragraphe, deux tableaux et paragraphe vide, BOM/accents/arabe, PDF de deux pages et provenance des segments, PDF sans texte et trois configurations de découpage. Les 26 tests de la base commune restent verts.

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests -q
```

Les PDF et DOCX de test sont générés en mémoire ; aucun support privé n'est publié. L'inventaire décrit uniquement les cinq fiches disponibles. Les supports officiels du module n'ont pas été fournis avec leur autorisation de diffusion.

## Essais réels restant à exécuter

Le moteur Docker de la session renvoie « Accès refusé » et `http://localhost:8080/api/health/ready` renvoie HTTP 404. Aucun essai MinIO/Qdrant/Ollama réel n'est donc déclaré. Après démarrage de la pile CloudRAG du README :

1. Déposer un PDF, un DOCX et un TXT temporaires, attendre « Indexé » puis contrôler texte et page d'une citation.
2. Arrêter le worker, déposer un fichier, redémarrer le worker et vérifier son rattrapage.
3. Compter les points avant/après un redémarrage avec le même document ; le nombre doit rester stable.
4. Supprimer uniquement le document temporaire créé pour cet essai et vérifier la disparition de ses points.

Ne pas assimiler ces étapes documentées à des essais déjà exécutés. Ne pas supprimer les volumes ni le corpus existant.
