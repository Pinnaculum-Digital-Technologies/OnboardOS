from app.services import secrets


def test_tool_secret_name_uses_configured_prefix(monkeypatch) -> None:
    monkeypatch.setattr(secrets.settings, "SECRETS_PREFIX", "custom-prefix")
    assert secrets.tool_secret_name("gsuite") == "custom-prefix/gsuite"


def test_get_secret_returns_mock_secret_when_enabled(monkeypatch) -> None:
    secrets.get_secret.cache_clear()
    monkeypatch.setattr(secrets.settings, "USE_MOCK_SECRETS", True)

    secret = secrets.get_secret("onboardos/gsuite")

    assert secret["note"] == "mock session-backed secret"
    secrets.get_secret.cache_clear()
