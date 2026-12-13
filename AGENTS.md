# Rules for AI coding tools

Cursor, Copilot, Codex and Claude Code read this file before changing the code. Each rule stops a problem from [docs/PROBLEMS.md](docs/PROBLEMS.md) from coming back. A person should follow them too.

## Never

- **Put a password, key or token in the code**, a template, a script or the Dockerfile. Read it from an environment variable in `app/config.py`. In production, the value comes from AWS Secrets Manager. `tests/test_no_secrets.py` fails the build if one slips in.
- **Build SQL by joining strings or using f-strings.** Use the SQLAlchemy models in `app/models.py`, or bound parameters (`text("... :name")` with `params`).
- **Turn on debug mode** or the Werkzeug debugger outside local development.
- **Put a key in a URL or in HTML.** API keys go in the `X-API-Key` header.
- **Deploy by hand** (SSH, `scp`, console clicks). Merging to `main` deploys. Infrastructure changes go in `infra/` as Terraform.
- **Lower the coverage gate** (`--cov-fail-under` in `pyproject.toml`) or delete a test to make CI pass.

## Always

- **Validate input** in `app/validation.py` and return a 400 or 409 with a clear message, never a 500.
- **Add or update a test** with every change. Run `pytest` and `ruff check . && ruff format --check .` before opening a PR.
- **Log with the JSON logger** (`logging.getLogger(__name__)`), never `print()`.
- **Pin new dependencies** to an exact version in `requirements.txt`. CI runs `pip-audit` on them.
- **Keep `/healthz` honest.** It must check the database, because the load balancer and the deploy rely on it.
- **Keep changes small**, one concern per commit, with a message that says why.

## How to check your work

```bash
docker compose up --build        # app + Postgres on http://localhost:8000
pytest                           # tests + coverage gate
ruff check . && ruff format --check .
```
