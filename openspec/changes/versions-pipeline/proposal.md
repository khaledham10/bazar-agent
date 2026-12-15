# Proposal

## Besoin

Rien ne relie aujourd'hui une fiche ou une trace au code qui l'a produite, et l'agent est
déployé à la main depuis le poste, parfois avec du code non commité. Premier pas LLMOps :
savoir quelle version tourne et produit quoi, et livrer chaque commit par un pipeline sur GCP.

## Ce qui change

- **Version de l'agent = commit + modèle** (le modèle reste dans `AGENT_MODELE`).
- La version est notée dans chaque fiche, chaque trace LangSmith et `GET /sante`.
- **Pipeline Cloud Build** déclenché par chaque push sur `main` : lint, tests, image étiquetée
  par le commit, déploiement automatique sur Cloud Run si tout passe.
- GitHub Actions supprimé ; plus de build ni de déploiement depuis le poste.

## Hors périmètre

- Évaluation dans le pipeline (barrière de qualité) : change suivant.
- Changements d'infrastructure par le pipeline : Terraform reste appliqué à la main.
- Approbation manuelle, environnement de pré-production.

## Capabilities

### New Capabilities
- `livraison`: version de l'agent et pipeline de livraison du commit à la production.

### Modified Capabilities

## Impact

- GCP : connexion GitHub de Cloud Build (autorisée une fois par l'utilisateur), déclencheur,
  compte de service du pipeline ; images étiquetées par commit dans Artifact Registry.
- Code : `cloudbuild.yaml`, `Dockerfile` (commit inscrit), réglages, fiche (`version` à la
  place de `modele`), métadonnées de trace, `/sante` ; `.github/workflows/ci.yml` supprimé.
- Docs : README (déploiement), architecture.
