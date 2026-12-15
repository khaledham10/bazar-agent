output "agent_service_account" {
  value = google_service_account.agent.email
}


output "agent_url" {
  value = google_cloud_run_v2_service.agent.uri
}

output "images" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "declencheur" {
  description = "Déclencheur Cloud Build du pipeline."
  value       = google_cloudbuild_trigger.livraison.name
}

output "bucket_evaluation" {
  description = "Médias du golden set et rapports d'évaluation."
  value       = google_storage_bucket.evaluation.name
}
