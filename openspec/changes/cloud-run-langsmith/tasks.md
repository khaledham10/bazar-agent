# Tâches

## 1. Refacto

- [x] 1.1 Modèles typés `Reclamation`, `Message`, `Media`, `CommandeInfo`, `Bilan` ; état du graphe sur `reclamation` — tests
- [x] 1.2 `acces/` (Pub/Sub, Firestore, back-office, `Reclamations`), `llm/`, `passage.py` de haut en bas, sans `__init__.py` de réexport — tests verts, Studio charge le graphe
- [x] 1.3 Retrait du code Agent Runtime (classe, script, extra, `requirements-runtime.txt`, CI) — tests verts

## 2. Service

- [x] 2.1 App FastAPI `POST /passages` (bilan, sans paramètre) et `GET /sante` — tests
- [x] 2.2 Métadonnées de trace (commande, passage_id) et `@traceable` sur l'analyseur — test
- [x] 2.3 Dockerfile (uv, non root) ; image lancée en local, `/sante` répond

## 3. Infra et déploiement

- [x] 3.1 Terraform : Artifact Registry, service Cloud Run privé, invoker opérateur, secret `langsmith-api-key` — plan relu, apply
- [x] 3.2 Clé LangSmith saisie par l'utilisateur ; image poussée, `gcloud run deploy` ; `declencher.sh` sur Cloud Run — passage réussi, trace visible dans LangSmith (clé de service : `LANGSMITH_WORKSPACE_ID` ajouté)
- [x] 3.3 Appel sans identité refusé (403) — vérifié

## 4. Fin

- [x] 4.1 Suppression de l'agent Agent Runtime et du bucket de staging — Terraform et console
- [x] 4.2 README, conception, architecture (`sync-architecture`) ; ligne LangSmith dans la politique de confidentialité (`bazar-atlas-legal`) — CI verte

## 5. Rédaction par l'agent natif

- [x] 5.1 `rediger_fiche` sur `create_agent` + `ToolStrategy(FicheModele)` ; retrait de `outils`, `apres_redaction`, `appel_fiche`, `tours` — tests (outil puis fiche, ré-analyse, trop d'étapes → échec), Studio
- [x] 5.2 Image redéployée ; passage de test réussi, trace LangSmith visible
