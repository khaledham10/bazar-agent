# Pipeline de livraison : chaque push sur main lance cloudbuild.yaml (lint, tests, image
# étiquetée par le commit, déploiement sur Cloud Run).
# L'application GitHub « Google Cloud Build » est installée une fois sur le dépôt, à la main
# (autorisation de l'utilisateur sur GitHub).

resource "google_service_account" "pipeline" {
  account_id   = "agent-pipeline"
  display_name = "Pipeline de l'agent de réclamation (Cloud Build)"
}

resource "google_artifact_registry_repository_iam_member" "pipeline_publie" {
  location   = google_artifact_registry_repository.images.location
  repository = google_artifact_registry_repository.images.name
  role       = "roles/artifactregistry.writer"
  member     = google_service_account.pipeline.member
}

resource "google_cloud_run_v2_service_iam_member" "pipeline_deploie" {
  name     = google_cloud_run_v2_service.agent.name
  location = google_cloud_run_v2_service.agent.location
  role     = "roles/run.developer"
  member   = google_service_account.pipeline.member
}

# Déployer une révision qui tourne sous le compte de l'agent.
resource "google_service_account_iam_member" "pipeline_agit_comme_agent" {
  service_account_id = google_service_account.agent.name
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.pipeline.member
}

resource "google_project_iam_member" "pipeline_journalise" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = google_service_account.pipeline.member
}

resource "google_cloudbuild_trigger" "livraison" {
  name            = "bazar-agent"
  location        = "global"
  description     = "Push sur main : lint, tests, image, déploiement de l'agent."
  filename        = "cloudbuild.yaml"
  service_account = google_service_account.pipeline.id

  # L'évaluation teste le modèle de production, celui que Terraform donne au service.
  substitutions = {
    _MODELE = var.modele
  }

  github {
    owner = var.github_proprietaire
    name  = var.github_depot
    push {
      branch = "^main$"
    }
  }

  depends_on = [
    google_artifact_registry_repository_iam_member.pipeline_publie,
    google_cloud_run_v2_service_iam_member.pipeline_deploie,
    google_service_account_iam_member.pipeline_agit_comme_agent,
    google_project_iam_member.pipeline_journalise,
  ]
}
