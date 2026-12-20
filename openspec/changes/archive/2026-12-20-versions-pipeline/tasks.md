# Tâches

## 1. Version

- [x] 1.1 `Reglages.commit` (`AGENT_COMMIT`, défaut `local`) ; fiche `version: {commit, modele}` ; métadonnées de trace ; `/sante` — tests
- [x] 1.2 `Dockerfile` : `ARG`/`ENV AGENT_COMMIT` — image construite, `/sante` donne le commit

## 2. Pipeline

- [x] 2.1 Application GitHub Cloud Build installée par l'utilisateur (console)
- [x] 2.2 Terraform : compte `agent-pipeline` et ses droits, déclencheur sur `main` (importé), nettoyage des images — plan relu, apply
- [x] 2.3 `cloudbuild.yaml` : lint, format, tests, build, push, déploiement ; `ci.yml` supprimé
- [x] 2.4 Push réussi → révision déployée, `/sante` donne le commit ; déclencheur lancé à la main sur une branche d’essai au test cassé → rien de déployé

## 3. Docs

- [x] 3.1 README (déploiement par le pipeline, retour arrière), architecture
