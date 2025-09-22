import os
from pathlib import Path

from chatshop.config.settings import AppSettings, load_settings


def test_defaults_without_env(monkeypatch, tmp_path):
    # Ensure no env vars are present and there's no .env file in cwd
    monkeypatch.chdir(tmp_path)
    for key in ["APP_ENV", "LOG_LEVEL", "API_HOST", "API_PORT", "DB_URL", "OPENAI_API_KEY", "CORS_ORIGINS"]:
        monkeypatch.delenv(key, raising=False)

    s = AppSettings()
    assert s.app_env == "local"
    assert s.log_level == "INFO"
    assert s.api_host == "127.0.0.1"
    assert s.api_port == 8000
    assert s.db_url is None
    assert s.openai_api_key is None
    assert s.cors_origins == []


def test_env_file_loading_and_cors_parsing(monkeypatch, tmp_path):
    # Create an isolated .env file and change cwd to it so AppSettings reads it
    env_text = "\n".join(
        [
            "APP_ENV=prod",
            "LOG_LEVEL=DEBUG",
            "API_HOST=0.0.0.0",
            "API_PORT=9000",
            "DB_URL=postgresql+asyncpg://user:pass@host:5432/dbname",
            "OPENAI_API_KEY=sk-test",
            "CORS_ORIGINS=http://a.com, http://b.com",
            "",
        ]
    )
    (tmp_path / ".env").write_text(env_text, encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    # Clear real env so only the local .env applies
    for key in ["APP_ENV", "LOG_LEVEL", "API_HOST", "API_PORT", "DB_URL", "OPENAI_API_KEY", "CORS_ORIGINS"]:
        monkeypatch.delenv(key, raising=False)

    s = AppSettings()

    assert s.app_env == "prod"
    assert s.log_level == "DEBUG"
    assert s.api_host == "0.0.0.0"
    assert s.api_port == 9000
    assert s.db_url == "postgresql+asyncpg://user:pass@host:5432/dbname"
    assert s.openai_api_key == "sk-test"
    assert s.cors_origins == ["http://a.com", "http://b.com"]


def test_load_settings_is_cached(monkeypatch, tmp_path):
    # Use a temp .env with an override and ensure load_settings caches the instance
    (tmp_path / ".env").write_text("API_PORT=1234\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    # Reset cache to ensure fresh load
    load_settings.cache_clear()  # type: ignore[attr-defined]

    s1 = load_settings()
    s2 = load_settings()

    assert s1 is s2
    assert s1.api_port == 1234