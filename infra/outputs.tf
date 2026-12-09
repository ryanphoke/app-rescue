output "app_url" {
  value = "${local.https ? "https" : "http"}://${aws_lb.this.dns_name}"
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "log_group" {
  value = aws_cloudwatch_log_group.app.name
}

output "app_secret_arn" {
  description = "Read the API key with: aws secretsmanager get-secret-value --secret-id <arn>"
  value       = aws_secretsmanager_secret.app.arn
}

output "github_actions_variables" {
  description = "Set these as repository variables (Settings > Secrets and variables > Actions > Variables)"
  value = {
    AWS_REGION          = var.aws_region
    AWS_DEPLOY_ROLE_ARN = aws_iam_role.github_deploy.arn
    ECR_REPOSITORY      = aws_ecr_repository.app.name
    ECS_CLUSTER         = aws_ecs_cluster.this.name
    ECS_SERVICE         = aws_ecs_service.app.name
    ECS_TASK_FAMILY     = aws_ecs_task_definition.app.family
    APP_URL             = "${local.https ? "https" : "http"}://${aws_lb.this.dns_name}"
  }
}
