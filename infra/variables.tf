variable "project" {
  type    = string
  default = "inventory"
}

variable "environment" {
  type    = string
  default = "prod"
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "github_repository" {
  description = "owner/repo allowed to deploy via OIDC, e.g. acme/app-rescue"
  type        = string
}

variable "create_github_oidc_provider" {
  description = "Set false if the account already has the token.actions.githubusercontent.com provider"
  type        = bool
  default     = true
}

variable "image_tag" {
  description = "Image tag used when Terraform registers the task definition. CI deploys roll forward from here."
  type        = string
  default     = "bootstrap"
}

variable "vpc_cidr" {
  type    = string
  default = "10.40.0.0/16"
}

variable "certificate_arn" {
  description = "ACM certificate for HTTPS. Empty = HTTP only (fine for a demo, not for real users)."
  type        = string
  default     = ""
}

variable "task_cpu" {
  type    = number
  default = 256
}

variable "task_memory" {
  type    = number
  default = 512
}

variable "desired_count" {
  type    = number
  default = 2
}

variable "max_count" {
  type    = number
  default = 4
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_multi_az" {
  type    = bool
  default = false
}

variable "db_deletion_protection" {
  type    = bool
  default = true
}

variable "secrets_version" {
  description = "Bump to generate and roll out new DB / app credentials (then redeploy the service)."
  type        = number
  default     = 1
}

variable "alarm_email" {
  description = "Email subscribed to alarm notifications (confirm the subscription email). Empty = none."
  type        = string
  default     = ""
}

variable "log_retention_days" {
  type    = number
  default = 30
}
