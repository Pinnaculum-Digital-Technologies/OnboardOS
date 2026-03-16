import os
import threading
import time

from app.agents import nova_runtime
from app.core.state import run_store
from app.models.employee import EmployeeCreate


def test_should_use_real_agent_in_auto_mode_with_api_key(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(nova_runtime.settings, "AGENT_EXECUTION_MODE", "nova_act")
    monkeypatch.setattr(nova_runtime.settings, "NOVA_ACT_API_KEY", "test-key")
    monkeypatch.setattr(nova_runtime.settings, "GITHUB_ORG", "acme")

    assert nova_runtime.should_use_real_agent("slack") is True


def test_browser_profile_uses_saved_session_when_present(tmp_path, monkeypatch) -> None:
    session_dir = tmp_path / "slack"
    session_dir.mkdir()
    (session_dir / "Preferences").write_text("{}", encoding="utf-8")

    monkeypatch.setattr(nova_runtime.settings, "SESSIONS_DIR", str(tmp_path))
    monkeypatch.setattr(nova_runtime.settings, "NOVA_ACT_HEADLESS", True)

    profile = nova_runtime.browser_profile_for("slack")

    assert profile.user_data_dir == str(session_dir)
    assert profile.clone_user_data_dir is True
    assert profile.headless is True
    assert profile.requires_live_auth is False


def test_browser_profile_requires_live_auth_without_saved_session(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime.settings, "SESSIONS_DIR", str(tmp_path))
    monkeypatch.setattr(nova_runtime.settings, "NOVA_ACT_HEADLESS", True)

    profile = nova_runtime.browser_profile_for("gsuite")

    assert profile.user_data_dir is None
    assert profile.clone_user_data_dir is False
    assert profile.headless is False
    assert profile.requires_live_auth is True


def test_real_agent_skip_reason_reports_missing_api_key(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(nova_runtime.settings, "AGENT_EXECUTION_MODE", "nova_act")
    monkeypatch.setattr(nova_runtime.settings, "NOVA_ACT_API_KEY", None)
    monkeypatch.setattr(nova_runtime, "has_nova_act_credentials", lambda: False)

    assert nova_runtime.real_agent_skip_reason("slack") == "NOVA_ACT_API_KEY is not set"


def test_configure_nova_act_environment_sets_api_key(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime.settings, "NOVA_ACT_API_KEY", "test-key")
    monkeypatch.delenv("NOVA_ACT_API_KEY", raising=False)

    nova_runtime.configure_nova_act_environment()

    assert os.environ["NOVA_ACT_API_KEY"] == "test-key"


class FakeSlowNovaAct:
    def __init__(self, *args, **kwargs) -> None:
        pass

    def __enter__(self):
        time.sleep(0.05)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class FakeThreadBoundNovaAct:
    def __init__(self, *args, **kwargs) -> None:
        self.created_thread = threading.get_ident()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


def test_bootstrap_nova_timeout_returns_structured_failure(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime, "NovaAct", FakeSlowNovaAct)

    result = nova_runtime.bootstrap_nova_session(
        run_id="run-1",
        tool="gsuite",
        label="Google Workspace",
        starting_page="https://admin.google.com",
        timeout_seconds=0.01,
    )

    assert result.ok is False
    assert result.nova is None
    assert result.error is not None
    assert "bootstrap timed out" in result.error.lower()


def test_bootstrap_nova_uses_configured_timeout_when_not_explicit(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime, "NovaAct", FakeSlowNovaAct)
    monkeypatch.setattr(nova_runtime.settings, "NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS", 0.01)

    result = nova_runtime.bootstrap_nova_session(
        run_id="run-1",
        tool="slack",
        label="Slack",
        starting_page="https://slack.com/admin",
    )

    assert result.ok is False
    assert result.error is not None
    assert "bootstrap timed out" in result.error.lower()


def test_bootstrap_nova_session_stays_on_current_thread(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime, "NovaAct", FakeThreadBoundNovaAct)

    result = nova_runtime.bootstrap_nova_session(
        run_id="run-1",
        tool="slack",
        label="Slack",
        starting_page="https://slack.com/admin",
        timeout_seconds=1.0,
    )

    assert result.ok is True
    assert result.nova is not None
    assert result.nova.created_thread == threading.get_ident()
    assert result.close is not None
    result.close()
