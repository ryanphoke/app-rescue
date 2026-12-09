#!/usr/bin/env bash
# One-time first deploy. After this, every merge to main deploys via GitHub Actions.
#
# Prereqs: AWS credentials for an admin of the target account, Docker, Terraform >= 1.11,
#          infra/backend.hcl and infra/terraform.tfvars (copy the .example files).
set -euo pipefail
cd "$(dirname "$0")/../infra"

terraform init -backend-config=backend.hcl

echo "==> 1/3 Creating the ECR repository"
terraform apply -target=aws_ecr_repository.app -auto-approve
REPO_URL=$(terraform output -raw ecr_repository_url)
REGION=$(terraform output -json github_actions_variables 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["AWS_REGION"])' 2>/dev/null || echo "${AWS_REGION:-us-east-1}")

echo "==> 2/3 Pushing the bootstrap image"
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "${REPO_URL%%/*}"
docker build --build-arg APP_VERSION=bootstrap -t "$REPO_URL:bootstrap" ..
docker push "$REPO_URL:bootstrap"

echo "==> 3/3 Creating everything else (VPC, RDS, ECS, ALB, alarms) - RDS takes ~10 minutes"
terraform apply

echo
echo "Done. Add these as GitHub repository variables, and create a GitHub environment named 'production':"
terraform output github_actions_variables
