output "agent_service_account" {
  value = google_service_account.agent.email
}

output "staging_bucket" {
  value = "gs://${google_storage_bucket.staging.name}"
}
