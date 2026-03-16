# OnboardOS

> **Elevator Pitch**
>
> Every time a company hires someone, HR spends hours clicking through a dozen admin panels — creating accounts, assigning roles, inviting to workspaces, verifying access. OnboardOS eliminates that. It's an AI-powered onboarding orchestrator that lets HR plug in any web-based service, save one authenticated admin session, and then hand the repetitive browser work to Amazon Nova Act. Fill in the new hire's details, pick the services, hit launch. Nova opens each admin panel with the saved session, follows the instructions you wrote in plain English, and pauses for human review only when it needs to. One dashboard shows every step, every decision, every audit event. What used to take an afternoon now takes a few minutes — and the new hire gets a consistent, complete setup every time.

---

## System Overview

OnboardOS is a full-stack application that orchestrates employee onboarding across arbitrary web services using AI-driven browser automation.

### How it works

```
HR Admin                        OnboardOS                         Target Services
───────                         ─────────                         ───────────────
                                                                  
1. Add services            ──►  Save name, URL, prompt            Jira, Slack,
   (/connections)               for each service                  Google Workspace,
                                                                  any web app...
2. Authenticate once       ──►  Nova Act opens a browser    ──►  Admin signs in
                                HR signs in normally              Session saved
                                Click "Finish setup"              
                                                                  
3. Fill new hire details   ──►  Employee record created           
   (/onboard)                   Select ready services             
   Hit "Start onboarding"       Launch run                        
                                                                  
4. Nova Act executes       ──►  For each selected service:        
                                • Reuse saved admin session       
                                • Follow instruction prompt  ──►  Create account,
                                • Pause for human review          assign role,
                                  when needed                     invite user...
                                                                  
5. Monitor in real time    ──►  Live dashboard shows:             
   (/dashboard/:runId)          • Agent progress per service      
                                • HITL blockers to resolve        
                                • Full audit log                  
                                                                  
6. Done                    ──►  Completion summary                
                                Welcome handoff metadata          
                                Run preserved in history          
```

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Frontend (React + Vite, port 3003)                             │
│                                                                 │
│  Routes:                                                        │
│    /              Landing page                                  │
│    /connections   Add services, authenticate, manage sessions   │
│    /onboard       Employee intake form + service selection      │
│    /services      Service template management                   │
│    /dashboard/:id Live run monitoring + HITL resolution         │
│    /history       Past runs and outcomes                        │
│                                                                 │
│  Stack: TanStack Router, TanStack Query, Framer Motion          │
│  Real-time: WebSocket subscription for run state updates        │
└──────────────────────────┬──────────────────────────────────────┘
                           │ /api/* proxy + /ws/*
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  Backend (FastAPI + Uvicorn, port 7000)                         │
│                                                                 │
│  API Layer:                                                     │
│    /api/onboard              Create onboarding runs             │
│    /api/runs                 List / get / archive / restart     │
│    /api/connected-services   CRUD + auth flow for services      │
│    /api/templates            Service template management        │
│    /api/runtime/config       Runtime readiness + settings       │
│    /api/hitl/*               Human-in-the-loop callbacks        │
│    /ws/runs/:id              WebSocket live updates             │
│                                                                 │
│  Core Services:                                                 │
│    Orchestrator         Dispatches agents per run               │
│    ConnectedServiceMgr  Service CRUD, auth sessions, profiles   │
│    PersistentBrowserMgr Chrome lifecycle via CDP                │
│    NovaRuntime          Nova Act SDK wrapper + retry logic      │
│    SessionVerification  Detects stale/expired sessions          │
│    HITL Callbacks       Approval + UI takeover flow             │
│    Audit                Per-run event log + CloudWatch export   │
│    Completion           Summary + welcome handoff generation    │
│                                                                 │
│  Storage:                                                       │
│    SQLite               Services, profiles, auth sessions       │
│    In-memory store      Active runs, agents, blockers, logs     │
│    Filesystem           Saved browser profiles (sessions/)      │
│                         Nova Act trace logs (logs/nova_act/)    │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│  Amazon Nova Act (Browser Automation)                           │
│                                                                 │
│  • Purpose-built AI model for browser interaction               │
│  • Playwright-based browser control via CDP                     │
│  • Reuses saved admin sessions (user_data_dir)                  │
│  • Domain guardrails keep each agent on its target service      │
│  • Structured data extraction via Pydantic schemas              │
│  • Retry logic with exponential backoff for transient errors    │
│  • HTML trace files for debugging each act() call               │
└─────────────────────────────────────────────────────────────────┘
```

### Key design decisions


- **Service-agnostic**: HR defines their own services by URL and plain-English instructions. No code changes needed to add a new service.
- **Session reuse**: Admin authenticates once per service. The browser profile is saved and cloned for each run, so credentials never pass through the AI model.
- **Granular automation**: Each service gets its own Nova Act agent with domain guardrails. Agents can't navigate outside their target service.
- **Human-in-the-loop**: Nova pauses and surfaces blockers when it needs human judgment. The operator resolves from the dashboard without touching the browser.
- **Audit-first**: Every action, decision, and error is logged per-run. The audit trail is visible in the dashboard and preserved in history.
- **Parallel or serial execution**: Multiple services can run concurrently in separate browser sessions, or serially when live auth is needed.

### Connected service lifecycle

```
Draft  ──►  Auth Required  ──►  Ready  ──►  (used in runs)
                │                  │
                ▼                  ▼
             Failed          Reauth Required
```

1. **Draft**: Service saved with name, URL, and instruction prompt
2. **Auth Required**: Browser opened, waiting for admin sign-in
3. **Ready**: Admin session captured and verified
4. **Reauth Required**: Session expired or detected on a login page during a run

### Running locally

**Backend:**
```bash
cd backend
../.venv/bin/pip install -r requirements.txt
../.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 7000
```

**Frontend:**
```bash
cd frontend
npm install
npx vite --port 3003
```

The Vite dev server proxies `/api/*` and `/ws/*` to the backend on port 7000.

### Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `NOVA_ACT_API_KEY` | Nova Act SDK authentication | — |
| `NOVA_ACT_HEADLESS` | Run browsers without visible window | `true` |
| `NOVA_ACT_IGNORE_HTTPS_ERRORS` | Skip SSL verification in Nova Act | `true` |
| `NOVA_ACT_LOGS_DIR` | Directory for Nova Act trace files | `./logs/nova_act` |
| `SESSIONS_DIR` | Saved browser profiles | `./sessions` |
| `GITHUB_ORG` | GitHub organization for built-in agent | `YOUR_ORG` |
| `AGENT_EXECUTION_MODE` | Execution mode (`nova_act`) | `nova_act` |
| `FRONTEND_URL` | CORS origin for the frontend | `http://localhost:3003` |
| `DATABASE_PATH` | SQLite database path | `./data/onboardos.db` |

### Tests

```bash
# Backend
cd backend && ../.venv/bin/pytest -q

# Frontend
cd frontend && npm run type-check && npm run build
```
