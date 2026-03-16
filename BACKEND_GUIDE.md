# OnboardOS · Backend Implementation Guide

> **Stack:** Python 3.11 · FastAPI · Pydantic v2 · pydantic-settings · Nova Act SDK · boto3 · uvicorn
>
> This guide is sequential. Each section depends on the ones before it. The **> Why** callouts explain every non-obvious decision.

---

## Contents

1. [Project Initialization](#1-project-initialization)
2. [Directory Structure](#2-directory-structure)
3. [Settings & Configuration](#3-settings--configuration)
4. [Pydantic Models](#4-pydantic-models)
5. [In-Memory State Store](#5-in-memory-state-store)
6. [FastAPI Application](#6-fastapi-application)
7. [Router — Onboarding](#7-router--onboarding)
8. [Router — HITL](#8-router--hitl)
9. [Router — WebSocket](#9-router--websocket)
10. [Nova Act Session Setup (one-time)](#10-nova-act-session-setup-one-time)
11. [HITL Callbacks](#11-hitl-callbacks)
12. [Orchestrator](#12-orchestrator)
13. [Agent — GSuite](#13-agent--gsuite)
14. [Agent — Slack](#14-agent--slack)
15. [Agent — GitHub](#15-agent--github)
16. [Service — Secrets Manager](#16-service--secrets-manager)
17. [Service — Audit Logging](#17-service--audit-logging)
18. [Service — WebSocket Broadcast](#18-service--websocket-broadcast)
19. [Service — Nova 2 Sonic](#19-service--nova-2-sonic)
20. [Error Handling](#20-error-handling)
21. [Environment Variables](#21-environment-variables)
22. [Running Locally](#22-running-locally)
23. [requirements.txt](#23-requirementstxt)

---

## 1. Project Initialization

```bash
mkdir backend && cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install fastapi "uvicorn[standard]" \
  pydantic pydantic-settings \
  boto3 nova-act \
  python-dotenv python-multipart httpx
```

---

## 2. Directory Structure

```
backend/
├── app/
│   ├── main.py                   # FastAPI app factory + CORS + lifespan
│   ├── api/
│   │   ├── __init__.py
│   │   ├── onboarding.py         # POST /api/onboard  GET /api/runs
│   │   ├── hitl.py               # POST /api/runs/{id}/proceed|skip
│   │   └── websocket.py          # WS  /ws/runs/{id}
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── orchestrator.py       # Tool resolution + parallel dispatch
│   │   ├── hitl_callbacks.py     # HumanInputCallbacksBase implementation
│   │   ├── gsuite_agent.py
│   │   ├── slack_agent.py
│   │   └── github_agent.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── secrets.py            # AWS Secrets Manager
│   │   ├── audit.py              # In-memory + CloudWatch logging
│   │   ├── broadcast.py          # Thread→async WebSocket bridge
│   │   └── sonic.py              # Voice delivery handoff (mock / telephony)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── employee.py
│   │   ├── run.py
│   │   └── agent.py
│   └── core/
│       ├── __init__.py
│       ├── config.py             # pydantic-settings
│       └── state.py              # In-memory run store + HITL event registry
├── scripts/
│   └── setup_sessions.py        # One-time browser session saver
├── tests/
│   ├── test_api.py
│   ├── test_orchestrator.py
│   └── test_hitl.py
├── .env
├── .env.example
├── requirements.txt
└── Dockerfile
```

---

## 3. Settings & Configuration

### `app/core/config.py`

```python
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Application
    APP_ENV:      str = "development"
    FRONTEND_URL: str = "http://localhost:5173"
    SECRET_KEY:   str = "change-me-in-production"

    # AWS
    AWS_REGION:             str = "us-east-1"
    AWS_S3_BUCKET:          str = "onboardos-agent-artifacts"
    CLOUDWATCH_LOG_GROUP:   str = "/onboardos/agents"

    # Nova Act — API key for dev, IAM role for production
    NOVA_ACT_API_KEY: str | None = None

    # Path where persistent browser sessions are stored
    SESSIONS_DIR: str = "./sessions"

    # Dev convenience: skip AWS calls entirely
    USE_MOCK_SECRETS: bool = False

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
```

> **`@lru_cache` on `get_settings`** ensures the `.env` file is read exactly once per process, not on every import. This matters when running with `--reload` — Uvicorn restarts the process entirely, so a fresh read is correct.

---

## 4. Pydantic Models

### `app/models/employee.py`

```python
from pydantic import BaseModel, EmailStr
from typing import Literal

Role = Literal["software_engineer", "designer", "sales", "manager"]


class EmployeeCreate(BaseModel):
    full_name:       str
    email:           EmailStr
    role:            Role
    department:      str
    start_date:      str       # ISO date string e.g. "2026-03-17"
    manager_name:    str
    tools_requested: list[str] = []
```

### `app/models/agent.py`

```python
from pydantic import BaseModel
from typing import Literal

AgentStatusValue = Literal["queued", "running", "blocked", "complete", "failed"]


class AgentStatus(BaseModel):
    id:               str
    tool:             str
    name:             str
    icon:             str
    status:           AgentStatusValue = "queued"
    progress:         int = 0
    current_step:     str | None = None
    completed_steps:  list[str] = []
    error:            str | None = None
    duration_seconds: float | None = None
```

### `app/models/run.py`

```python
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
from .employee import EmployeeCreate
from .agent import AgentStatus

RunStatus   = Literal["pending", "running", "blocked", "complete", "failed", "complete_with_errors"]
BlockerType = Literal["approval", "ui_takeover"]
LogLevel    = Literal["info", "warn", "error", "success"]


class Blocker(BaseModel):
    id:             str      = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_name:     str
    blocker_type:   BlockerType
    description:    str
    screenshot_url: str | None = None
    step:           int
    step_label:     str
    resolved:       bool     = False
    resolution:     str | None = None
    created_at:     datetime = Field(default_factory=datetime.utcnow)


class AuditEntry(BaseModel):
    id:        str      = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    icon:      str
    message:   str
    level:     LogLevel = "info"
    agent:     str | None = None   # tool name, or None for orchestrator events


class OnboardingRun(BaseModel):
    id:               str      = Field(default_factory=lambda: str(uuid.uuid4()))
    employee:         EmployeeCreate
    status:           RunStatus = "pending"
    agents:           list[AgentStatus] = []
    blockers:         list[Blocker]     = []
    audit_log:        list[AuditEntry]  = []
    created_at:       datetime          = Field(default_factory=datetime.utcnow)
    completed_at:     datetime | None   = None
    duration_seconds: float | None      = None
```

---

## 5. In-Memory State Store

For the hackathon, a dict-based store is fast enough. Replace with Redis or DynamoDB post-launch.

### `app/core/state.py`

```python
import threading
import uuid
from datetime import datetime
from app.models.run import OnboardingRun, Blocker, AuditEntry
from app.models.agent import AgentStatus
from app.models.employee import EmployeeCreate

TOOL_CONFIG: dict[str, dict] = {
    "gsuite": {"name": "Google Workspace", "icon": "🔵"},
    "slack":  {"name": "Slack",            "icon": "💜"},
    "github": {"name": "GitHub",           "icon": "⚫"},
    "jira":   {"name": "Jira",             "icon": "🔷"},
    "zoom":   {"name": "Zoom",             "icon": "🔵"},
}

TERMINAL_STATUSES = {"complete", "failed", "complete_with_errors"}


class RunStore:
    """
    Thread-safe in-memory store for all onboarding run state.
    Every write acquires a Lock — agents run in threads and mutate state concurrently.
    """

    def __init__(self) -> None:
        self._runs: dict[str, OnboardingRun] = {}
        self._lock = threading.Lock()

    # ── Read ──────────────────────────────────────────────────────────────

    def get(self, run_id: str) -> OnboardingRun | None:
        return self._runs.get(run_id)

    def list_all(self) -> list[OnboardingRun]:
        return sorted(self._runs.values(), key=lambda r: r.created_at, reverse=True)

    # ── Write ─────────────────────────────────────────────────────────────

    def create(self, employee: EmployeeCreate, tools: list[str]) -> OnboardingRun:
        run = OnboardingRun(
            employee=employee,
            agents=[
                AgentStatus(
                    id=str(uuid.uuid4()),
                    tool=t,
                    name=TOOL_CONFIG[t]["name"],
                    icon=TOOL_CONFIG[t]["icon"],
                )
                for t in tools
                if t in TOOL_CONFIG
            ],
        )
        with self._lock:
            self._runs[run.id] = run
        return run

    def set_status(self, run_id: str, status: str) -> None:
        with self._lock:
            run = self._runs.get(run_id)
            if not run:
                return
            run.status = status  # type: ignore[assignment]
            if status in TERMINAL_STATUSES:
                run.completed_at = datetime.utcnow()
                if run.created_at:
                    delta = run.completed_at - run.created_at
                    run.duration_seconds = round(delta.total_seconds(), 1)

    def update_agent(self, run_id: str, tool: str, **kwargs: object) -> None:
        with self._lock:
            run = self._runs.get(run_id)
            if not run:
                return
            for agent in run.agents:
                if agent.tool == tool:
                    for k, v in kwargs.items():
                        setattr(agent, k, v)
                    return

    def complete_step(self, run_id: str, tool: str, step: str) -> None:
        """Move current_step to completed_steps and clear current_step."""
        with self._lock:
            run = self._runs.get(run_id)
            if not run:
                return
            for agent in run.agents:
                if agent.tool == tool:
                    agent.completed_steps.append(step)
                    agent.current_step = None
                    return

    def add_blocker(self, run_id: str, **kwargs: object) -> str:
        blocker = Blocker(**kwargs)  # type: ignore[arg-type]
        with self._lock:
            run = self._runs.get(run_id)
            if run:
                run.blockers.append(blocker)
                run.status = "blocked"  # type: ignore[assignment]
        return blocker.id

    def resolve_blocker(self, run_id: str, blocker_id: str, resolution: str = "resolved") -> None:
        with self._lock:
            run = self._runs.get(run_id)
            if not run:
                return
            for b in run.blockers:
                if b.id == blocker_id:
                    b.resolved = True
                    b.resolution = resolution
                    break
            # Resume run if no remaining active blockers
            if not any(not b.resolved for b in run.blockers):
                run.status = "running"  # type: ignore[assignment]

    def add_log(
        self,
        run_id: str,
        icon: str,
        message: str,
        level: str = "info",
        agent: str | None = None,
    ) -> None:
        entry = AuditEntry(icon=icon, message=message, level=level, agent=agent)  # type: ignore[arg-type]
        with self._lock:
            run = self._runs.get(run_id)
            if run:
                run.audit_log.append(entry)


# ── Singletons ──────────────────────────────────────────────────────────────

run_store = RunStore()

# HITL event registry.
# Key: "{run_id}:{blocker_id}"
# Value: threading.Event — set() by the API when HR presses "Proceed"
# The agent thread calls event.wait(), blocking until set.
hitl_events: dict[str, threading.Event] = {}
```

> **Why `threading.Event` not `asyncio.Event`?** Nova Act agents run inside threads spawned by `ThreadPoolExecutor`. `asyncio.Event.wait()` is a coroutine — it cannot block a thread. `threading.Event.wait()` blocks the thread correctly. The FastAPI API handler (async) calls `event.set()`, which is thread-safe.

---

## 6. FastAPI Application

### `app/main.py`

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import onboarding, hitl, websocket
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"OnboardOS starting in {settings.APP_ENV} mode")
    yield
    print("OnboardOS shutting down")


app = FastAPI(
    title="OnboardOS API",
    description="AI-powered employee onboarding using Amazon Nova Act",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(onboarding.router, prefix="/api")
app.include_router(hitl.router,       prefix="/api")
app.include_router(websocket.router)


@app.get("/health", tags=["ops"])
def health() -> dict:
    return {"status": "ok", "env": settings.APP_ENV}
```

---

## 7. Router — Onboarding

### `app/api/onboarding.py`

```python
from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.models.employee import EmployeeCreate
from app.models.run import OnboardingRun
from app.core.state import run_store
from app.agents.orchestrator import start_onboarding_run, resolve_tool_list

router = APIRouter(tags=["onboarding"])


@router.post("/onboard", response_model=OnboardingRun, status_code=201)
async def create_run(employee: EmployeeCreate, background_tasks: BackgroundTasks):
    """
    Starts a new onboarding run. Returns immediately with a run ID.
    Agents run asynchronously in the background.
    """
    tools = resolve_tool_list(employee.role, employee.tools_requested)
    run   = run_store.create(employee, tools)

    # MVP-only: BackgroundTasks runs inside the API process after the response is sent.
    # The function itself uses ThreadPoolExecutor internally for parallel agents.
    background_tasks.add_task(start_onboarding_run, run.id, employee, tools)

    return run


@router.get("/runs", response_model=list[OnboardingRun])
async def list_runs():
    return run_store.list_all()


@router.get("/runs/{run_id}", response_model=OnboardingRun)
async def get_run(run_id: str):
    run = run_store.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/runs/{run_id}/log")
async def get_audit_log(run_id: str):
    run = run_store.get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run_id": run_id, "entries": run.audit_log}
```

> **MVP note:** `BackgroundTasks` is acceptable here because run state is in memory and the same API process owns the work. Once runs need retries, durability across restarts, or multi-instance scaling, move this trigger to a real worker queue.

---

## 8. Router — HITL

### `app/api/hitl.py`

```python
from fastapi import APIRouter, HTTPException
from app.core.state import run_store, hitl_events

router = APIRouter(tags=["hitl"])


@router.post("/runs/{run_id}/proceed")
async def proceed(run_id: str, blocker_id: str):
    """
    Called when HR has manually resolved the blocker
    (entered MFA, solved CAPTCHA, etc.).
    Unblocks the waiting agent thread.
    """
    if not run_store.get(run_id):
        raise HTTPException(status_code=404, detail="Run not found")

    key   = f"{run_id}:{blocker_id}"
    event = hitl_events.get(key)

    if not event:
        raise HTTPException(status_code=404, detail="Blocker not found or already resolved")

    # thread-safe — can be called from an async context
    event.set()
    run_store.resolve_blocker(run_id, blocker_id, resolution="approved")

    return {"status": "resumed", "blocker_id": blocker_id}


@router.post("/runs/{run_id}/skip")
async def skip(run_id: str, blocker_id: str):
    """
    HR chose to skip this tool entirely.
    Sets the event so the agent thread exits, marks agent skipped.
    """
    if not run_store.get(run_id):
        raise HTTPException(status_code=404, detail="Run not found")

    key   = f"{run_id}:{blocker_id}"
    event = hitl_events.get(key)
    if event:
        event.set()

    run_store.resolve_blocker(run_id, blocker_id, resolution="skipped")

    return {"status": "skipped", "blocker_id": blocker_id}
```

---

## 9. Router — WebSocket

### `app/api/websocket.py`

```python
from collections import defaultdict
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["websocket"])

# Active connections per run_id — populated when frontend connects
_connections: dict[str, list[WebSocket]] = defaultdict(list)


@router.websocket("/ws/runs/{run_id}")
async def run_ws(websocket: WebSocket, run_id: str) -> None:
    await websocket.accept()
    _connections[run_id].append(websocket)

    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        _connections[run_id].remove(websocket)
        if not _connections[run_id]:
            del _connections[run_id]


async def broadcast(run_id: str, event_type: str, payload: dict | None = None) -> None:
    """
    Push a JSON event to every client watching this run.
    Dead connections are removed silently.
    """
    if run_id not in _connections:
        return

    message = {"type": event_type, **(payload or {})}
    dead: list[WebSocket] = []

    for ws in list(_connections[run_id]):
        try:
            await ws.send_json(message)
        except Exception:
            dead.append(ws)

    for ws in dead:
        try:
            _connections[run_id].remove(ws)
        except ValueError:
            pass
```

---

## 10. Nova Act Session Setup (one-time)

Before agents can run without MFA prompts, you must save an authenticated browser session for each tool's admin account.

### `scripts/setup_sessions.py`

```python
"""
Run ONCE per tool to persist admin browser sessions.
After this script, agents start already authenticated.

Usage:
    python scripts/setup_sessions.py
"""
import os
from nova_act import NovaAct

TOOLS = {
    "gsuite": "https://admin.google.com",
    "slack":  "https://slack.com/admin",
    "github": "https://github.com/orgs/YOUR_ORG/people",
}

sessions_dir = os.environ.get("SESSIONS_DIR", "./sessions")

for tool, url in TOOLS.items():
    path = os.path.join(sessions_dir, tool)
    os.makedirs(path, exist_ok=True)

    print(f"\n{'─'*50}")
    print(f"  {tool.upper()} → {url}")
    print(f"  Session dir: {path}")
    print(f"{'─'*50}")

    with NovaAct(
        starting_page=url,
        user_data_dir=path,
        clone_user_data_dir=False,  # Write to the actual dir — not a clone
        headless=False,             # Visible window so you can log in manually
    ) as nova:
        input(f"\nLog into {tool} admin. Press ENTER when done → ")
        print(f"✓ Session saved to {path}")

print("\n✅ All sessions saved. Agents will start pre-authenticated.")
```

> **`clone_user_data_dir=False`** writes the session back to the actual directory. During agent runs, set `clone_user_data_dir=True` — each agent gets an isolated copy so parallel sessions don't collide.

---

## 11. HITL Callbacks

This is the most critical piece of backend architecture. When a Nova Act agent hits a blocker, the SDK calls these methods. The agent thread blocks until HR acts.

### `app/agents/hitl_callbacks.py`

```python
import threading
from nova_act.tools.human.interface.human_input_callback import (
    ApprovalResponse,
    HumanInputCallbacksBase,
    UiTakeoverResponse,
)
from app.core.state import run_store, hitl_events
from app.services.audit import log_event
from app.services.broadcast import broadcast_sync


class OnboardOSCallbacks(HumanInputCallbacksBase):
    """
    HITL implementation for OnboardOS agents.

    Sequence when a blocker is hit:
        1. SDK calls approve() or ui_takeover()
        2. We create a Blocker record in run_store
        3. We push a WebSocket event → frontend shows BlockerNotification
        4. We create a threading.Event and block on event.wait()
        5. HR presses "Proceed" → POST /api/runs/{id}/proceed
        6. API handler calls event.set()
        7. event.wait() unblocks → we return to the SDK
        8. Agent resumes from exactly where it paused
    """

    def __init__(self, run_id: str, agent_name: str, tool: str) -> None:
        self.run_id     = run_id
        self.agent_name = agent_name
        self.tool       = tool

    # ── SDK entry points ──────────────────────────────────────────────────

    def approve(self, message: str) -> ApprovalResponse:
        """Agent needs binary approval before taking an action."""
        blocker_id = self._create_blocker(
            blocker_type="approval",
            description=message,
            step_label="Approval required",
        )

        log_event(self.run_id, "⏸", f"{self.agent_name}: approval needed — {message}", "warn", self.tool)
        broadcast_sync(self.run_id, "blocker_created", {"blocker_id": blocker_id})

        self._wait(blocker_id)

        # Check whether HR approved or skipped
        run      = run_store.get(self.run_id)
        blocker  = next((b for b in (run.blockers if run else [])), None)
        approved = (blocker.resolution == "approved") if blocker else False

        action = "approved" if approved else "denied/skipped"
        log_event(self.run_id, "▶", f"{self.agent_name}: resumed — {action}", "info", self.tool)
        broadcast_sync(self.run_id, "blocker_resolved", {"blocker_id": blocker_id})

        return ApprovalResponse(approved=approved)

    def ui_takeover(self, message: str) -> UiTakeoverResponse:
        """Agent cannot proceed — screen requires human interaction (MFA, CAPTCHA, etc.)."""
        blocker_id = self._create_blocker(
            blocker_type="ui_takeover",
            description=message,
            step_label=self._classify_screen(message),
        )

        log_event(self.run_id, "⚠", f"{self.agent_name}: UI blocker — {message}", "warn", self.tool)
        broadcast_sync(self.run_id, "blocker_created", {"blocker_id": blocker_id, "agent": self.agent_name})

        self._wait(blocker_id)

        log_event(self.run_id, "▶", f"{self.agent_name}: agent control restored", "info", self.tool)
        broadcast_sync(self.run_id, "blocker_resolved", {"blocker_id": blocker_id})

        return UiTakeoverResponse(completed=True)

    # ── Internals ─────────────────────────────────────────────────────────

    def _create_blocker(self, blocker_type: str, description: str, step_label: str) -> str:
        run    = run_store.get(self.run_id)
        agents = run.agents if run else []
        step   = next(
            (len(a.completed_steps) + 1 for a in agents if a.tool == self.tool),
            0,
        )
        return run_store.add_blocker(
            run_id=self.run_id,
            agent_name=self.agent_name,
            blocker_type=blocker_type,
            description=description,
            step=step,
            step_label=step_label,
        )

    def _wait(self, blocker_id: str) -> None:
        """
        Register a threading.Event, then block this agent thread on it.
        The FastAPI API handler calls event.set() when HR responds.
        """
        key   = f"{self.run_id}:{blocker_id}"
        event = threading.Event()
        hitl_events[key] = event
        event.wait()              # Blocks the agent thread — no timeout
        hitl_events.pop(key, None)

    @staticmethod
    def _classify_screen(message: str) -> str:
        m = message.lower()
        if "mfa" in m or "two-factor" in m or "authenticator" in m:
            return "MFA verification required"
        if "captcha" in m:
            return "CAPTCHA detected"
        if "login" in m or "sign in" in m:
            return "Login required"
        return "Manual action required"
```

---

## 12. Orchestrator

### `app/agents/orchestrator.py`

```python
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.models.employee import EmployeeCreate
from app.core.state import run_store
from app.services.audit import log_event
from app.services.broadcast import broadcast_sync
from app.services.sonic import send_welcome_voice_handoff
from app.agents.gsuite_agent import run_gsuite_agent
from app.agents.slack_agent import run_slack_agent
from app.agents.github_agent import run_github_agent

# Maps role → default tool set
ROLE_DEFAULTS: dict[str, list[str]] = {
    "software_engineer": ["gsuite", "slack", "github"],
    "designer":          ["gsuite", "slack"],
    "sales":             ["gsuite", "slack"],
    "manager":           ["gsuite", "slack", "github"],
}

AGENT_MAP = {
    "gsuite": run_gsuite_agent,
    "slack":  run_slack_agent,
    "github": run_github_agent,
}


def resolve_tool_list(role: str, requested: list[str]) -> list[str]:
    """
    Merge role-based defaults with explicitly requested tools.
    Preserves order (defaults first), deduplicates, filters to known agents.
    """
    defaults = ROLE_DEFAULTS.get(role, ["gsuite", "slack"])
    merged   = list(dict.fromkeys(defaults + requested))  # dedup, preserve order
    return [t for t in merged if t in AGENT_MAP]


def start_onboarding_run(run_id: str, employee: EmployeeCreate, tools: list[str]) -> None:
    """
    Called from FastAPI BackgroundTasks in the MVP architecture.
    Dispatches all agents in parallel, collects results, updates final status.
    """
    t_start = time.time()

    run_store.set_status(run_id, "running")
    log_event(run_id, "🚀", f"Onboarding started for {employee.full_name}")
    log_event(run_id, "🧠", f"Provisioning: {', '.join(tools)}")
    broadcast_sync(run_id, "run_started")

    results: list[dict] = []

    with ThreadPoolExecutor(max_workers=len(tools)) as pool:
        futures = {
            pool.submit(AGENT_MAP[tool], run_id, employee): tool
            for tool in tools
        }
        for future in as_completed(futures):
            tool = futures[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as exc:
                log_event(run_id, "❌", f"{tool} raised unhandled exception: {exc}", "error", tool)
                results.append({"success": False, "tool": tool, "error": str(exc)})

    success_count = sum(1 for r in results if r.get("success"))
    total         = len(tools)
    elapsed       = round(time.time() - t_start)

    if success_count == total:
        run_store.set_status(run_id, "complete")
        log_event(run_id, "✅", f"All {total} tools provisioned in {elapsed}s", "success")
        broadcast_sync(run_id, "run_complete", {"duration": elapsed})
        send_welcome_voice_handoff(employee)  # Best-effort — does not affect run status

    elif success_count > 0:
        run_store.set_status(run_id, "complete_with_errors")
        log_event(run_id, "⚠", f"{success_count}/{total} tools provisioned", "warn")
        broadcast_sync(run_id, "run_complete_partial")

    else:
        run_store.set_status(run_id, "failed")
        log_event(run_id, "❌", "All agents failed", "error")
        broadcast_sync(run_id, "run_failed")
```

> **`as_completed`** returns futures as they finish — not in submission order. This means a fast GSuite agent doesn't wait for a slow GitHub agent. Results are collected as they arrive.

---

## 13. Agent — GSuite

### `app/agents/gsuite_agent.py`

```python
import os
import time
from nova_act import NovaAct, GuardrailDecision, GuardrailInputState
from app.models.employee import EmployeeCreate
from app.core.state import run_store
from app.core.config import settings
from app.services.audit import log_event
from app.agents.hitl_callbacks import OnboardOSCallbacks


def _guardrail(state: GuardrailInputState) -> GuardrailDecision:
    allowed = ["admin.google.com", "accounts.google.com"]
    return (GuardrailDecision.PASS
            if any(d in state.browser_url for d in allowed)
            else GuardrailDecision.BLOCK)


def run_gsuite_agent(run_id: str, employee: EmployeeCreate) -> dict:
    t    = time.time()
    tool = "gsuite"

    run_store.update_agent(run_id, tool, status="running", current_step="Starting session")
    log_event(run_id, "🔵", "Agent 1 (GSuite) session started", agent=tool)

    try:
        session_dir = os.path.join(settings.SESSIONS_DIR, tool)
        hitl        = OnboardOSCallbacks(run_id, "Google Workspace", tool)

        with NovaAct(
            starting_page="https://admin.google.com/ac/users",
            user_data_dir=session_dir,
            clone_user_data_dir=True,    # Required for parallel sessions
            human_input_callbacks=hitl,
            state_guardrail=_guardrail,
            headless=True,
        ) as nova:
            run_store.update_agent(run_id, tool, current_step="Clicking Add New User")
            nova.act("Click on the 'Add new user' button")

            run_store.update_agent(run_id, tool, current_step="Entering name")
            parts = employee.full_name.strip().split()
            nova.act(f"Enter first name '{parts[0]}' and last name '{' '.join(parts[1:]) or parts[0]}'")

            # Use Playwright keyboard for email — never put email in act() to avoid PII in logs
            run_store.update_agent(run_id, tool, current_step="Entering email")
            nova.act("Click on the username or email field")
            nova.page.keyboard.type(employee.email.split("@")[0])

            run_store.update_agent(run_id, tool, current_step="Setting org unit")
            nova.act(f"Set the organizational unit to '{employee.department}'")

            run_store.update_agent(run_id, tool, current_step="Confirming")
            nova.act("Click the Add New User or Confirm button to create the account")

            ok = nova.act_get(
                "Was the user account created successfully? Return true if a success "
                "confirmation is visible, false if there is an error.",
                schema={"type": "boolean"},
            )

            if not ok.parsed_response:
                raise RuntimeError("Account creation not confirmed on page")

        run_store.complete_step(run_id, tool, f"Account created: {employee.email}")
        run_store.update_agent(run_id, tool, status="complete", progress=100,
                               duration_seconds=round(time.time() - t, 1))
        log_event(run_id, "✅", f"Agent 1 (GSuite) complete", "success", tool)
        return {"success": True, "tool": tool}

    except Exception as exc:
        run_store.update_agent(run_id, tool, status="failed", error=str(exc),
                               duration_seconds=round(time.time() - t, 1))
        log_event(run_id, "❌", f"Agent 1 (GSuite) failed: {exc}", "error", tool)
        return {"success": False, "tool": tool, "error": str(exc)}
```

> **Why enter email via `nova.page.keyboard.type()`?** Anything passed inside an `act()` prompt string is logged by the SDK and may appear in traces. Email addresses are PII. Using Playwright's keyboard API keeps PII out of Nova Act logs entirely.

---

## 14. Agent — Slack

### `app/agents/slack_agent.py`

```python
import os
import time
from nova_act import NovaAct, GuardrailDecision, GuardrailInputState
from app.models.employee import EmployeeCreate
from app.core.state import run_store
from app.core.config import settings
from app.services.audit import log_event
from app.agents.hitl_callbacks import OnboardOSCallbacks

DEPT_CHANNELS: dict[str, list[str]] = {
    "engineering": ["#general", "#engineering", "#dev-alerts"],
    "design":      ["#general", "#design"],
    "sales":       ["#general", "#sales"],
}

DEFAULT_CHANNELS = ["#general"]


def _guardrail(state: GuardrailInputState) -> GuardrailDecision:
    return (GuardrailDecision.PASS
            if "slack.com" in state.browser_url
            else GuardrailDecision.BLOCK)


def run_slack_agent(run_id: str, employee: EmployeeCreate) -> dict:
    t        = time.time()
    tool     = "slack"
    dept     = employee.department.lower()
    channels = DEPT_CHANNELS.get(dept, DEFAULT_CHANNELS)

    run_store.update_agent(run_id, tool, status="running", current_step="Starting session")
    log_event(run_id, "💜", "Agent 2 (Slack) session started", agent=tool)

    try:
        session_dir = os.path.join(settings.SESSIONS_DIR, tool)
        hitl        = OnboardOSCallbacks(run_id, "Slack", tool)

        with NovaAct(
            starting_page="https://slack.com/admin",
            user_data_dir=session_dir,
            clone_user_data_dir=True,
            human_input_callbacks=hitl,
            state_guardrail=_guardrail,
            headless=True,
        ) as nova:
            run_store.update_agent(run_id, tool, current_step="Opening invite dialog")
            nova.act("Click on 'Invite People' or 'Invite Members' button")

            run_store.update_agent(run_id, tool, current_step="Entering email")
            nova.act("Click the email input field")
            nova.page.keyboard.type(employee.email)

            nova.act("Set the member role to 'Member' (not Admin)")

            run_store.update_agent(run_id, tool, current_step=f"Assigning {len(channels)} channels")
            for ch in channels:
                nova.act(f"Search for and select the channel {ch}")

            run_store.update_agent(run_id, tool, current_step="Sending invitation")
            nova.act("Click Send Invitation to confirm")

            ok = nova.act_get(
                "Was the invitation sent successfully? Return true if a confirmation message "
                "is visible, false if there is an error.",
                schema={"type": "boolean"},
            )

            if not ok.parsed_response:
                raise RuntimeError("Invitation not confirmed by Slack UI")

        channels_str = ", ".join(channels)
        run_store.complete_step(run_id, tool, f"Invited {employee.email} · channels: {channels_str}")
        run_store.update_agent(run_id, tool, status="complete", progress=100,
                               duration_seconds=round(time.time() - t, 1))
        log_event(run_id, "✅", f"Agent 2 (Slack) complete · {len(channels)} channels", "success", tool)
        return {"success": True, "tool": tool}

    except Exception as exc:
        run_store.update_agent(run_id, tool, status="failed", error=str(exc),
                               duration_seconds=round(time.time() - t, 1))
        log_event(run_id, "❌", f"Agent 2 (Slack) failed: {exc}", "error", tool)
        return {"success": False, "tool": tool, "error": str(exc)}
```

---

## 15. Agent — GitHub

### `app/agents/github_agent.py`

```python
import os
import time
from nova_act import NovaAct, GuardrailDecision, GuardrailInputState
from app.models.employee import EmployeeCreate
from app.core.state import run_store
from app.core.config import settings
from app.services.audit import log_event
from app.agents.hitl_callbacks import OnboardOSCallbacks

ROLE_TEAMS: dict[str, str] = {
    "software_engineer": "engineering",
    "designer":          "design",
    "manager":           "leads",
}

DEFAULT_TEAM = "general"


def _guardrail(state: GuardrailInputState) -> GuardrailDecision:
    return (GuardrailDecision.PASS
            if "github.com" in state.browser_url
            else GuardrailDecision.BLOCK)


def run_github_agent(run_id: str, employee: EmployeeCreate) -> dict:
    t    = time.time()
    tool = "github"
    team = ROLE_TEAMS.get(employee.role, DEFAULT_TEAM)

    run_store.update_agent(run_id, tool, status="running", current_step="Starting session")
    log_event(run_id, "⚫", "Agent 3 (GitHub) session started", agent=tool)

    try:
        session_dir = os.path.join(settings.SESSIONS_DIR, tool)
        hitl        = OnboardOSCallbacks(run_id, "GitHub", tool)

        with NovaAct(
            starting_page="https://github.com/orgs/YOUR_ORG/people",
            user_data_dir=session_dir,
            clone_user_data_dir=True,
            human_input_callbacks=hitl,
            state_guardrail=_guardrail,
            headless=True,
        ) as nova:
            run_store.update_agent(run_id, tool, current_step="Clicking Invite member")
            nova.act("Click the 'Invite member' button")

            run_store.update_agent(run_id, tool, current_step="Entering email")
            nova.act("Click the search or email input field")
            nova.page.keyboard.type(employee.email)
            nova.act("Select the user from the dropdown or proceed with email")

            run_store.update_agent(run_id, tool, current_step=f"Assigning team: {team}")
            nova.act(f"Set role to Member and assign to the {team} team if available")

            nova.act("Click Send Invitation or Invite to confirm")

            ok = nova.act_get(
                "Was the invitation sent? Return true if a success message is visible.",
                schema={"type": "boolean"},
            )

            if not ok.parsed_response:
                raise RuntimeError("GitHub invitation not confirmed")

        run_store.complete_step(run_id, tool, f"Org invite sent · team: {team}")
        run_store.update_agent(run_id, tool, status="complete", progress=100,
                               duration_seconds=round(time.time() - t, 1))
        log_event(run_id, "✅", f"Agent 3 (GitHub) complete · team: {team}", "success", tool)
        return {"success": True, "tool": tool}

    except Exception as exc:
        run_store.update_agent(run_id, tool, status="failed", error=str(exc),
                               duration_seconds=round(time.time() - t, 1))
        log_event(run_id, "❌", f"Agent 3 (GitHub) failed: {exc}", "error", tool)
        return {"success": False, "tool": tool, "error": str(exc)}
```

---

## 16. Service — Secrets Manager

### `app/services/secrets.py`

```python
import json
from functools import lru_cache
import boto3
from app.core.config import settings

# Dev mock — add new tools here for local testing without AWS
_MOCK: dict[str, dict] = {
    "onboardos/gsuite": {"note": "mock — sessions handled by SESSIONS_DIR"},
    "onboardos/slack":  {"note": "mock"},
    "onboardos/github": {"note": "mock"},
}


@lru_cache(maxsize=20)
def get_secret(secret_name: str) -> dict:
    """
    Fetch a secret from AWS Secrets Manager.
    Cached for the process lifetime — secrets don't change during a run.
    """
    if settings.USE_MOCK_SECRETS:
        return _MOCK.get(secret_name, {})

    client   = boto3.client("secretsmanager", region_name=settings.AWS_REGION)
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response["SecretString"])
```

---

## 17. Service — Audit Logging

### `app/services/audit.py`

```python
import time
from app.core.state import run_store
from app.core.config import settings

# Lazy import — avoid boto3 overhead in dev
_cw = None


def _cloudwatch():
    global _cw
    if _cw is None:
        import boto3
        _cw = boto3.client("logs", region_name=settings.AWS_REGION)
    return _cw


def log_event(
    run_id: str,
    icon: str,
    message: str,
    level: str = "info",
    agent: str | None = None,
) -> None:
    """
    Write an audit event.
    Always writes to the in-memory store (fast, powers the dashboard).
    In production, also writes to CloudWatch (durable, exportable).
    """
    # Fast path — always
    run_store.add_log(run_id, icon, message, level, agent)

    # Durable path — production only, best-effort
    if not settings.is_production:
        return

    try:
        _cloudwatch().put_log_events(
            logGroupName=settings.CLOUDWATCH_LOG_GROUP,
            logStreamName=run_id,
            logEvents=[{
                "timestamp": int(time.time() * 1000),
                "message": (
                    f"[{level.upper()}] {icon} {message}"
                    + (f" | agent={agent}" if agent else "")
                ),
            }],
        )
    except Exception:
        pass  # Audit log failure must never interrupt agent execution
```

---

## 18. Service — WebSocket Broadcast

Agents run in threads. FastAPI's WebSocket `send_json` is a coroutine. This service bridges the two.

### `app/services/broadcast.py`

```python
import asyncio
from app.api.websocket import broadcast


def broadcast_sync(run_id: str, event_type: str, payload: dict | None = None) -> None:
    """
    Thread-safe wrapper for the async broadcast() coroutine.
    Called from agent threads — schedules the coroutine on the running event loop.
    """
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Schedule from a thread — this is the correct cross-thread pattern
            asyncio.run_coroutine_threadsafe(
                broadcast(run_id, event_type, payload),
                loop,
            )
        else:
            loop.run_until_complete(broadcast(run_id, event_type, payload))
    except Exception:
        pass  # Broadcast failure must never interrupt agent execution
```

---

## 19. Service — Nova 2 Sonic

### `app/services/sonic.py`

```python
from app.models.employee import EmployeeCreate
from app.core.config import settings


def send_welcome_voice_handoff(employee: EmployeeCreate) -> None:
    """
    Build a personalized welcome script and hand it off to the
    voice-delivery layer.

    Important: Nova 2 Sonic is the speech model, not the phone dialer.
    If you need an actual outbound call, hand this script to Amazon Connect
    (or another telephony provider) rather than calling Bedrock directly.

    Called after successful onboarding — non-blocking, best-effort.
    A failure here does NOT affect the run status.
    """
    first = employee.full_name.split()[0]
    script = (
        f"Hi {first}, welcome to the team! "
        f"Your accounts across Google Workspace, Slack, and GitHub are all ready. "
        f"Your manager {employee.manager_name} will reach out shortly. "
        f"We're excited to have you start on {employee.start_date}. See you soon!"
    )

    if not settings.is_production:
        print(f"\n[VOICE MOCK] Would deliver a welcome voice message:")
        print(f"  to: {employee.email}")
        print(f"  script: \"{script}\"\n")
        return

    try:
        # Production handoff belongs in Amazon Connect (or another telephony layer).
        # This project does not yet model phone numbers or contact-flow config,
        # so keep the voice hook non-blocking until that integration exists.
        print(f"[VOICE] TODO: hand off welcome script for {employee.email} to Amazon Connect")
    except Exception as exc:
        print(f"[VOICE] Failed to enqueue welcome voice handoff: {exc}")
```

> **Scope correction:** Bedrock/Nova Sonic can power the speech experience, but outbound phone delivery is a separate integration. Keep this hook mocked or feature-flagged until Amazon Connect configuration and a phone-number field are added to the product spec.

---

## 20. Error Handling

### Nova Act error taxonomy

```python
from nova_act import (
    ActAgentError,     # Agent couldn't complete the task — retry with a rephrased prompt
    ActExecutionError, # Browser-level failure — capture and report
    ActClientError,    # Bad request — fix the prompt or params, don't retry
    ActServerError,    # Nova Act service error — exponential backoff then give up
)
```

### Retry wrapper for transient failures

```python
import time
from nova_act import NovaAct, ActAgentError, ActServerError, ActClientError


def act_with_retry(nova: NovaAct, prompt: str, max_retries: int = 2) -> None:
    for attempt in range(max_retries + 1):
        try:
            nova.act(prompt)
            return
        except ActClientError:
            raise   # Never retry — the prompt is wrong
        except ActAgentError:
            if attempt == max_retries:
                raise
            # Slightly rephrase on retry to avoid the same failure path
            prompt = f"Try again from a clean state: {prompt}"
        except ActServerError:
            if attempt == max_retries:
                raise
            time.sleep(2 ** attempt)   # 1s, 2s, 4s…
```

### FastAPI error shape

All HTTP errors return a consistent JSON body thanks to Pydantic's built-in validation:

```json
{ "detail": "Run not found" }
```

For validation errors (422), FastAPI returns the full Pydantic error list automatically.

---

## 21. Environment Variables

### `.env.example`

```bash
# App
APP_ENV=development
FRONTEND_URL=http://localhost:5173
SECRET_KEY=change-me-in-production

# AWS
AWS_REGION=us-east-1
AWS_S3_BUCKET=onboardos-agent-artifacts
CLOUDWATCH_LOG_GROUP=/onboardos/agents

# Nova Act (API key for dev; use IAM role in production)
NOVA_ACT_API_KEY=your_key_here

# Sessions
SESSIONS_DIR=./sessions

# Dev flags
USE_MOCK_SECRETS=true
```

---

## 22. Running Locally

```bash
# 1. Activate environment
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env — set NOVA_ACT_API_KEY

# 4. One-time: save browser sessions (skip if sessions already saved)
python scripts/setup_sessions.py

# 5. Start server
uvicorn app.main:app --reload --port 8000

# API docs:   http://localhost:8000/docs
# Health:     http://localhost:8000/health
```

---

## 23. requirements.txt

```txt
fastapi==0.115.0
uvicorn[standard]==0.30.6
pydantic==2.9.2
pydantic-settings==2.5.2
python-dotenv==1.0.1
python-multipart==0.0.12
boto3==1.35.36
httpx==0.27.2
nova-act>=3.0.0
```
