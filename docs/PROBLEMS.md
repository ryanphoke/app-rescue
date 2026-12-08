# Rescue audit: problems found in the inherited app

Snapshot audited: the [`before`](../../../tree/before) branch. Every item below is fixed on `main`; the "Fix" column links to where.

| # | Severity | Problem | Where (before) | Impact | Fix |
|---|----------|---------|----------------|--------|-----|
| 1 | Critical | Database password, Flask `SECRET_KEY` and admin key hard-coded | `app.py` L8–16 | Anyone with repo access has prod credentials; can't rotate without a code change | Env vars locally, AWS Secrets Manager in prod ([config.py](../app/config.py), [secrets.tf](../infra/secrets.tf)) |
| 2 | Critical | AWS access keys hard-coded in a cron script | `backup.sh` L3–4 | Long-lived IAM keys in git history | Script deleted; RDS automated backups + IAM roles, no static keys ([rds.tf](../infra/rds.tf)) |
| 3 | Critical | SQL injection in search, add, delete and adjust | `app.py` L42, L59, L68, L87 | Full DB read/write by any visitor | SQLAlchemy ORM / bound parameters ([routes.py](../app/routes.py)) |
| 4 | High | `app.debug = True` in production | `app.py` L7 | Werkzeug debugger allows remote code execution | Debug off; config from env |
| 5 | High | Admin key sent in a GET query string and rendered into HTML | `templates/index.html` | Key leaks to browser history, proxies and logs | `X-API-Key` header, value from Secrets Manager |
| 6 | High | Manual deploys over SSH with a shared `.pem` file | `deploy.sh` | ~30 min, error-prone, no rollback, no audit trail | GitHub Actions → ECR → ECS rolling deploy ([deploy.yml](../.github/workflows/deploy.yml)) |
| 7 | High | No tests | — | Every change is a gamble | pytest suite, coverage gate in CI ([tests/](../tests)) |
| 8 | High | Single EC2 box, gunicorn started with `nohup` | `deploy.sh` | Process dies → site down until someone SSHes in | ECS Fargate service behind an ALB, health-checked and self-healing ([ecs.tf](../infra/ecs.tf)) |
| 9 | Medium | "Works on my machine" setup: 6 manual steps, unpinned deps, missing `gunicorn`, psycopg2 build issues | `README.md`, `requirements.txt` | Onboarding takes hours | `docker compose up` ([docker-compose.yml](../docker-compose.yml)) |
| 10 | Medium | No logs: `print()` statements, gunicorn output sent to `/dev/null` | `app.py`, `deploy.sh` | Incidents can't be investigated | Structured JSON logs → CloudWatch Logs ([logging_config.py](../app/logging_config.py)) |
| 11 | Medium | No health check, no alerting | — | Outages discovered by users | `/healthz` (checks DB), CloudWatch alarms → SNS ([monitoring.tf](../infra/monitoring.tf)) |
| 12 | Medium | Stock can go negative; no input validation (bad form input → 500) | `app.py` L80–89 | Corrupt inventory data | Validation + 400/409 responses |
| 13 | Low | DB connections opened per request and never closed; table created at import time | `app.py` | Connection exhaustion under load; app won't even import without a DB | SQLAlchemy pool, app factory |
| 14 | Low | Infrastructure built by hand in the console | — | Can't be reproduced or reviewed | Terraform ([infra/](../infra)) |

## Credential rotation

The credentials in items 1 and 2 remain in this repository's git history on the `before` branch.
Removing them from the code is not enough: **they must be treated as compromised and rotated**.
The new stack generates fresh credentials (RDS-managed master password, random app keys) and
uses IAM roles instead of static access keys.
