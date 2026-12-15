# Déploiement et exploitation

## 1. Compose

Suivre le démarrage du README. La phase de préparation autorise le téléchargement des modèles. Ensuite arrêter sans supprimer les volumes et démarrer avec le fichier Compose normal. Les seuls ports publiés sont ceux du frontend, liés à `127.0.0.1:8080`.

Diagnostic : `docker compose ps`, `docker compose logs api worker`, `docker compose exec ollama ollama list`. La présence de bge-m3 et qwen2.5:3b est nécessaire. `http://localhost:8080/api/health/ready` doit renvoyer `{"status":"ready"}`. Des modèles absents rendent l’API non prête ; il faut terminer la préparation avant la démonstration.

Pour contrôler la persistance, déposer un document et attendre son indexation, exécuter `docker compose down` puis `docker compose up -d`, puis refaire la même question. Conserver la sortie réelle dans vos preuves de soutenance. Ne pas employer `down -v`.

## 2. Kubernetes local

Prérequis : Docker Desktop Linux fonctionnel, kubectl, Kind, Kustomize pour le workflow CD, une StorageClass par défaut et suffisamment de RAM/disque. Les manifestes sont au format JSON et YAML, tous deux acceptés par Kubernetes. Le répertoire `k8s/` contient la base Kustomize ; le Job de modèles et la politique réseau sont volontairement appliqués séparément, dans cet ordre.

Pour un cluster pédagogique Kind :

```powershell
kind create cluster --name cloudrag
docker build -t cloudrag-api:local backend
docker build -t cloudrag-web:local frontend
kind load docker-image cloudrag-api:local cloudrag-web:local --name cloudrag
python scripts/init_env.py --k8s
kubectl apply -f k8s/namespace.yaml
kubectl apply -f secrets.local.json
kubectl apply -k k8s
kubectl -n cloudrag get pods,pvc
kubectl apply -f k8s/models-job.json
kubectl -n cloudrag logs -f job/models-init
kubectl -n cloudrag wait --for=condition=complete job/models-init --timeout=1800s
kubectl -n cloudrag rollout status deployment/api --timeout=600s
kubectl -n cloudrag rollout status deployment/frontend --timeout=180s
kubectl -n cloudrag port-forward service/frontend 8080:8080
```

Générer `.env` avec `python scripts/init_env.py` avant `--k8s` s’il n’existe pas. Ne jamais pousser `secrets.local.json`. Le Job appelle le serveur Ollama : ce sont les modèles de son PVC qui sont téléchargés. Si le Job a déjà terminé, supprimer le Job puis le recréer uniquement lorsque de nouveaux téléchargements sont nécessaires.

Les PVC sollicitent des PV dynamiques via la StorageClass par défaut. Si les claims restent Pending, consulter `kubectl get storageclass` et `kubectl -n cloudrag describe pvc`. Sur un cluster sans provisionneur, l’administratrice doit fournir des PV et ajuster la classe ; leur emplacement dépend de l’infrastructure et ne peut pas être prédéfini dans ce dépôt. Les PVC sont en ReadWriteOnce et les Deployments utilisent Recreate.

**Réseau : Kind par défaut ne garantit pas l’application des NetworkPolicy.** Pour démontrer le blocage des sorties, installer un CNI compatible, par exemple Calico, selon la version du cluster, ou utiliser le cluster de l’établissement qui possède cette capacité. Puis, après préparation des images et modèles :

```powershell
kubectl apply -f k8s/network-lockdown.json
```

La politique autorise les communications dans le namespace, le DNS de kube-system et les connexions entrantes vers 8080. Elle ne remplace pas une segmentation fine des flux pour une exploitation institutionnelle. Vérifier réellement que l’accès à Internet échoue depuis API/worker/Ollama et que le chat continue à fonctionner. Précharger les images nécessaires au test avant de fermer les sorties. Le `port-forward` est un accès local de démonstration ; pour un accès partagé, l’établissement doit fournir TLS et un point d’entrée adapté.

Pour importer les fiches, laisser `port-forward` ouvert dans un terminal, puis lancer `scripts/seed.py` dans un autre, avec les dépendances Python installées. Pour la persistance, supprimer/recréer les Pods sans supprimer les PVC, vérifier les documents et répéter une question sourcée. Les volumes ne protègent pas d’une destruction du cluster Kind ou de son hôte.

## 3. CI/CD GitHub

`ci.yml` exécute les tests Python, compile le frontend, valide la configuration Compose, rend les manifestes Kustomize, contrôle leur schéma avec kubeconform et construit les deux images. Il n’emploie pas le corpus privé. Les tests du code isolent les dépendances pour s’exécuter sans serveur LLM.

`deploy.yml` est déclenché manuellement depuis `main`. Après les tests, il utilise un runner **local de confiance** portant le label `cloudrag-campus`, construit les images avec le SHA du commit, les charge dans le cluster Kind `cloudrag`, met à jour Kustomize et attend les rollouts. Préparer une première fois le cluster, le Secret et les modèles avant ce workflow. La politique réseau existante reste appliquée.

Configurer dans GitHub : Settings → Actions → Runners, installer le runner sur une machine de l’établissement, ajouter le label, puis créer l’environnement `local-campus` avec les règles de validation souhaitées. Le compte exécutant le runner doit avoir Docker, kubectl, kind et kustomize dans son PATH et les droits sur le cluster cible. Ne pas installer ce runner sur un dépôt public acceptant du code non fiable sans dispositif d’isolation. Les identifiants Kubernetes restent sur la machine locale, pas dans le dépôt.

La CI GitHub a réussi sur la base publiée : https://github.com/hfsmtk/cloudrag-souverain/actions/runs/49523241154 (backend, frontend et construction des deux images). Le workflow de déploiement CD reste à exécuter sur le runner campus préparé par le groupe.

## 4. Réindexation et maintenance

Les paramètres de découpage modifiés dans `.env` exigent la recréation API/worker Compose avec `docker compose up -d --force-recreate api worker`. Sur Kubernetes, modifier le ConfigMap et redémarrer les Deployments API/worker. Le worker détecte la différence et reconstruit chaque document.

Pour changer de modèle d’embeddings, arrêter le worker et les requêtes, sauvegarder l’index, changer `EMBED_MODEL` des deux composants, créer un nouvel index ou supprimer l’index `cloudrag` pendant cette maintenance, puis forcer la réingestion de tous les documents en retirant leurs fichiers `_state/`. Le corpus original reste dans MinIO. Cette opération doit être planifiée ; les vecteurs d’un modèle ne sont pas compatibles sémantiquement avec ceux d’un autre modèle, même à dimension identique. La version livrée utilise un modèle fixé ; le basculement sans interruption est une évolution.

Les erreurs de fichier sont visibles dans la bibliothèque et les journaux. Le worker réessaie automatiquement. Un mauvais document doit être corrigé ou supprimé pour arrêter ses échecs répétés. Les noms d’objets supprimés sont réconciliés avec les points Qdrant ; le moteur exclut déjà les objets absents ou non indexés avant de générer.

## 5. Sauvegarde

Sauvegarder les objets MinIO et leurs états, les configurations, les modèles si la restauration doit être hors ligne, et des snapshots Qdrant compatibles. Conserver les secrets dans un coffre distinct du dépôt et tester la restauration. Les manifestes ne constituent pas une stratégie de sauvegarde automatique et la livraison ne revendique pas de haute disponibilité.
