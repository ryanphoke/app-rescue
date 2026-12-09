import pytest

from app import create_app
from app.config import ConfigError, database_url, load_settings, validate


def test_discrete_db_vars_are_url_quoted():
    url = database_url({"DB_HOST": "db.example", "DB_USER": "app", "DB_PASSWORD": "p@ss/w:rd#1"})
    assert url == "postgresql+psycopg://app:p%40ss%2Fw%3Ard%231@db.example:5432/inventory"


@pytest.mark.parametrize(
    "raw",
    ["postgres://u:p@h/db", "postgresql://u:p@h/db"],
)
def test_database_url_is_normalised_to_psycopg3(raw):
    assert database_url({"DATABASE_URL": raw}) == "postgresql+psycopg://u:p@h/db"


def test_database_url_passes_other_drivers_through():
    assert database_url({"DATABASE_URL": "sqlite:///x.db"}) == "sqlite:///x.db"


def test_no_database_configured():
    assert database_url({}) is None


def test_load_settings_reads_env():
    settings = load_settings({"SECRET_KEY": "s", "API_KEY": "a", "DB_HOST": "h", "LOG_LEVEL": "debug"})
    assert settings["SECRET_KEY"] == "s"
    assert settings["LOG_LEVEL"] == "DEBUG"
    validate(settings)


def test_validate_lists_every_missing_secret():
    with pytest.raises(ConfigError) as exc:
        validate(load_settings({}))
    for key in ("SECRET_KEY", "API_KEY", "SQLALCHEMY_DATABASE_URI"):
        assert key in str(exc.value)


def test_app_refuses_to_start_without_secrets(monkeypatch):
    for var in ("SECRET_KEY", "API_KEY", "DATABASE_URL", "DB_HOST"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(ConfigError):
        create_app()


def test_no_secrets_in_source():
    """Regression guard for the original problem: credentials committed in code."""
    from pathlib import Path

    banned = ["Inv3ntory!2023", "hunter2", "s3cr3t-pr0d-key", "AKIA"]
    root = Path(__file__).resolve().parents[1]
    for path in list((root / "app").rglob("*.py")) + list((root / "app").rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        for needle in banned:
            assert needle not in text, f"{needle!r} found in {path}"
