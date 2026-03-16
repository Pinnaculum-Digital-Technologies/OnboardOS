from __future__ import annotations

from app.services import persistent_service_browser_manager


def test_resolve_chrome_executable_supports_command_name_from_env(monkeypatch) -> None:
    monkeypatch.setattr(persistent_service_browser_manager.settings, "CHROME_BIN", "custom-chrome")
    monkeypatch.setattr(
        persistent_service_browser_manager.shutil,
        "which",
        lambda command: "/opt/custom/chrome" if command == "custom-chrome" else None,
    )

    resolved = persistent_service_browser_manager._resolve_chrome_executable()

    assert resolved == "/opt/custom/chrome"
