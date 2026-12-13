output "agent_service_account" {
  value = google_service_account.agent.email
}


output "agent_url" {
  value = google_cloud_run_v2_service.agent.uri
}

output "images" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}
