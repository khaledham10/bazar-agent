variable "project_id" {
  type    = string
  default = "metal-calculus-508111-p8"
}

variable "region" {
  type    = string
  default = "europe-west1"
}

variable "subscription" {
  description = "Abonnement Pub/Sub des messages du chat (créé par le Terraform du webhook)."
  type        = string
  default     = "sub_chat"
}

variable "media_bucket" {
  description = "Bucket des médias du chat (créé par le Terraform du webhook)."
  type        = string
  default     = "metal-calculus-508111-p8-chat-media"
}

variable "service_name" {
  description = "Nom du service Cloud Run et du dépôt d'images."
  type        = string
  default     = "agent-reclamation"
}

variable "modele" {
  description = "Modèle Gemini de l'agent."
  type        = string
  default     = "gemini-2.5-flash"
}

variable "langsmith_workspace_id" {
  description = "Espace de travail LangSmith des traces (« Workspace 1 »)."
  type        = string
  default     = "35bc8496-7cec-41ce-8ff0-7bea5dce8499"
}

variable "github_proprietaire" {
  description = "Propriétaire GitHub du dépôt de l'agent."
  type        = string
  default     = "khaledham10"
}

variable "github_depot" {
  description = "Dépôt GitHub de l'agent (application Cloud Build installée dessus)."
  type        = string
  default     = "bazar-agent"
}
