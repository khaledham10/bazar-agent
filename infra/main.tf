data "google_project" "current" {}

# --- Comptes de service ---------------------------------------------------------------

resource "google_service_account" "agent" {
  account_id   = "agent-reclamation"
  display_name = "Agent de réclamation (Agent Runtime)"
}

# --- Agent : Gemini, médias, journaux --------------------------------------------------

resource "google_project_iam_member" "agent" {
  for_each = toset([
    "roles/aiplatform.user",
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/cloudtrace.agent",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.agent.email}"
}

# Gemini lit les médias par leur lien gs:// : l'agent et l'agent de service Vertex AI.
resource "google_storage_bucket_iam_member" "media_readers" {
  for_each = toset([
    "serviceAccount:${google_service_account.agent.email}",
    "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com",
  ])
  bucket = var.media_bucket
  role   = "roles/storage.objectViewer"
  member = each.value
}

# Paquets de l'agent envoyés à Agent Runtime au déploiement.
resource "google_storage_bucket" "staging" {
  name                        = "${var.project_id}-agent-staging"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
}

resource "google_storage_bucket_iam_member" "agent_staging" {
  bucket = google_storage_bucket.staging.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.agent.email}"
}

# --- Agent : messages du chat et fiches -------------------------------------------------

resource "google_pubsub_subscription_iam_member" "agent_subscriber" {
  subscription = var.subscription
  role         = "roles/pubsub.subscriber"
  member       = "serviceAccount:${google_service_account.agent.email}"
}

resource "google_project_iam_member" "agent_firestore" {
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.agent.email}"
}

# --- Firestore : fiches et analyses supprimées 1 an après leur dernière mise à jour -------

resource "google_firestore_field" "fiches_ttl" {
  database   = "(default)"
  collection = "fiches"
  field      = "expire_at"

  ttl_config {}
  index_config {}
}

resource "google_firestore_field" "analyses_ttl" {
  database   = "(default)"
  collection = "analyses"
  field      = "expire_at"

  ttl_config {}
  index_config {}
}
