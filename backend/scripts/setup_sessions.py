"""
Persist authenticated browser sessions for each admin tool.

Usage:
    python scripts/setup_sessions.py
"""

from __future__ import annotations

import os

try:
    from nova_act import NovaAct
except Exception as exc:  # pragma: no cover - operator script
    raise RuntimeError("nova-act must be installed before running setup_sessions.py") from exc


TOOLS = {
    "gsuite": "https://admin.google.com",
    "slack": "https://slack.com/admin",
}


def main() -> None:
    sessions_dir = os.environ.get("SESSIONS_DIR", "./sessions")
    github_org = os.environ.get("GITHUB_ORG", "YOUR_ORG")
    tools = {
        **TOOLS,
        "github": f"https://github.com/orgs/{github_org}/people",
    }

    for tool, url in tools.items():
        path = os.path.join(sessions_dir, tool)
        os.makedirs(path, exist_ok=True)

        print(f"\n{'=' * 50}")
        print(f"{tool.upper()} -> {url}")
        print(f"Session dir: {path}")
        print(f"{'=' * 50}")

        with NovaAct(
            starting_page=url,
            user_data_dir=path,
            clone_user_data_dir=False,
            headless=False,
        ):
            input(f"Log into {tool} admin, then press ENTER to save the session... ")
            print(f"Saved session to {path}")

    print("\nAll sessions saved.")


if __name__ == "__main__":
    main()
