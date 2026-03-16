from app.models.runtime import RuntimeConfigUpdate
from app.services import runtime_config


def test_get_runtime_config_reports_missing_backend_key(monkeypatch) -> None:
    monkeypatch.setattr(runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(runtime_config.settings, "AGENT_EXECUTION_MODE", "nova_act")
    monkeypatch.setattr(runtime_config.settings, "NOVA_ACT_API_KEY", None)
    monkeypatch.setattr(runtime_config.settings, "GITHUB_ORG", "YOUR_ORG")
    monkeypatch.setattr(runtime_config, "has_nova_act_credentials", lambda: False)

    config = runtime_config.get_runtime_config()

    assert config.nova_act_api_key_set is False
    assert "NOVA_ACT_API_KEY is not configured for the backend." in config.issues
    assert any(tool.tool == "slack" and tool.live_enabled is False for tool in config.tools)


def test_update_runtime_config_persists_env_file(tmp_path, monkeypatch) -> None:
    env_path = tmp_path / ".env"

    monkeypatch.setattr(runtime_config, "ENV_PATH", env_path)
    monkeypatch.setattr(runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(runtime_config.settings, "NOVA_ACT_API_KEY", None)
    monkeypatch.setattr(runtime_config.settings, "GITHUB_ORG", "YOUR_ORG")
    monkeypatch.setattr(runtime_config.settings, "AGENT_EXECUTION_MODE", "nova_act")
    monkeypatch.setattr(runtime_config.settings, "NOVA_ACT_HEADLESS", True)

    config = runtime_config.update_runtime_config(
        RuntimeConfigUpdate(
            nova_act_api_key="live-key",
            github_org="acme-inc",
            agent_execution_mode="nova_act",
            nova_act_headless=False,
            persist_to_env=True,
        )
    )

    assert config.nova_act_api_key_set is True
    assert config.github_org == "acme-inc"
    assert config.agent_execution_mode == "nova_act"
    assert config.nova_act_headless is False
    assert 'NOVA_ACT_API_KEY="live-key"' in env_path.read_text(encoding="utf-8")


def test_get_runtime_config_reports_live_readiness_when_a_tool_can_run(monkeypatch) -> None:
    monkeypatch.setattr(runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(runtime_config.settings, "AGENT_EXECUTION_MODE", "nova_act")
    monkeypatch.setattr(runtime_config.settings, "NOVA_ACT_API_KEY", "live-key")
    monkeypatch.setattr(runtime_config.settings, "GITHUB_ORG", "YOUR_ORG")
    monkeypatch.setattr(runtime_config, "has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(runtime_config, "real_agent_preflight_error", lambda tool: None if tool == "slack" else "Blocked")
    monkeypatch.setattr(runtime_config, "existing_session_dir", lambda tool: None)

    config = runtime_config.get_runtime_config()

    assert config.nova_act_api_key_set is True
    assert config.agent_execution_mode == "nova_act"
    assert config.live_agent_ready is True
    assert config.all_tools_live_ready is False
    assert "Some tools still need configuration: Google Workspace, GitHub." in config.issues
    assert any(
        tool.tool == "slack"
        and tool.live_enabled is True
        and tool.mode == "live_auth"
        and "visible browser" in tool.detail
        for tool in config.tools
    )
