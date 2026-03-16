from __future__ import annotations

from urllib.parse import urlparse
from typing import Any


REAUTH_MESSAGE = "Saved session reopened on a sign-in page. Re-authentication is required before onboarding can continue."


def saved_session_reauth_message(nova: Any) -> str | None:
    page = getattr(nova, "page", None)
    if page is None:
        return None

    current_url = getattr(page, "url", "") or ""
    title = ""
    title_reader = getattr(page, "title", None)
    if callable(title_reader):
        try:
            title = title_reader() or ""
        except Exception:
            title = ""

    parsed = urlparse(current_url)
    hostname = (parsed.hostname or "").lower()
    path = (parsed.path or "").lower()
    combined = f"{current_url} {title}".lower()
    auth_keywords = ("sign in", "signin", "log in", "login", "password", "authenticate")

    if hostname.startswith("signin."):
        return REAUTH_MESSAGE
    if any(segment in path for segment in ("/signin", "/login", "/auth", "/password")):
        return REAUTH_MESSAGE
    if any(keyword in combined for keyword in auth_keywords):
        return REAUTH_MESSAGE
    return None
