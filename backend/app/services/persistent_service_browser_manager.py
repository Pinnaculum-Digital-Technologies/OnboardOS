from __future__ import annotations

import json
import shutil
import socket
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from app.core.config import settings


@dataclass(frozen=True)
class PersistentServiceBrowser:
    service_id: str
    profile_path: str
    ws_url: str
    debug_port: int


@dataclass
class _ManagedPersistentBrowser:
    browser: PersistentServiceBrowser
    process: subprocess.Popen[bytes]


class PersistentServiceBrowserManager:
    def __init__(self) -> None:
        self._browsers: dict[str, _ManagedPersistentBrowser] = {}
        self._lock = threading.RLock()

    def ensure_browser(
        self,
        service_id: str,
        profile_path: str,
        start_url: str,
        *,
        force_restart: bool = False,
        headless: bool = False,
    ) -> PersistentServiceBrowser:
        resolved_profile_path = str(Path(profile_path))
        Path(resolved_profile_path).mkdir(parents=True, exist_ok=True)

        with self._lock:
            current = self._browsers.get(service_id)
            if current is not None and not self._process_alive(current.process):
                self._terminate(current.process)
                self._browsers.pop(service_id, None)
                current = None

            if current is not None and not force_restart:
                return current.browser

            if current is not None:
                self._terminate(current.process)
                self._browsers.pop(service_id, None)

            debug_port = _free_port()
            process = self._launch_browser(resolved_profile_path, start_url, debug_port, headless=headless)
            try:
                ws_url = _wait_for_ws_url(debug_port, timeout_seconds=settings.NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS)
            except Exception:
                self._terminate(process)
                raise

            browser = PersistentServiceBrowser(
                service_id=service_id,
                profile_path=resolved_profile_path,
                ws_url=ws_url,
                debug_port=debug_port,
            )
            self._browsers[service_id] = _ManagedPersistentBrowser(browser=browser, process=process)
            return browser

    def get_browser(self, service_id: str) -> PersistentServiceBrowser | None:
        with self._lock:
            current = self._browsers.get(service_id)
            if current is None:
                return None
            if not self._process_alive(current.process):
                self._terminate(current.process)
                self._browsers.pop(service_id, None)
                return None
            return current.browser

    def close_browser(self, service_id: str) -> None:
        with self._lock:
            current = self._browsers.pop(service_id, None)
        if current is None:
            return
        self._terminate(current.process)

    @staticmethod
    def _process_alive(process: subprocess.Popen[bytes]) -> bool:
        return process.poll() is None

    @staticmethod
    def _terminate(process: subprocess.Popen[bytes]) -> None:
        if process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

    def _launch_browser(self, profile_path: str, start_url: str, debug_port: int, *, headless: bool) -> subprocess.Popen[bytes]:
        executable = _resolve_chrome_executable()
        command = [
            executable,
            f"--remote-debugging-port={debug_port}",
            f"--user-data-dir={profile_path}",
            "--profile-directory=Default",
            "--new-window",
            "--no-first-run",
            "--no-default-browser-check",
            "--window-size=1600,900",
            "--disable-background-networking",
            "--disable-sync",
            "--remote-allow-origins=https://chrome-devtools-frontend.appspot.com",
            *(["--headless=new"] if headless else []),
            start_url,
        ]
        return subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _resolve_chrome_executable() -> str:
    explicit_candidate = _resolve_executable_candidate(settings.CHROME_BIN)
    if explicit_candidate is not None:
        return explicit_candidate

    candidates = (
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium-browser"),
        shutil.which("chromium"),
        "/opt/google/chrome/chrome",
    )
    for candidate in candidates:
        resolved_candidate = _resolve_executable_candidate(candidate)
        if resolved_candidate is not None:
            return resolved_candidate
    raise RuntimeError("Chrome executable not found. Set CHROME_BIN in the backend environment.")


def _resolve_executable_candidate(candidate: str | None) -> str | None:
    if not candidate:
        return None
    if Path(candidate).exists():
        return str(candidate)
    resolved = shutil.which(candidate)
    if resolved:
        return resolved
    return None


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        return int(sock.getsockname()[1])


def _wait_for_ws_url(debug_port: int, *, timeout_seconds: float) -> str:
    deadline = time.monotonic() + timeout_seconds
    endpoint = f"http://127.0.0.1:{debug_port}/json/version"
    while time.monotonic() < deadline:
        try:
            with urlopen(endpoint, timeout=1) as response:
                payload = json.load(response)
            ws_url = payload.get("webSocketDebuggerUrl")
            if ws_url:
                return str(ws_url)
        except (OSError, URLError, ValueError, json.JSONDecodeError):
            time.sleep(0.25)
            continue
        time.sleep(0.25)
    raise RuntimeError("Persistent browser did not expose a CDP endpoint in time.")


_manager: PersistentServiceBrowserManager | None = None


def build_persistent_service_browser_manager() -> PersistentServiceBrowserManager:
    global _manager
    if _manager is None:
        _manager = PersistentServiceBrowserManager()
    return _manager
