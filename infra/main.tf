data "google_project" "current" {}

# --- Comptes de service ---------------------------------------------------------------

resource "google_service_account" "agent" {
  account_id   = "agent-reclamation"
  display_name = "Agent de réclamation (Cloud Run)"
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

# --- Service Cloud Run privé ------------------------------------------------------------

locals {
  # Image de démarrage, à la création seulement : les vraies images sont déployées par le
  # pipeline (cloudbuild.yaml, pipeline.tf).
  bootstrap_image = "us-docker.pkg.dev/cloudrun/container/hello"
}

# Compte gcloud qui lance `terraform apply` : seul opérateur autorisé à appeler l'agent.
data "google_client_openid_userinfo" "operateur" {}

resource "google_artifact_registry_repository" "images" {
  location      = var.region
  repository_id = var.service_name
  format        = "DOCKER"
  description   = "Images de l'agent de réclamation, étiquetées par commit."

  # Les 20 images les plus récentes restent disponibles pour un retour arrière.
  cleanup_policies {
    id     = "garder-20-recentes"
    action = "KEEP"
    most_recent_versions {
      keep_count = 20
    }
  }
  cleanup_policies {
    id     = "supprimer-le-reste"
    action = "DELETE"
    condition {
      tag_state = "ANY"
    }
  }
}

# Clé API LangSmith : le conteneur est créé ici, la valeur est saisie par l'utilisateur.
resource "google_secret_manager_secret" "langsmith" {
  secret_id = "langsmith-api-key"

  replication {
    user_managed {
      replicas {
        location = var.region
      }
    }
  }
}

resource "google_secret_manager_secret_iam_member" "agent_lit_langsmith" {
  secret_id = google_secret_manager_secret.langsmith.id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.agent.member
}

resource "google_cloud_run_v2_service" "agent" {
  name                = var.service_name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.agent.email
    # Un passage vide la file sans limite de temps : délai maximal de Cloud Run.
    timeout                          = "3600s"
    max_instance_request_concurrency = 1

    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }

    containers {
      image = local.bootstrap_image

      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
        cpu_idle = true
      }

      env {
        name  = "AGENT_PROJET"
        value = var.project_id
      }
      env {
        name  = "AGENT_MODELE"
        value = var.modele
      }
      env {
        name  = "LANGSMITH_TRACING"
        value = "true"
      }
      env {
        name  = "LANGSMITH_PROJECT"
        value = "bazar-agent"
      }
      # Clé de service (lsv2_sk) : elle doit connaître l'espace de travail où écrire.
      env {
        name  = "LANGSMITH_WORKSPACE_ID"
        value = var.langsmith_workspace_id
      }
      env {
        name = "LANGSMITH_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.langsmith.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  # Image et marqueurs posés par gcloud run deploy : Terraform ne les remet pas en arrière.
  lifecycle {
    ignore_changes = [
      template[0].containers[0].image,
      client,
      client_version,
      # Échelle du service (pas de la révision) posée à 0 par gcloud run deploy.
      scaling,
    ]
  }

  depends_on = [google_secret_manager_secret_iam_member.agent_lit_langsmith]
}

resource "google_cloud_run_v2_service_iam_member" "operateur" {
  location = google_cloud_run_v2_service.agent.location
  name     = google_cloud_run_v2_service.agent.name
  role     = "roles/run.invoker"
  member   = "user:${data.google_client_openid_userinfo.operateur.email}"
}
