# CloudRAG — Assistant RAG souverain pour le module cloud computing

Projet 5 · Cloud & IA

**Groupe : hfsmtk, Ayakmaiti, yassmine-soufary**

**Date : 15 décembre 2026**
**Statut : rapport technique de l’implémentation livrée ; résultats du déploiement et du LLM à compléter après exécution sur l’infrastructure du groupe.**

## Résumé

Ce projet propose un assistant de consultation de documentation technique en cloud computing, fondé sur une architecture Retrieval-Augmented Generation (RAG). Les documents restent dans MinIO ; un worker extrait leur texte et indexe des embeddings multilingues dans Qdrant ; FastAPI contrôle les accès, recherche les passages et appelle un modèle de langage local via Ollama. Une interface React présente les réponses et les sources, ainsi qu’une bibliothèque administrable. Les configurations Docker Compose, Kubernetes et GitHub Actions accompagnent le code. Le protocole distingue validation logicielle, qualité des réponses et preuves de souveraineté du déploiement. Aucun score de qualité n’est déclaré sans mesure réelle.

Mots-clés : cloud computing, RAG, souveraineté, MinIO, Qdrant, Ollama, Kubernetes.

## 1. Introduction

Les supports d’un module de cloud computing regroupent des concepts, des procédures et des configurations répartis entre plusieurs fichiers. Retrouver une réponse précise dans ces documents peut être long, surtout lorsque les notions sont liées : virtualisation, conteneurs, orchestration, réseau et stockage. Un assistant conversationnel peut faciliter cette consultation, à condition de respecter la confidentialité des supports et de permettre de vérifier ses réponses.

L’objectif est de construire un système RAG entièrement hébergé localement. La génération doit être fondée sur le corpus, fournir des sources consultables et refuser une question lorsque les documents ne suffisent pas. Le système doit aussi distinguer les collections accessibles à chaque utilisatrice, séparer les services et préparer le déploiement Kubernetes avec stockage persistant et CI/CD.

Le cas d’usage retenu est la documentation technique du module cloud computing. Le corpus initial livré comprend cinq fiches originales en français. Elles servent à démarrer la démonstration ; les supports officiels autorisés du module doivent ensuite enrichir ou remplacer ce corpus. Cette distinction évite d’attribuer au cours de l’établissement des contenus qui n’en proviennent pas.

Les contributions principales sont un pipeline récupérable après interruption, un contrôle d’accès appliqué avant la recherche et aux routes documentaires, une validation structurée des citations, une interface React et une procédure de déploiement en deux phases : préparation réseau puis exploitation locale.

## 2. Méthodologie adoptée

### 2.1 Analyse des besoins

Le cahier des charges est traduit en une matrice reliant chaque exigence à un composant et à une preuve attendue. Les exigences obligatoires sont distinguées des options, notamment recherche hybride et reranking. Le dépôt, l’indexation, l’interrogation, la consultation des sources et les permissions constituent les parcours prioritaires. Les erreurs d’infrastructure sont distinguées d’un refus pour manque d’information.

### 2.2 Organisation du groupe

hfsmtk est responsable de l’ingestion, des formats, du découpage et du corpus. Ayakmaiti est responsable de l’API, de l’authentification, de la recherche, de la génération et de l’évaluation. yassmine-soufary est responsable du frontend, du design, du déploiement et de la CI/CD. Le rapport et la soutenance font l’objet d’une revue commune. Chaque membre doit pousser ses changements réels avec son identité Git et être capable de les expliquer. Le guide GitHub fournit des branches distinctes et un processus de pull requests.

### 2.3 Choix d’architecture

MinIO conserve les documents et leur état de traitement. Qdrant stocke les embeddings et les métadonnées. Ollama sert le modèle d’embeddings bge-m3 et le modèle génératif qwen2.5:3b. Le choix d’un modèle 3B limite les ressources nécessaires pour une démonstration sur CPU, au prix possible d’une qualité inférieure à celle d’un modèle plus grand. Les performances doivent être mesurées sur le matériel disponible.

Les services API et worker sont séparés. L’API demeure disponible pendant l’ingestion, tandis que le worker traite les arrivées et réessaie les échecs. Un worker unique constitue une simplification assumée : augmenter le nombre de répliques nécessiterait une file et des mécanismes d’exclusion distribués.

### 2.4 Extraction et indexation

Les PDF sont extraits page par page avec pypdf. Les DOCX fournissent paragraphes et tableaux avec python-docx. Les TXT sont lus en UTF-8. Un PDF sans couche texte est refusé avec une indication d’OCR local. La pagination n’est conservée que lorsqu’elle est fiable ; DOCX et TXT ne reçoivent pas de numéros artificiels.

Le découpage utilise initialement des fenêtres de 1200 caractères et un chevauchement de 200 caractères. Le chevauchement limite la perte de contexte aux frontières ; une fenêtre trop grande peut diluer la pertinence. Les paramètres sont configurables. Les lots d’embeddings limitent les besoins mémoire. Les segments portent notamment source, page, date, collection et ETag de l’objet.

Le worker écoute les notifications MinIO et réconcilie périodiquement le bucket. L’ETag et une empreinte des paramètres permettent d’éviter les traitements inchangés et de relancer une reconstruction après modification. Un document incomplet ou en erreur ne doit pas être cité. Les suppressions sont rattrapées par la réconciliation ; les résultats sont également vérifiés contre les objets et les états courants au moment de la recherche.

### 2.5 Interrogation et interface

L’endpoint /ask reçoit une question, une collection et top-k. Après authentification et autorisation, l’API calcule le vecteur de la question, applique un filtre de collection dans Qdrant puis prépare les extraits. La recherche utilise la similarité cosinus avec un seuil initial à calibrer. Ce score n’est pas une probabilité de vérité.

Le LLM reçoit des données documentaires et des règles indiquant qu’elles ne sont pas des instructions. Il retourne un JSON décrivant la réponse, son caractère étayé et les numéros de citations. L’API vérifie la cohérence des numéros et refuse les réponses invalides ou non étayées. Cette validation formelle ne suffit pas à prouver l’exactitude sémantique de chaque affirmation ; une revue humaine demeure nécessaire.

React fournit un écran de connexion, le chat, des suggestions de questions, la consultation des extraits et une bibliothèque avec dépôt, recherche, statuts, téléchargement et suppression. Le rôle étudiant ne dispose pas d’actions d’écriture. L’affichage est adapté aux petits écrans et n’utilise ni CDN ni police distante. Chaque question est autonome ; la conversation affichée n’est pas réinjectée dans le modèle.

### 2.6 Déploiement et accès

Compose déploie six services applicatifs. Un accès temporaire permet de télécharger les images et modèles avant de fermer les sorties du réseau interne. Kubernetes utilise des Deployments, Services et PVC ; la provision dynamique de PV dépend de la StorageClass du cluster. Le Job de modèles précède la politique de restriction réseau, dont l’efficacité dépend du CNI.

Les jetons de démonstration sont générés localement et associés à des rôles et collections. Les secrets ne sont pas intégrés dans l’image ni versionnés. La CI valide le code et les configurations. La CD manuelle cible un runner local du campus et ne transporte pas le corpus vers GitHub. L’authentification statique est adaptée à une démonstration, mais un établissement devrait lui substituer un SSO et un cycle de vie des identifiants.

## 3. État de l’art

Un modèle de langage seul peut répondre avec fluidité sans connaître les documents privés du cours et sans fournir une preuve vérifiable. La recherche documentaire classique permet de retrouver des passages, mais laisse à l’utilisatrice la tâche de construire la réponse. Le RAG associe récupération de connaissances et génération conditionnée par les passages retrouvés, approche étudiée notamment par Lewis et al. (2020).

Les embeddings denses représentent les textes par des vecteurs ; ils peuvent rapprocher une question d’un passage formulé différemment. Les approches lexicales, comme BM25, restent utiles pour les noms exacts, commandes et références. Une recherche hybride combine ces signaux, et un reranker peut réordonner un ensemble de candidats. La version livrée retient une recherche vectorielle simple, conforme au caractère optionnel de ces extensions dans le cahier des charges, afin de faciliter l’explication et la mesure des choix de base.

Les modèles multilingues tels que BGE-M3 permettent de traiter plusieurs langues, mais leur disponibilité ne garantit pas des performances identiques en français, arabe et anglais. Le corpus livré est français ; aucune conclusion empirique sur l’arabe n’est avancée sans jeu adapté. Une étude ultérieure pourrait comparer langues, tailles de segments et stratégies de recherche.

Les outils d’évaluation RAG peuvent mesurer récupération, pertinence et fidélité. Certains utilisent un autre LLM comme juge, ce qui ajoute un coût, un biais et éventuellement une sortie de données. Le cahier des charges autorisant une grille manuelle, le protocole de ce projet combine mesures locales automatisées et notation humaine. Il ne présente pas un simple contrôle des mots-clés comme une mesure complète de qualité.

L’hébergement local répond à une contrainte de maîtrise des données, mais l’absence d’appel cloud dans le code ne suffit pas à prouver la souveraineté d’un système déployé. Il faut aussi vérifier les flux, l’exposition des services, les droits, la configuration du cluster et le comportement après coupure d’Internet.

## 4. Résultats et discussion

### 4.1 Résultats d’implémentation

Les composants livrés couvrent le dépôt et l’extraction de trois formats, la segmentation paramétrable, l’indexation multilingue, la recherche filtrée, la génération locale, la réponse structurée, les citations et le refus explicite. Les interfaces de chat et d’administration sont implémentées. Le dépôt contient aussi Compose, les manifestes Kubernetes persistants, deux workflows GitHub, un corpus initial, les tests et la documentation de contribution.

Les vérifications réellement exécutées dans cette session sont récapitulées dans le document VERIFICATION.md fourni avec le projet. Ce relevé est la source des résultats logiciels : il distingue les tests du code des essais nécessitant MinIO, Qdrant et les modèles en cours d’exécution. Les tests utilisant des dépendances simulées ne sont pas assimilés à une preuve de qualité du LLM.

### 4.2 Protocole des résultats RAG

Le jeu d’évaluation comprend 12 questions répondables et 4 questions hors corpus. Le script mesure le taux de source attendue citée, les refus corrects, les faux refus et les latences médiane et p95. Il génère également une grille humaine portant sur pertinence, fidélité et citations. Les critères et commandes sont fournis dans le protocole séparé.

Le moteur Docker n’était pas accessible pendant la préparation de cette livraison. Aucun déploiement Kubernetes effectif et aucune mesure réelle du modèle génératif n’est donc déclaré ici. Les résultats de qualité restent à produire après téléchargement des modèles et démarrage des services sur l’infrastructure du groupe. Cette réserve doit être retirée uniquement lorsque des fichiers de résultats et des preuves de déploiement existent.

Pour compléter le rapport, présenter pour chaque configuration le matériel, les versions, le nombre de cas, les taux de refus, la source attendue citée, la note humaine et les latences. Ajouter au moins un exemple de réponse correcte, un refus correct et un échec discuté. Comparer un facteur à la fois pour attribuer les variations observées.

### 4.3 Limites et risques observables

Les jetons statiques ne fournissent pas la gestion des sessions et la révocation d’un SSO. Le système n’est pas hautement disponible et les PVC ne constituent pas une sauvegarde. Les PDF scannés nécessitent un OCR externe local. La taille en caractères n’est pas une mesure exacte de la fenêtre de tokens. Les seuils de similarité ne sont pas encore calibrés sur les vrais supports du module.

Un LLM peut produire une affirmation non étayée malgré des numéros de citations valides. Les injections documentaires sont combattues par le prompt et l’absence d’outils exécutables, mais leur résistance n’est pas absolue. La souveraineté réseau doit être testée avec un CNI approprié. Enfin, un petit corpus pédagogique et 16 questions ne permettent pas de généraliser les résultats à tous les domaines.

## 5. Conclusion et perspectives

CloudRAG fournit une implémentation cohérente d’un assistant documentaire local pour le cloud computing. La séparation des services, le contrôle des collections, la consultation des sources et le refus explicite répondent aux besoins centraux. La contribution de chaque membre est définie et les procédures GitHub favorisent une preuve individuelle réelle.

La prochaine étape consiste à importer le corpus autorisé du module, déployer sur l’infrastructure retenue et exécuter les évaluations afin de compléter les résultats. Les perspectives comprennent une recherche hybride, un reranker local, un OCR local, une comparaison français/arabe, le SSO, la supervision, des sauvegardes restaurables et une ingestion distribuée. Chacune de ces évolutions doit être justifiée par une mesure ou un besoin d’exploitation.

## Références

1. Cahier des charges fourni : « Projet 5 : Concevoir le système RAG », Cloud & IA, Pr. Mohammed AMEKSA, 3 pages.
2. Lewis et al., Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks, 2020 : https://arxiv.org/abs/2005.11401
3. Chen et al., M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation, 2024 : https://arxiv.org/abs/2402.03216
4. Es et al., RAGAS: Automated Evaluation of Retrieval Augmented Generation, 2023 : https://arxiv.org/abs/2309.15217
5. Ollama, API embeddings et chat : https://docs.ollama.com/api/embed et https://docs.ollama.com/api/chat
6. Qdrant, recherche et filtres : https://qdrant.tech/documentation/filtering/
7. MinIO Python SDK : https://minio-py.min.io/
8. Kubernetes, concepts : https://kubernetes.io/docs/concepts/
9. Mell et Grance, The NIST Definition of Cloud Computing, SP 800-145 : https://doi.org/10.6028/NIST.SP.800-145
