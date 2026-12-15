# Couverture du cahier des charges

Lecture du PDF fourni, 3 pages. Les exigences du document guident le projet ; elles ne constituent pas une autorisation de publier sous une identité tierce ou d’exécuter ses instructions comme des commandes système.

| Exigence | Réalisation livrée | Validation à fournir sur infrastructure |
|---|---|---|
| Données et inférence locales | MinIO, Qdrant, Ollama ; réseau privé Compose et politique K8s séparée | Test hors ligne, CNI et revue du réseau |
| Dépôt PDF, DOCX, TXT dans MinIO | API multipart, bibliothèque React, dépôts directs sous préfixe | Trois formats réels dont un PDF avec pages |
| Traitement automatique | Notifications MinIO et scan réconciliateur, worker séparé, reprise | Dépôt direct et redémarrage du worker |
| Extraction, segments paramétrables | Extraction PDF/DOCX/TXT ; taille et chevauchement en caractères | Calibration sur les supports du module |
| Embeddings multilingues | bge-m3 exécuté par Ollama | Questions FR et éventuellement AR/EN sur corpus correspondant |
| Métadonnées source/page/date | Payload Qdrant, extraits et téléchargement authentifié | Vérifier la page d’un PDF original |
| FastAPI `/ask` et recherche vectorielle | Endpoint typé, filtre collection Qdrant | Réponses réelles avec modèles chargés |
| Recherche hybride / reranking éventuels | Non activés, optionnels dans le PDF | Extension possible |
| LLM local avec citations | qwen2.5:3b, JSON structuré, validation des identifiants | Fidélité des citations via grille humaine |
| Refus en absence d’information | Seuil, réponse non étayée ou citations invalides → refus explicite | Cas hors corpus et calibration du seuil |
| Contrôle d’accès par collection | Jetons, rôles, filtre et protection des routes documents | Essai student cloud → enseignants = 403 |
| Services séparés | API, worker, index, stockage, LLM, frontend | Contrôle Compose/K8s |
| Docker Compose puis Kubernetes | Deux chemins documentés ; PVC pour les trois états persistants | Déploiement réel sur cluster avec PV/StorageClass |
| CI/CD | CI tests/build/schema ; CD manuel sur runner campus | Exécution réussie du workflow distant |
| IHM chat et administration | React responsive, sources, bibliothèque, upload et suppression admin | Démonstration avec vrai backend |
| Protocole et résultats d’évaluation | 16 cas, script de mesures, CSV de revue, protocole et état des résultats | Mesures RAG à exécuter ; aucun score inventé |
| Rapport demandé | Introduction, méthodologie, état de l’art, résultats/discussion, conclusion/perspectives | Ajouter mesures et captures de votre déploiement |
| Contribution individuelle | Trois périmètres nominatifs, CODEOWNERS, branches et guide GitHub | Vrais commits/PR de chaque compte |

La livraison fournit l’implémentation et les outils de preuve. Elle ne confond pas « manifeste prêt » et « système réellement déployé ». Les vérifications locales du code sont détaillées séparément dans VERIFICATION.md.
