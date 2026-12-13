# App Rescue: From Manual Deploys to Docker, CI/CD & Terraform on AWS

A before/after case study of a small Flask inventory app. I inherited it "half working" and left it production-ready.

| | Branch | What's there |
|---|---|---|
| **Before** | [`before`](../../tree/before) | The app as inherited: hard-coded secrets, SQL injection, no tests, `scp` + `nohup` deploys, `print()` for logging |
| **After** | [`main`](../../tree/main) | Containerized, tested, deployed by CI/CD to ECS Fargate + RDS with Terraform, structured logs and alarms |
| **Diff** | [`before...main`](../../compare/before...main) | Every change, one commit per fix |

> **Status:** the AWS environment ran from December 9, 2026 and has since been torn down to avoid idle costs. The screenshots below show it live. Everything needed to recreate it is in this repo: `scripts/bootstrap.sh` rebuilds the stack in about 15 minutes, and the Deploy workflow (currently disabled) takes over from there.

## Before → after

| | Before | After |
|---|---|---|
| **Deploy time** | ~30 min, manual: `scp` from a laptop, `pip install` on the server, `pkill gunicorn`, hope. Site is down during the restart. | **0 manual steps.** Merge a PR, and GitHub Actions tests, builds, pushes and rolls out with zero downtime (~5 min, unattended) |
| **Setup steps (new developer)** | 6 steps + install Postgres + SSH tunnel to prod with a shared `.pem`; `psycopg2` often fails to build | **1 step:** `docker compose up` (18 s from cold with images cached, measured) |
| **Test coverage** | 0% (no tests) | **100%** line + branch, 49 tests (incl. a repo-wide secret scan); CI fails a PR below 90% |
| **Secrets exposure** | **5 secrets in 7 places** in git: DB password (×2), Flask key, admin key (×2, one in the HTML), AWS access key pair, plus prod IP and key-file name | **0** in code, image, task definition or Terraform state. Stored in Secrets Manager and injected at runtime; GitHub deploys via OIDC (no stored AWS keys) |
| Rollback | Re-run `deploy.sh` from an old checkout | Automatic: ECS circuit breaker rolls back a deploy whose tasks fail health checks |
| Logs | `print()`; gunicorn output sent to `/dev/null` | JSON lines with request IDs in CloudWatch Logs, queryable with Logs Insights |
| Monitoring | Users report outages | `/healthz` + 8 CloudWatch alarms → SNS/email, plus a dashboard |
| Security | SQL injection in 4 routes, debugger on in prod, admin key in GET query string | ORM with bound parameters, debug off, `X-API-Key` header with constant-time compare |
| Infrastructure | One hand-built EC2 box | Terraform: VPC, ALB, ECS Fargate (autoscaling 2–4), RDS Postgres (encrypted, 7-day backups), ECR, IAM |

The full audit, 14 problems ranked by severity with the fix for each, is in **[docs/PROBLEMS.md](docs/PROBLEMS.md)**.

## Screenshots

### Before: what was inherited

![Database password, Flask secret key and admin key hard-coded in app.py](docs/images/01-before-secrets.png)
*Production credentials committed in `app.py` on the `before` branch.*

![deploy.sh: scp and nohup over SSH with a shared pem file](docs/images/02-before-deploy-script.png)
*The old deploy: run `deploy.sh` from a laptop and hope.*

![GitHub compare view of before...main](docs/images/03-compare-before-main.png)
*The rescue, one commit per fix.*

### Local development

![docker compose up starting app and Postgres](docs/images/04-docker-compose-up.png)
*Setup is one command: `docker compose up`.*

![pytest output: all tests passed, 100% coverage](docs/images/05-pytest-coverage.png)
*100% line and branch coverage, run locally.*

### CI/CD

![GitHub Actions Deploy run: CI jobs then deploy, all green](docs/images/06-deploy-pipeline.png)
*Merge to `main` → test → build → push → ECS rolling deploy → smoke test.*

![Pull request with all checks passed](docs/images/07-pr-checks.png)
*Every pull request runs lint, tests, a Docker smoke test and Terraform validation.*

![pytest step in GitHub Actions: all tests passed, 100% coverage, 90% gate reached](docs/images/08-coverage-summary.png)
*The same suite in CI on every run; coverage below 90% fails the build.*

### AWS infrastructure (Terraform)

![55 resources managed by Terraform; terraform plan shows no changes](docs/images/09-terraform-apply.png)
*55 AWS resources, all defined in code. `terraform plan` confirms what's running matches it exactly.*

![ECS service with 2 running tasks and a completed deployment](docs/images/10-ecs-service.png)
*ECS Fargate service: 2 tasks, rolling deploys with automatic rollback.*

![Target group with healthy targets](docs/images/11-target-health.png)
*The load balancer checks `/healthz`, which verifies the database connection too.*

![Task definition JSON with secrets as ARNs only](docs/images/12-task-definition-secrets.png)
*The task definition references secrets by ARN; values are injected at runtime.*

![Secrets Manager secret list](docs/images/13-secrets-manager.png)
*Generated credentials live in Secrets Manager, not in code or Terraform state.*

![RDS configuration: storage encrypted, automated backups enabled for 7 days, automated snapshot available](docs/images/14-rds-config.png)
*Encrypted Postgres with automated daily backups and 7-day retention, replacing `backup.sh` and its hard-coded AWS keys.*

### Monitoring

![CloudWatch dashboard](docs/images/15-cloudwatch-dashboard.png)
*Traffic, errors, latency, capacity and recent error logs in one place.*

![CloudWatch alarms list](docs/images/16-cloudwatch-alarms.png)
*Eight alarms covering availability, errors, latency and capacity.*

![Alarm notification email](docs/images/17-alarm-email.png)
*Alerts reach a person by email via SNS.*

![CloudWatch Logs Insights: requests, average and p95 latency per endpoint and status](docs/images/18-logs-insights.png)
*Every request is a queryable JSON event, so per-endpoint latency, and even bots probing for vulnerabilities, take one query to see.*

## The story, commit by commit

1. **Restructure, secrets to env, fix SQL injection**: app factory, SQLAlchemy ORM, validation, fail-fast config, JSON logging, `/healthz`. `backup.sh` (static AWS keys) and `deploy.sh` (SSH) are deleted.
2. **Dockerize**: slim non-root image, gunicorn, container healthcheck, `docker compose up` with Postgres.
3. **Tests**: pytest + coverage gate, ruff. Includes a repo-wide secret scan (AWS keys, private keys, hard-coded passwords) that fails the build if a credential is ever committed again.
4. **CI/CD**: [`ci.yml`](.github/workflows/ci.yml) runs on every PR (lint, tests, a `pip-audit` scan for dependencies with known vulnerabilities, Docker smoke test against real Postgres, `terraform validate`). [`deploy.yml`](.github/workflows/deploy.yml) runs on merge to `main`: re-test, build, push to ECR, ECS rolling deploy, then a post-deploy smoke test that checks the new version is live.
5. **Terraform**: [`infra/`](infra) defines the whole AWS stack.
6. **Monitoring**: alarms, a log-based error metric, and a dashboard.
7. **Rules for AI coding tools**: [`AGENTS.md`](AGENTS.md) (read by Cursor, Copilot and Codex; `CLAUDE.md` points Claude Code to it) lists what must never come back: secrets in code, SQL built from strings, debug mode, hand deploys. It keeps an AI assistant from undoing the fixes above.

## Architecture

```mermaid
flowchart LR
    dev[Developer] -- PR --> gh[GitHub Actions]
    gh -- "OIDC (no keys)" --> ecr[(ECR)]
    gh -- "rolling deploy" --> ecs
    user[Users] --> alb[Application Load Balancer]
    subgraph VPC
      alb -- "/healthz checks" --> ecs[ECS Fargate service<br/>2-4 tasks]
      ecs -- "5432, TLS" --> rds[(RDS Postgres<br/>private subnets)]
    end
    sm[Secrets Manager] -. "injected at task start" .-> ecs
    ecs -- "JSON logs" --> cw[CloudWatch Logs]
    cw --> alarms[Alarms] --> sns[SNS → email]
    alb --> alarms
    rds --> alarms
```

**How secrets flow.** Terraform generates the DB password, Flask `SECRET_KEY` and `API_KEY` as *ephemeral* values and writes them to Secrets Manager with write-only arguments, so they never appear in Terraform state or plan output. The ECS task definition holds only secret ARNs, and ECS resolves them into environment variables when a task starts. The app reads only environment variables and refuses to start if any are missing.

**Design choices worth noting**

- Fargate tasks run in public subnets with public IPs, but the security group admits traffic only from the ALB. This saves ~$65/month of NAT gateways at this size. RDS has no internet route.
- Terraform owns the infrastructure; CI owns image rollouts (`ignore_changes = [task_definition]`). They don't fight.
- ECR tags are immutable and set to the git SHA, so `/healthz` reports exactly which commit is serving.

## Run it locally

```bash
docker compose up            # http://localhost:8000
# port 8000 busy?  APP_PORT=8765 docker compose up
```

Run tests without Docker:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                       # uses in-memory SQLite
ruff check . && ruff format --check .
```

### API

| Method | Path | Notes |
|---|---|---|
| GET | `/` | HTML list, search (`?q=`), add form |
| GET | `/api/items?q=` | List / search |
| POST | `/api/items` | `{"name","sku","quantity","price"}` → 201; 400 invalid; 409 duplicate SKU |
| GET | `/api/items/<id>` | |
| POST | `/api/items/<id>/adjust` | `{"delta": -3}`; 409 if stock would go negative |
| DELETE | `/api/items/<id>` | Requires `X-API-Key` |
| GET | `/healthz` | 200 `{"status":"ok","database":"ok","version":"<sha>"}` or 503 |

## Deploy to AWS

One-time setup (about 15 minutes, most of it RDS provisioning):

```bash
cd infra
cp backend.hcl.example backend.hcl          # S3 bucket for Terraform state
cp terraform.tfvars.example terraform.tfvars # your GitHub repo, region, alarm email
../scripts/bootstrap.sh                      # ECR → bootstrap image → full apply
```

Then in GitHub:

1. Create an environment named `production`. Optionally add required reviewers, which gives you a manual approval gate.
2. Add the repository variables printed by the bootstrap script (`AWS_REGION`, `AWS_DEPLOY_ROLE_ARN`, `ECR_REPOSITORY`, `ECS_CLUSTER`, `ECS_SERVICE`, `ECS_TASK_FAMILY`, `APP_URL`). These are variables, not secrets: nothing in them is sensitive.

From then on, **every merge to `main` deploys.**

Rough cost in us-east-1 with the defaults: ~$60–70/month. The ALB, two small Fargate tasks, `db.t4g.micro`, public IPv4 addresses and CloudWatch account for most of it. For a throwaway demo, run `terraform destroy` with `db_deletion_protection = false`.

## Operating it

**Logs.** CloudWatch Logs Insights on `/ecs/inventory-prod`:

```
fields @timestamp, method, path, status, duration_ms, request_id
| filter status >= 500
| sort @timestamp desc
```

Every response carries `X-Request-ID`, so a user's bug report can be traced to exact log lines.

**Alarms** (to SNS/email):

| Alarm | Fires when |
|---|---|
| site-down | No healthy tasks behind the ALB |
| unhealthy-targets | Any task failing `/healthz` (app or DB) for 3 min |
| 5xx-errors | More than 10 server errors in 5 min |
| slow-responses | p95 latency above 1 s for 10 min |
| error-logs | More than 5 `ERROR` log lines in 5 min |
| ecs-memory-high | Memory above 85% for 10 min |
| rds-cpu-high | DB CPU above 80% for 15 min |
| rds-storage-low | Less than 2 GiB free |

**Rotate credentials.** Bump `secrets_version` in `terraform.tfvars`, run `terraform apply`, then `aws ecs update-service --cluster inventory-prod --service inventory-prod --force-new-deployment --region us-east-1`.

**Get the API key.** `aws secretsmanager get-secret-value --secret-id inventory-prod/app --query SecretString --output text --region us-east-1`

> AWS CLI commands need the region Terraform deployed to (`aws_region` in `terraform.tfvars`). Pass `--region` or `export AWS_REGION=...`; otherwise the CLI uses its own default and reports resources as not found.

> The credentials on the `before` branch are left in git history on purpose, for the comparison. In a real rescue they are treated as compromised and rotated on day one. Deleting them from the code is not enough.

## Repository layout

```
app/                 Flask app (factory, routes, models, validation, logging)
tests/               pytest suite
Dockerfile           production image (non-root, healthcheck)
docker-compose.yml   local app + Postgres
gunicorn.conf.py
.github/workflows/   ci.yml (PRs) and deploy.yml (main)
infra/               Terraform: network, alb, ecs, rds, secrets, iam, ecr, monitoring
scripts/bootstrap.sh first-time AWS deploy
docs/PROBLEMS.md     the rescue audit
```
