#!/usr/bin/env python3
"""
Browser profile setup for OnboardOS Nova Act agents.

Run this script once per service to save an authenticated admin session.
The agent will reuse the saved session on subsequent onboarding runs,
skipping the live sign-in HITL step.

Usage:
    python setup_profile.py gsuite
    python setup_profile.py slack
    python setup_profile.py github

The script opens a visible browser pointed at the service admin page.
Sign in manually, complete MFA/SSO, then press Enter in the terminal
to save the session.
"""
from __future__ import annotations

import os
import sys

# Ensure the backend package is importable
sys.path.insert(0, os.path.dirname(__file__))

from app.core.config import settings
from app.agents.nova_runtime import (
    configure_nova_act_environment,
    session_dir_for,
    NovaAct,
    NOVA_ACT_AVAILABLE,
)

SERVICE_START_PAGES: dict[str, str] = {
    "gsuite": "https://admin.google.com/ac/users",
    "slack": "https://slack.com/admin",
    "github": f"https://github.com/orgs/{settings.GITHUB_ORG}/people",
}


def setup_profile(tool: str) -> None:
    if not NOVA_ACT_AVAILABLE:
        print("ERROR: nova-act is not installed. Run: pip install nova-act")
        sys.exit(1)

    configure_nova_act_environment()

    if tool not in SERVICE_START_PAGES:
        print(f"ERROR: Unknown tool '{tool}'. Choose from: {', '.join(SERVICE_START_PAGES)}")
        sys.exit(1)

    profile_dir = session_dir_for(tool)
    start_page = SERVICE_START_PAGES[tool]

    print(f"\n  Tool:         {tool}")
    print(f"  Profile dir:  {profile_dir}")
    print(f"  Start page:   {start_page}\n")

    os.makedirs(profile_dir, exist_ok=True)

    print("Opening browser — sign in to the admin console, complete MFA/SSO,")
    print("then come back here and press Enter to save the session.\n")

    with NovaAct(
        starting_page=start_page,
        user_data_dir=profile_dir,
        clone_user_data_dir=False,
        headless=False,
        ignore_https_errors=True,
    ):
        input(">>> Press Enter once you are signed in and ready to save <<<\n")

    print(f"Session saved to {profile_dir}")
    print(f"The {tool} agent will now use this saved session automatically.\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    setup_profile(sys.argv[1])
