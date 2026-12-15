# Démonstration à trois — environ 12 minutes

## Préparation commune

Démarrer les services et télécharger les modèles avant la séance. Préparer un PDF du module autorisé et conserver les références des PR de chacune. Vérifier les cinq documents indexés, les jetons admin/student et les volumes. Ne pas projeter le contenu de `.env`.

## hfsmtk — 4 minutes

Expliquer MinIO, la collection cloud et le worker. Déposer un PDF, montrer le passage pending → processing → indexed, puis la source et la page. Expliquer taille/chevauchement et événements/scan de rattrapage. Montrer son commit ou sa PR et le test d’extraction qu’elle a exécuté. Discuter le cas du PDF scanné et de l’OCR local.

## Ayakmaiti — 4 minutes

Poser une question sur IaaS/PaaS/SaaS, ouvrir une citation et vérifier l’extrait. Poser une question hors corpus. Tester le jeton étudiant sur enseignants et expliquer le 403. Montrer son code de filtre, le format JSON du LLM et la validation des citations. Présenter les résultats réellement mesurés et une réponse imparfaite, si elle existe.

## yassmine-soufary — 4 minutes

Présenter le chat React et la bibliothèque sur écran large puis mobile. Expliquer Nginx et l’absence de clé cloud dans le frontend. Montrer les Pods, PVC et le workflow CI/CD réussi. Redémarrer un Pod puis retrouver un document pour illustrer la persistance. Expliquer le rôle du CNI dans le blocage des sorties et distinguer persistance, sauvegarde et haute disponibilité.

## Questions à maîtriser

Pourquoi bge-m3 ? Pourquoi un LLM 3B local ? Que signifie le score cosinus ? Pourquoi filtrer avant génération ? Pourquoi la validation d’un numéro de citation ne suffit-elle pas ? Comment traiter les événements manqués ? Pourquoi ne pas multiplier les workers sans verrou distribué ? Que se passe-t-il si la dimension des embeddings change ? Comment prouver que le corpus n’est pas envoyé à Internet ?

Terminer en indiquant clairement les limites observées et les améliorations prévues : SSO, OCR, reranking, métriques plus riches, sauvegardes et disponibilité.
