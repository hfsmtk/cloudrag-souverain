# Partie React et déploiement — validations

Branche : `feature/react-devops`. Modifications préparées à la demande du groupe avec le compte hfsmtk ; aucune contribution n'est attribuée fictivement à yassmine-soufary.

## Modifications

La sélection entière est contrôlée avant le premier upload, aussi bien au sélecteur que par glisser-déposer : extensions PDF/DOCX/TXT sans distinction de casse, fichier non vide, maximum 20 Mio inclus. Le message d'erreur cite le fichier en cause. Le serveur conserve ses validations indépendantes.

En cas d'échec d'une question, « Réessayer » conserve la question et ses paramètres. Le message d'erreur précédent est remplacé sans dupliquer le message utilisateur. Un verrou immédiat empêche deux soumissions simultanées, y compris deux clics avant le prochain rendu React.

## Tests exécutés

- 13 tests Node : extensions, doubles extensions, fichiers vides, limite exacte de 20 Mio et dépassement, validation du lot entier.
- 5 tests de navigateur : sélection mixte bloquée avant upload ; glisser-déposer invalide/trop volumineux ; erreur 503 et double clic sur Réessayer ; absence d'actions d'écriture pour student et écran 390 px ; recherche, téléchargement et annulation de suppression.
- Construction React/Vite réussie.

Les tests du navigateur utilisent la vraie interface et une API simulée : les réponses, documents et latences des fixtures ne sont pas des résultats du moteur RAG. Le navigateur local est Chrome lancé par Playwright. La CI télécharge Chromium et exécute les mêmes tests sous Linux.

```powershell
cd frontend
npm ci
npm test
npx playwright install chromium
npm run test:ui
```

Pour utiliser un Chrome déjà installé, définir `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` avant `npm run test:ui`. Le serveur de test écoute seulement 127.0.0.1:4187 et s'arrête à la fin ; il ne remplace pas l'application sur 8080. `UI_TEST_PORT` permet de choisir un autre port libre.

## Infrastructure : observations réelles

- Docker : accès au moteur refusé dans cette session ; aucun conteneur CloudRAG n'a été démarré ou redémarré.
- Service existant sur localhost:8080 : HTTP 404 pour `/api/health/ready` ; il n'est pas considéré comme notre pile prête.
- Contexte Kubernetes courant : `minikube`. La lecture de `namespace/cloudrag` renvoie NotFound ; aucun déploiement CloudRAG dans ce namespace n'est revendiqué et aucun cluster existant n'est modifié.
- La configuration Compose et le rendu Kustomize sont vérifiés séparément ; leur validité ne constitue pas une preuve de déploiement.

Les statuts de la nouvelle CI sont à consulter dans Actions. Le protocole de tests réels après démarrage reste celui de DEPLOIEMENT.md : disponibilité API, ingestion, réponse sourcée, PVC attribués et persistance après redémarrage sans suppression des volumes. Le test réseau exige un CNI compatible. La construction d'une image en CI ne prouve ni le démarrage du cluster ni la fidélité du LLM.
