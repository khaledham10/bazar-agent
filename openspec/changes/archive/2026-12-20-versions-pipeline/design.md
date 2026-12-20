# Conception technique

## Contexte

- Agent sur Cloud Run `agent-reclamation` (change `cloud-run-langsmith`) ; image construite par
  `gcloud builds submit` depuis le poste, étiquetée par date ; Terraform ignore l'image.
- CI GitHub Actions : lint, format, tests ; aucun déploiement.
- Modèle dans `AGENT_MODELE` (Terraform), défaut dans `config.py`.

## Architecture

```mermaid
flowchart LR
    G[GitHub main] -- push --> T[Déclencheur Cloud Build]
    T --> Q[lint + format + tests]
    Q --> B[docker build<br/>AGENT_COMMIT=commit]
    B --> A[(Artifact Registry<br/>agent-reclamation:commit)]
    A --> D[gcloud run deploy]
    D --> R[Cloud Run agent-reclamation]
    R -- version --> F[(fiches)]
    R -- version --> L[LangSmith]
```

## Décisions

- **Version = commit + modèle** : le commit fixe consignes, schémas, outils et paramètres ; le
  modèle reste une variable (`AGENT_MODELE`), donc noté à part. Écarté : numéro tenu à la main
  (oublié, inexact).
- **Commit inscrit dans l'image** : `ARG AGENT_COMMIT` → `ENV AGENT_COMMIT` ; `Reglages.commit`
  (`local` hors pipeline, pour Studio et le rejeu).
- **Où** : fiche `version: {commit, modele}` à la place de `modele` ; métadonnées de trace
  `commit`, `modele` ; `GET /sante`. Les fiches existantes prennent le nouveau champ à leur
  prochain recalcul.
- **Cloud Build, déclencheur 1re génération** `bazar-agent` (global) sur `main` : l'application
  GitHub Cloud Build est installée une fois par l'utilisateur depuis la console ; le déclencheur
  (créé dans la console puis importé) et son compte de service sont décrits dans Terraform.
  `cloudbuild.yaml` dans le dépôt. Écarté : 2e génération (autorisation OAuth en plus, sans gain
  ici).
- **Compte de service du pipeline** (`agent-pipeline`) : écriture dans le dépôt Artifact
  Registry, `run.developer` sur le service, `iam.serviceAccountUser` sur le compte de l'agent,
  écriture des logs. Écarté : compte Cloud Build par défaut (droits trop larges).
- **Déploiement automatique** si lint et tests passent ; `gcloud run deploy --image` garde la
  configuration (variables, secret) posée par Terraform. Retour arrière : redéployer
  `agent-reclamation:<commit>`.
- **GitHub Actions supprimé** : un seul pipeline ; le statut du build s'affiche sur le commit.
- **Rétention des images** : les 20 plus récentes gardées (règle de nettoyage Artifact Registry).

## Risques / Compromis

- [Commit poussé alors qu'un apply Terraform est en attente] → le déploiement garde la
  configuration en place ; infra appliquée à la main, comme avant.
- [Pipeline plus lent qu'un déploiement local (~3 min)] → accepté : version garantie.
