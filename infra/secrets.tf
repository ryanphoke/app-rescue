# All credentials are generated here and written to Secrets Manager.
# They use ephemeral values + write-only arguments, so they never appear in
# Terraform state or plan output. ECS injects them into the container as env vars.
#
# Rotation: bump var.secrets_version, apply, then redeploy the ECS service.

ephemeral "random_password" "db" {
  length           = 32
  override_special = "!#%^*()-_=+[]{}:?" # RDS forbids / @ " and spaces
}

ephemeral "random_password" "secret_key" {
  length  = 64
  special = false
}

ephemeral "random_password" "api_key" {
  length  = 40
  special = false
}

resource "aws_secretsmanager_secret" "db" {
  name                    = "${local.name}/db"
  description             = "Postgres master password for ${local.name}"
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "db" {
  secret_id                = aws_secretsmanager_secret.db.id
  secret_string_wo         = jsonencode({ username = local.db_user, password = ephemeral.random_password.db.result })
  secret_string_wo_version = var.secrets_version
}

resource "aws_secretsmanager_secret" "app" {
  name                    = "${local.name}/app"
  description             = "Flask SECRET_KEY and API_KEY for ${local.name}"
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string_wo = jsonencode({
    SECRET_KEY = ephemeral.random_password.secret_key.result
    API_KEY    = ephemeral.random_password.api_key.result
  })
  secret_string_wo_version = var.secrets_version
}
