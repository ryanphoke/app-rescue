"""Regression guard for the original problem: credentials committed to the repo.

Instead of listing the old leaked values (which would put them back in the code),
this scans every source, config and infrastructure file for the *shapes* of
secrets: cloud access keys, private keys and hard-coded credential assignments.
It catches new secrets too, not just the ones the inherited app had.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SECRET_PATTERNS = {
    "AWS access key ID": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "AWS secret access key": re.compile(r"(?i)aws_secret_access_key\s*[:=]\s*['\"]?[A-Za-z0-9/+]{40}"),
    "private key": re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    # NAME = "literal" where NAME looks like a credential. Env lookups, ${VAR}
    # references and Terraform expressions are not quoted literals, so they pass.
    "hard-coded credential": re.compile(
        r"""(?ix)\b\w*(?:password|passwd|pass|secret|api_?key|admin_?key|token)\w*
            \s*[:=]\s*(?P<q>['"])[^'"\s]{4,}(?P=q)"""
    ),
}

SCANNED_SUFFIXES = {
    ".py",
    ".html",
    ".sh",
    ".tf",
    ".yml",
    ".yaml",
    ".toml",
    ".cfg",
    ".ini",
    ".json",
    ".example",
}
SCANNED_NAMES = {"Dockerfile"}
# tests/ holds deliberate fake credentials (fixtures and the samples below).
SKIPPED_DIRS = {
    ".git",
    ".venv",
    "venv",
    ".terraform",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".ruff_cache",
    "tests",
}


def find_secrets(text: str) -> list[str]:
    return [kind for kind, pattern in SECRET_PATTERNS.items() if pattern.search(text)]


def scanned_files():
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if any(part in SKIPPED_DIRS for part in rel.parts[:-1]) or not path.is_file():
            continue
        # Local, git-ignored files may legitimately hold real values.
        if path.name.startswith(".env") and path.suffix != ".example":
            continue
        if path.suffix in SCANNED_SUFFIXES or path.name in SCANNED_NAMES:
            yield path


def test_repository_contains_no_secrets():
    files = list(scanned_files())
    assert any(f.name == "config.py" for f in files)  # sanity: the scan found the app
    findings = [
        f"{path.relative_to(ROOT)}: {kind}"
        for path in files
        for kind in find_secrets(path.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert findings == []


@pytest.mark.parametrize(
    "line",
    [
        'DB_PASS = "correct-horse"',
        "app.secret_key = 'abcd1234efgh'",
        'ADMIN_KEY = "letmein"',
        "export PGPASSWORD='s3cret!!'",
        'api_key: "sk-live-1234"',
        "export AWS_ACCESS_KEY_ID=" + "AKIA" + "ABCDEFGHIJKLMNOP",
        "export AWS_SECRET_ACCESS_KEY=" + "a1B2" * 10,
        "-----BEGIN RSA " + "PRIVATE KEY-----",
    ],
)
def test_detects_secret_shapes(line):
    assert find_secrets(line), line


@pytest.mark.parametrize(
    "line",
    [
        'SECRET_KEY = os.environ["SECRET_KEY"]',
        'settings["API_KEY"] = env.get("API_KEY")',
        "SECRET_KEY: ${SECRET_KEY:-local-dev-secret}",
        "password_wo = ephemeral.random_password.db.result",
        '{ name = "DB_PASSWORD", valueFrom = "${aws_secretsmanager_secret.db.arn}:password::" }',
        "DB_PASSWORD=inventory",
        'token = request.headers.get("X-API-Key", "")',
    ],
)
def test_ignores_references_and_lookups(line):
    assert find_secrets(line) == [], line
