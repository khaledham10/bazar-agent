# Évaluation : médias du golden set et rapports HTML, dans un bucket sans expiration.

resource "google_storage_bucket" "evaluation" {
  name                        = "${var.project_id}-agent-evaluation"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
}

# Le pipeline joue le golden set (Gemini) et publie les rapports.
resource "google_storage_bucket_iam_member" "pipeline_evaluation" {
  bucket = google_storage_bucket.evaluation.name
  role   = "roles/storage.objectAdmin"
  member = google_service_account.pipeline.member
}

resource "google_project_iam_member" "pipeline_gemini" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = google_service_account.pipeline.member
}

# Gemini lit les médias du golden set par leur lien gs:// avec l'agent de service Vertex AI.
resource "google_storage_bucket_iam_member" "vertex_lit_golden" {
  bucket = google_storage_bucket.evaluation.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com"
}

# Comparaison du soir : déclencheur manuel lancé par Cloud Scheduler à 18 h (Europe/Paris).
resource "google_cloudbuild_trigger" "comparaison" {
  name            = "bazar-agent-comparaison"
  location        = "global"
  description     = "Chaque soir : golden set joué avec le modèle de production et les candidats."
  service_account = google_service_account.pipeline.id

  source_to_build {
    uri       = "https://github.com/${var.github_proprietaire}/${var.github_depot}"
    ref       = "refs/heads/main"
    repo_type = "GITHUB"
  }

  git_file_source {
    path      = "cloudbuild-comparaison.yaml"
    uri       = "https://github.com/${var.github_proprietaire}/${var.github_depot}"
    revision  = "refs/heads/main"
    repo_type = "GITHUB"
  }

  substitutions = {
    _MODELE = var.modele
  }
}

resource "google_project_service" "scheduler" {
  service            = "cloudscheduler.googleapis.com"
  disable_on_destroy = false
}

resource "google_service_account" "planificateur" {
  account_id   = "agent-planificateur"
  display_name = "Lance la comparaison du soir (Cloud Scheduler)"
}

resource "google_project_iam_member" "planificateur_lance_builds" {
  project = var.project_id
  role    = "roles/cloudbuild.builds.editor"
  member  = google_service_account.planificateur.member
}

# Lancer un build qui tourne sous le compte du pipeline.
resource "google_service_account_iam_member" "planificateur_agit_comme_pipeline" {
  service_account_id = google_service_account.pipeline.name
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.planificateur.member
}

resource "google_cloud_scheduler_job" "comparaison" {
  name        = "agent-comparaison-modeles"
  region      = var.region
  description = "Compare les modèles de l'agent sur le golden set."
  schedule    = "0 18 * * *"
  time_zone   = "Europe/Paris"

  http_target {
    http_method = "POST"
    uri         = "https://cloudbuild.googleapis.com/v1/projects/${var.project_id}/locations/global/triggers/${google_cloudbuild_trigger.comparaison.trigger_id}:run"
    body        = base64encode("{}")
    oauth_token {
      service_account_email = google_service_account.planificateur.email
    }
  }

  depends_on = [
    google_project_service.scheduler,
    google_project_iam_member.planificateur_lance_builds,
    google_service_account_iam_member.planificateur_agit_comme_pipeline,
  ]
}
