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
