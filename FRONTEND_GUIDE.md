# OnboardOS · Frontend Implementation Guide

> **Stack:** React 18 · TypeScript 5 · Vite 7 · TanStack Router v1 · TanStack Query v5 · shadcn/ui · Tailwind CSS v4
>
> This guide is sequential. Each step depends on the previous one. The **> Why** callouts explain decisions — read them so you understand the system, not just the commands.

---

## Contents

1. [Scaffold & Dependencies](#1-scaffold--dependencies)
2. [Vite Configuration](#2-vite-configuration)
3. [TypeScript Configuration](#3-typescript-configuration)
4. [Tailwind CSS v4](#4-tailwind-css-v4)
5. [shadcn/ui](#5-shadcnui)
6. [Folder Structure](#6-folder-structure)
7. [Shared Type Contracts](#7-shared-type-contracts)
8. [API Client](#8-api-client)
9. [TanStack Router — Bootstrapping](#9-tanstack-router--bootstrapping)
10. [TanStack Query — Bootstrapping](#10-tanstack-query--bootstrapping)
11. [Application Entry Point](#11-application-entry-point)
12. [Route — Root Layout](#12-route--root-layout)
13. [Route — Home /](#13-route--home-)
14. [Route — /onboard](#14-route--onboard)
15. [Route — /dashboard/$runId](#15-route--dashboard-runid)
16. [Route — /history](#16-route--history)
17. [Component — IntakeForm](#17-component--intakeform)
18. [Component — ToolSelector](#18-component--toolselector)
19. [Component — PlanPreview](#19-component--planpreview)
20. [Component — AgentCard](#20-component--agentcard)
21. [Component — BlockerNotification](#21-component--blockernotification)
22. [Component — AuditLog](#22-component--auditlog)
23. [Component — StatusBadge](#23-component--statusbadge)
24. [Hook — useOnboardingRun](#24-hook--useonboardingrun)
25. [Hook — useHITL](#25-hook--usehitl)
26. [Hook — useRunWebSocket](#26-hook--userunwebsocket)
27. [Environment Variables](#27-environment-variables)
28. [npm Scripts](#28-npm-scripts)

---

## 1. Scaffold & Dependencies

### Create the project

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
```

Prerequisite: use Node.js `20.19+` or `22.12+` so the current Vite toolchain runs without version errors.

### Install runtime dependencies

```bash
# Routing
npm install @tanstack/react-router

# Server state
npm install @tanstack/react-query

# Devtools (tree-shaken from prod)
npm install @tanstack/router-devtools @tanstack/react-query-devtools

# Forms + validation
npm install react-hook-form @hookform/resolvers zod

# HTTP
npm install axios

# UI primitives (shadcn/ui peer deps)
npm install class-variance-authority clsx tailwind-merge lucide-react

# Date utilities
npm install date-fns
```

### Install dev dependencies

```bash
# TanStack Router file-based routing code-gen plugin
npm install -D @tanstack/router-plugin

# Tailwind CSS v4 — Vite-native, no PostCSS config needed
npm install -D tailwindcss @tailwindcss/vite

# Node types for vite.config.ts
npm install -D @types/node
```

### Init shadcn/ui

```bash
npx shadcn@latest init -t vite
```

Prompts:
- Style → **New York**
- Base color → **Neutral**
- CSS variables → **Yes**

Add every component used in this app:

```bash
npx shadcn@latest add button card badge dialog form input label \
  progress select separator skeleton sonner tooltip
```

Use `sonner` for notifications. The older shadcn `toast` component is deprecated.

> **Why shadcn/ui over a component library npm package?** The `add` command copies component source into `src/components/ui/`. You own every line. No version conflicts, no override gymnastics, no bundle size for components you don't use. Each component is a Radix UI primitive + Tailwind classes — fully modifiable.

---

## 2. Vite Configuration

### `vite.config.ts`

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { tanstackRouter } from '@tanstack/router-plugin/vite'
import tailwindcss from '@tailwindcss/vite'
import path from 'path'

export default defineConfig({
  plugins: [
    // ORDER IS CRITICAL — router plugin must precede react()
    // It generates routeTree.gen.ts BEFORE React's JSX transform runs
    tanstackRouter({
      target: 'react',
      autoCodeSplitting: true,   // Each route becomes its own JS chunk
    }),
    react(),
    tailwindcss(),
  ],

  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },

  server: {
    port: 5173,
    proxy: {
      // Routes /api/* to FastAPI — avoids CORS in development
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      // Routes WebSocket /ws/* to FastAPI
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true,
        changeOrigin: true,
      },
    },
  },
})
```

> **Why proxy instead of direct API calls?** The Vite dev server and FastAPI run on different ports. Proxying makes all requests appear same-origin — no CORS header required. In production, a reverse proxy (nginx, CloudFront) does the same.

> **Why `autoCodeSplitting: true`?** The dashboard route is the heaviest. With code splitting it only loads when the user navigates there — not on the initial page paint.

---

## 3. TypeScript Configuration

### `tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "exactOptionalPropertyTypes": true,
    "baseUrl": ".",
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

### `tsconfig.node.json`

```json
{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true
  },
  "include": ["vite.config.ts"]
}
```

> **`exactOptionalPropertyTypes`** catches `prop={undefined}` being passed where a prop should simply be absent — a common source of subtle bugs at API boundaries.

---

## 4. Tailwind CSS v4

v4 eliminates `tailwind.config.ts`. All configuration lives in CSS using `@theme` and `@layer`.

### `src/index.css`

```css
@import "tailwindcss";

@layer base {
  :root {
    /* Core shadcn/ui design tokens */
    --background:             0 0% 100%;
    --foreground:             222.2 84% 4.9%;
    --card:                   0 0% 100%;
    --card-foreground:        222.2 84% 4.9%;
    --popover:                0 0% 100%;
    --popover-foreground:     222.2 84% 4.9%;
    --primary:                222.2 47.4% 11.2%;
    --primary-foreground:     210 40% 98%;
    --secondary:              210 40% 96%;
    --secondary-foreground:   222.2 47.4% 11.2%;
    --muted:                  210 40% 96%;
    --muted-foreground:       215.4 16.3% 46.9%;
    --accent:                 210 40% 96%;
    --accent-foreground:      222.2 47.4% 11.2%;
    --destructive:            0 84.2% 60.2%;
    --destructive-foreground: 210 40% 98%;
    --border:                 214.3 31.8% 91.4%;
    --input:                  214.3 31.8% 91.4%;
    --ring:                   222.2 84% 4.9%;
    --radius:                 0.5rem;

    /* OnboardOS semantic agent-status tokens */
    --agent-complete:         142 71% 45%;
    --agent-running:          38 92% 50%;
    --agent-blocked:          0 84.2% 60.2%;
    --agent-queued:           215.4 16.3% 46.9%;
  }

  .dark {
    --background:             222.2 84% 4.9%;
    --foreground:             210 40% 98%;
    --card:                   222.2 84% 4.9%;
    --card-foreground:        210 40% 98%;
    --primary:                210 40% 98%;
    --primary-foreground:     222.2 47.4% 11.2%;
    --secondary:              217.2 32.6% 17.5%;
    --secondary-foreground:   210 40% 98%;
    --muted:                  217.2 32.6% 17.5%;
    --muted-foreground:       215 20.2% 65.1%;
    --border:                 217.2 32.6% 17.5%;
    --input:                  217.2 32.6% 17.5%;
    --ring:                   212.7 26.8% 83.9%;
  }

  * { border-color: hsl(var(--border)); }

  body {
    background-color: hsl(var(--background));
    color: hsl(var(--foreground));
    font-feature-settings: "rlig" 1, "calt" 1;
  }
}
```

> **Why CSS variables for colors?** They flip at runtime (dark mode, theming) without re-running JavaScript. Compile-time Tailwind values like `bg-blue-500` cannot do this. All shadcn/ui components are built on this variable pattern — it is not optional.

---

## 5. shadcn/ui

After `npx shadcn@latest init -t vite`, confirm `src/lib/utils.ts` exists with this content:

### `src/lib/utils.ts`

```typescript
import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

/**
 * Merges Tailwind classes, resolving conflicts correctly.
 *
 * Without tailwind-merge:
 *   clsx('px-2', 'px-4') → 'px-2 px-4'   (both apply, last wins unpredictably)
 *
 * With tailwind-merge:
 *   cn('px-2', 'px-4')   → 'px-4'         (conflict resolved cleanly)
 */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

/** ISO datetime → readable local string */
export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString()
}

/** Seconds → "2m 34s" */
export function formatDuration(s: number): string {
  const m = Math.floor(s / 60)
  const sec = Math.round(s % 60)
  return m > 0 ? `${m}m ${sec}s` : `${sec}s`
}
```

---

## 6. Folder Structure

```
frontend/src/
├── api/
│   ├── client.ts              # Axios instance + error normalization
│   ├── onboarding.ts          # All API call functions
│   └── types.ts               # TypeScript types mirroring backend Pydantic models
├── components/
│   ├── ui/                    # shadcn/ui owned files — never edit manually
│   ├── dashboard/
│   │   ├── AgentCard.tsx
│   │   ├── AuditLog.tsx
│   │   ├── BlockerNotification.tsx
│   │   └── StatusBadge.tsx
│   ├── layout/
│   │   └── Navbar.tsx
│   └── onboarding/
│       ├── IntakeForm.tsx
│       ├── PlanPreview.tsx
│       └── ToolSelector.tsx
├── hooks/
│   ├── useHITL.ts
│   ├── useOnboardingRun.ts
│   └── useRunWebSocket.ts
├── lib/
│   └── utils.ts
├── routes/
│   ├── __root.tsx             # Root layout wrapper
│   ├── index.tsx              # /
│   ├── onboard.tsx            # /onboard
│   ├── history.tsx            # /history
│   └── dashboard/
│       ├── index.tsx          # /dashboard
│       └── $runId.tsx         # /dashboard/:runId
├── index.css
├── main.tsx
└── routeTree.gen.ts           # Auto-generated — never edit
```

---

## 7. Shared Type Contracts

These are the single source of truth for all data shapes exchanged with the backend. If a backend Pydantic model changes, update here immediately.

### `src/api/types.ts`

```typescript
// ─── Primitive unions ────────────────────────────────────────────────────────

export type RunStatus =
  | 'pending' | 'running' | 'blocked'
  | 'complete' | 'failed' | 'complete_with_errors'

export type AgentStatusValue =
  | 'queued' | 'running' | 'blocked' | 'complete' | 'failed'

export type BlockerType = 'approval' | 'ui_takeover'
export type LogLevel    = 'info' | 'warn' | 'error' | 'success'
export type Role        = 'software_engineer' | 'designer' | 'sales' | 'manager'

// ─── Request body ─────────────────────────────────────────────────────────────

export interface EmployeeCreate {
  full_name:       string
  email:           string
  role:            Role
  department:      string
  start_date:      string         // ISO date: "2026-03-17"
  manager_name:    string
  tools_requested: string[]       // ['gsuite', 'slack', 'github']
}

// ─── Response shapes ──────────────────────────────────────────────────────────

export interface AgentStatus {
  id:               string
  tool:             string               // 'gsuite' | 'slack' | 'github'
  name:             string               // 'Google Workspace'
  icon:             string               // emoji
  status:           AgentStatusValue
  progress:         number               // 0–100
  current_step:     string | null
  completed_steps:  string[]
  error:            string | null
  duration_seconds: number | null
}

export interface Blocker {
  id:             string
  agent_name:     string
  blocker_type:   BlockerType
  description:    string
  screenshot_url: string | null
  step:           number
  step_label:     string
  resolved:       boolean
  created_at:     string               // ISO datetime
}

export interface AuditEntry {
  id:        string
  timestamp: string                    // ISO datetime
  icon:      string
  message:   string
  level:     LogLevel
  agent:     string | null             // tool name or null for orchestrator events
}

export interface OnboardingRun {
  id:               string
  employee:         EmployeeCreate
  status:           RunStatus
  agents:           AgentStatus[]
  blockers:         Blocker[]
  audit_log:        AuditEntry[]
  created_at:       string
  completed_at:     string | null
  duration_seconds: number | null
}
```

> **Why keep `snake_case` instead of converting to `camelCase`?** Eliminating the transform eliminates an entire class of silent bugs. A field named `tools_requested` in Python stays `tools_requested` in TypeScript. One convention, zero mapping code.

---

## 8. API Client

### `src/api/client.ts`

```typescript
import axios, { type AxiosError } from 'axios'

export const api = axios.create({
  // Empty string in dev — Vite proxy routes /api/* to localhost:8000
  baseURL: import.meta.env.VITE_API_URL ?? '',
  headers: { 'Content-Type': 'application/json' },
  timeout: 30_000,
})

// Normalize all error shapes into a single Error with a .message string.
// Components only need to handle error.message — not error.response?.data?.detail
api.interceptors.response.use(
  (res) => res,
  (err: AxiosError<{ detail?: string }>) => {
    const message =
      err.response?.data?.detail ??
      err.message ??
      'An unexpected error occurred'
    return Promise.reject(new Error(message))
  }
)
```

### `src/api/onboarding.ts`

```typescript
import { api } from './client'
import type { EmployeeCreate, OnboardingRun, AuditEntry } from './types'

export const onboardingApi = {

  startRun: (employee: EmployeeCreate): Promise<OnboardingRun> =>
    api.post<OnboardingRun>('/api/onboard', employee).then((r) => r.data),

  getRun: (runId: string): Promise<OnboardingRun> =>
    api.get<OnboardingRun>(`/api/runs/${runId}`).then((r) => r.data),

  listRuns: (): Promise<OnboardingRun[]> =>
    api.get<OnboardingRun[]>('/api/runs').then((r) => r.data),

  getAuditLog: (runId: string): Promise<AuditEntry[]> =>
    api.get<{ entries: AuditEntry[] }>(`/api/runs/${runId}/log`)
       .then((r) => r.data.entries),

  proceedHITL: (runId: string, blockerId: string): Promise<void> =>
    api.post(`/api/runs/${runId}/proceed`, null, {
      params: { blocker_id: blockerId },
    }).then(() => undefined),

  skipHITL: (runId: string, blockerId: string): Promise<void> =>
    api.post(`/api/runs/${runId}/skip`, null, {
      params: { blocker_id: blockerId },
    }).then(() => undefined),
}
```

> **Why namespace in an object?** `vi.mock('@/api/onboarding', () => ({ onboardingApi: { startRun: vi.fn() } }))` — one mock call replaces everything. Named exports require mocking each function individually.

---

## 9. TanStack Router — Bootstrapping

The Vite plugin watches `src/routes/` and writes `routeTree.gen.ts` on every save. You never register routes manually.

### File-to-route mapping

| File | Route |
|---|---|
| `routes/__root.tsx` | Root layout — wraps every route |
| `routes/index.tsx` | `/` |
| `routes/onboard.tsx` | `/onboard` |
| `routes/history.tsx` | `/history` |
| `routes/dashboard/index.tsx` | `/dashboard` |
| `routes/dashboard/$runId.tsx` | `/dashboard/:runId` |

The `$` prefix marks a dynamic segment. `$runId` → accessed via `Route.useParams().runId`.

### Key concepts before you write any route

**`createRootRouteWithContext`** injects shared dependencies (like `queryClient`) into every route's `loader` without prop drilling.

**`loader`** runs before the component renders. Use `queryClient.ensureQueryData` — it returns cached data immediately if fresh, or awaits a fetch if stale. Result: zero loading flash on navigation.

**`Route.useParams()`** is fully typed. On `/dashboard/$runId` it returns `{ runId: string }`. Accessing a nonexistent key is a TypeScript error.

**`Route.useSearch()`** is also typed — validated against a Zod schema you provide in `validateSearch`.

**Query options factory pattern** — always define query options outside hooks so route loaders and components share the same object:

```typescript
// ✅ Correct — usable by BOTH loader AND component
export const runQueryOptions = (runId: string) =>
  queryOptions({ queryKey: ['runs', runId], queryFn: () => onboardingApi.getRun(runId) })

// In loader:
loader: ({ context: { queryClient }, params: { runId } }) =>
  queryClient.ensureQueryData(runQueryOptions(runId))

// In component:
const { data } = useQuery(runQueryOptions(runId))
```

If defined inline inside a hook, the loader cannot reuse them and cache keys drift.

---

## 10. TanStack Query — Bootstrapping

### Query key hierarchy

```typescript
['runs']              // invalidates ALL run queries
['runs', 'list']      // invalidates history list only
['runs', runId]       // invalidates one run + all sub-keys
['runs', runId, 'log']// invalidates only the audit log
```

### Polling — stop on terminal status

```typescript
export const runQueryOptions = (runId: string) =>
  queryOptions({
    queryKey: ['runs', runId],
    queryFn:  () => onboardingApi.getRun(runId),
    refetchInterval: (query) => {
      const s = query.state.data?.status
      if (!s || s === 'complete' || s === 'failed' || s === 'complete_with_errors') return false
      return 2000  // 2s poll while active
    },
  })
```

---

## 11. Application Entry Point

### `src/main.tsx`

```typescript
import React from 'react'
import ReactDOM from 'react-dom/client'
import { RouterProvider, createRouter } from '@tanstack/react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { TanStackRouterDevtools } from '@tanstack/router-devtools'
import { routeTree } from './routeTree.gen'
import './index.css'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime:            1000 * 10,   // Data stays fresh for 10s
      gcTime:               1000 * 60 * 5,
      refetchOnWindowFocus: false,       // Agents use polling — no tab-switch refetch
      retry: (count, err: any) => {
        if (err?.response?.status === 404) return false
        return count < 2
      },
    },
  },
})

const router = createRouter({
  routeTree,
  context: { queryClient },
  defaultPreload: 'intent',
  defaultPreloadStaleTime: 0,
})

declare module '@tanstack/react-router' {
  interface Register { router: typeof router }
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
      {import.meta.env.DEV && (
        <>
          <ReactQueryDevtools initialIsOpen={false} buttonPosition="bottom-right" />
          <TanStackRouterDevtools router={router} initialIsOpen={false} position="bottom-left" />
        </>
      )}
    </QueryClientProvider>
  </React.StrictMode>
)
```

> **`import.meta.env.DEV`** — Vite replaces this with `false` at build time and tree-shakes the entire devtools block. They add zero bytes to the production bundle.

---

## 12. Route — Root Layout

### `src/routes/__root.tsx`

```typescript
import { createRootRouteWithContext, Link, Outlet } from '@tanstack/react-router'
import type { QueryClient } from '@tanstack/react-query'
import { Toaster } from '@/components/ui/sonner'

interface RouterContext { queryClient: QueryClient }

export const Route = createRootRouteWithContext<RouterContext>()({
  component: RootLayout,
})

function RootLayout() {
  return (
    <div className="min-h-screen bg-background text-foreground antialiased">
      <header className="sticky top-0 z-40 w-full border-b bg-background/95 backdrop-blur">
        <div className="container flex h-14 max-w-screen-xl items-center gap-6 px-4">
          <Link to="/" className="flex items-center gap-2 font-bold text-sm">
            <span aria-hidden>🤖</span> OnboardOS
          </Link>
          <nav className="flex items-center gap-5 text-sm text-muted-foreground">
            <Link to="/onboard"
              activeProps={{ className: 'text-foreground font-medium' }}
              className="transition-colors hover:text-foreground">
              New Hire
            </Link>
            <Link to="/history"
              activeProps={{ className: 'text-foreground font-medium' }}
              className="transition-colors hover:text-foreground">
              History
            </Link>
          </nav>
          <span className="ml-auto text-xs text-muted-foreground">
            Powered by Amazon Nova
          </span>
        </div>
      </header>

      <main className="container max-w-screen-xl px-4 py-8">
        <Outlet />
      </main>
      <Toaster />
    </div>
  )
}
```

> **`<Outlet />`** is where child routes render. Without it, navigating to `/onboard` shows a blank page. **`<Toaster />`** must be outside `<Outlet />` so the Sonner host persists across route changes without re-mounting.

---

## 13. Route — Home /

### `src/routes/index.tsx`

```typescript
import { createFileRoute, Link } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'

export const Route = createFileRoute('/')({ component: HomePage })

function HomePage() {
  return (
    <div className="mx-auto max-w-2xl py-16 text-center space-y-8">
      <div className="space-y-3">
        <div className="text-5xl" aria-hidden>🤖</div>
        <h1 className="text-4xl font-bold tracking-tight">OnboardOS</h1>
        <p className="text-lg text-muted-foreground">One form. Every tool. Automated by AI.</p>
      </div>
      <div className="flex justify-center gap-3">
        <Button asChild size="lg">
          <Link to="/onboard">Start Onboarding →</Link>
        </Button>
        <Button asChild size="lg" variant="outline">
          <Link to="/history">View History</Link>
        </Button>
      </div>
      <div className="grid grid-cols-3 gap-4 text-left pt-8">
        {[
          { icon: '⚡', value: '11 minutes',  label: 'vs 6 hours manually'       },
          { icon: '🔒', value: 'HITL gates',  label: 'Human approves every run'  },
          { icon: '📋', value: 'Full audit',  label: 'Timestamped + screenshots' },
        ].map((s) => (
          <Card key={s.value}>
            <CardContent className="pt-5 pb-4">
              <div className="text-xl mb-1" aria-hidden>{s.icon}</div>
              <div className="font-semibold text-sm">{s.value}</div>
              <div className="text-xs text-muted-foreground mt-0.5">{s.label}</div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
```

---

## 14. Route — /onboard

### `src/routes/onboard.tsx`

```typescript
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { IntakeForm } from '@/components/onboarding/IntakeForm'

export const Route = createFileRoute('/onboard')({ component: OnboardPage })

function OnboardPage() {
  const navigate = useNavigate()
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">New Employee Onboarding</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Fill in the employee details. Agents will provision every selected tool automatically.
        </p>
      </div>
      <IntakeForm
        onSuccess={(runId) =>
          navigate({ to: '/dashboard/$runId', params: { runId } })
        }
      />
    </div>
  )
}
```

---

## 15. Route — /dashboard/$runId

### `src/routes/dashboard/$runId.tsx`

```typescript
import { createFileRoute } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { runQueryOptions } from '@/hooks/useOnboardingRun'
import { useRunWebSocket } from '@/hooks/useRunWebSocket'
import { AgentCard } from '@/components/dashboard/AgentCard'
import { BlockerNotification } from '@/components/dashboard/BlockerNotification'
import { AuditLog } from '@/components/dashboard/AuditLog'
import { StatusBadge } from '@/components/dashboard/StatusBadge'
import { Skeleton } from '@/components/ui/skeleton'
import { formatDuration } from '@/lib/utils'

export const Route = createFileRoute('/dashboard/$runId')({
  // Data is fetched here before the component mounts — no loading spinner on first paint
  loader: ({ context: { queryClient }, params: { runId } }) =>
    queryClient.ensureQueryData(runQueryOptions(runId)),
  component: RunDashboardPage,
})

function RunDashboardPage() {
  const { runId } = Route.useParams()
  const { data: run } = useQuery(runQueryOptions(runId))  // cache is warm from loader

  useRunWebSocket(runId)  // invalidates cache on each agent state change

  if (!run) return <DashboardSkeleton />

  const activeBlockers = run.blockers.filter((b) => !b.resolved)

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold">{run.employee.full_name}</h1>
          <p className="text-sm text-muted-foreground">
            {run.employee.role.replace(/_/g, ' ')} · {run.employee.department}
            {run.duration_seconds != null &&
              ` · completed in ${formatDuration(run.duration_seconds)}`}
          </p>
        </div>
        <StatusBadge status={run.status} />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-3">
          {/* Active blockers surface ABOVE agent cards */}
          {activeBlockers.map((b) => (
            <BlockerNotification key={b.id} blocker={b} runId={runId} />
          ))}
          {run.agents.map((a) => (
            <AgentCard key={a.id} agent={a} />
          ))}
        </div>
        <div className="lg:col-span-1">
          <AuditLog entries={run.audit_log} />
        </div>
      </div>
    </div>
  )
}

function DashboardSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-12 w-72" />
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-3">
          {[1, 2, 3].map((i) => <Skeleton key={i} className="h-20 w-full" />)}
        </div>
        <Skeleton className="h-64 w-full" />
      </div>
    </div>
  )
}
```

---

## 16. Route — /history

### `src/routes/history.tsx`

```typescript
import { createFileRoute, Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { z } from 'zod'
import { onboardingApi } from '@/api/onboarding'
import { StatusBadge } from '@/components/dashboard/StatusBadge'
import { Card, CardContent } from '@/components/ui/card'
import { formatDate } from '@/lib/utils'

const searchSchema = z.object({
  status: z.enum(['all', 'complete', 'failed', 'blocked']).default('all'),
})

export const Route = createFileRoute('/history')({
  validateSearch: searchSchema,
  component: HistoryPage,
})

function HistoryPage() {
  const { status } = Route.useSearch()
  const navigate = Route.useNavigate()

  const { data: runs = [], isLoading } = useQuery({
    queryKey: ['runs', 'list', status],
    queryFn:  onboardingApi.listRuns,
    staleTime: 1000 * 30,
  })

  const filtered = status === 'all' ? runs : runs.filter((r) => r.status === status)

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">History</h1>
        <div className="flex gap-2">
          {(['all', 'complete', 'failed'] as const).map((s) => (
            <button key={s}
              onClick={() => navigate({ search: (prev) => ({ ...prev, status: s }) })}
              className={`rounded-full px-3 py-1 text-xs font-medium transition-colors
                ${status === s
                  ? 'bg-primary text-primary-foreground'
                  : 'bg-muted text-muted-foreground hover:bg-muted/80'}`}>
              {s}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading…</p>
      ) : filtered.length === 0 ? (
        <p className="text-sm text-muted-foreground">No runs found.</p>
      ) : (
        <div className="space-y-2">
          {filtered.map((run) => (
            <Link key={run.id} to="/dashboard/$runId" params={{ runId: run.id }}>
              <Card className="cursor-pointer transition-colors hover:border-primary/40">
                <CardContent className="flex items-center justify-between py-4">
                  <div>
                    <p className="font-medium text-sm">{run.employee.full_name}</p>
                    <p className="text-xs text-muted-foreground">
                      {run.employee.role.replace(/_/g, ' ')} · {formatDate(run.created_at)}
                    </p>
                  </div>
                  <StatusBadge status={run.status} />
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
```

---

## 17. Component — IntakeForm

### `src/components/onboarding/IntakeForm.tsx`

```typescript
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ToolSelector } from './ToolSelector'
import { useStartOnboarding } from '@/hooks/useOnboardingRun'

const schema = z.object({
  full_name:       z.string().min(2, 'At least 2 characters'),
  email:           z.string().email('Valid email required'),
  role:            z.enum(['software_engineer', 'designer', 'sales', 'manager']),
  department:      z.string().min(1, 'Required'),
  start_date:      z.string().min(1, 'Required'),
  manager_name:    z.string().min(2, 'At least 2 characters'),
  tools_requested: z.array(z.string()).min(1, 'Select at least one tool'),
})

type FormValues = z.infer<typeof schema>

export function IntakeForm({ onSuccess }: { onSuccess: (runId: string) => void }) {
  const start = useStartOnboarding()

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      full_name: '', email: '', role: 'software_engineer',
      department: '', start_date: '', manager_name: '',
      tools_requested: ['gsuite', 'slack', 'github'],
    },
  })

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit((v) => start.mutate(v, { onSuccess: (r) => onSuccess(r.id) }))} noValidate>
        <Card>
          <CardContent className="pt-6 space-y-5">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField control={form.control} name="full_name"
                render={({ field }) => (
                  <FormItem><FormLabel>Full Name</FormLabel>
                    <FormControl><Input placeholder="David Musonda" {...field} /></FormControl>
                    <FormMessage /></FormItem>
                )} />
              <FormField control={form.control} name="email"
                render={({ field }) => (
                  <FormItem><FormLabel>Work Email</FormLabel>
                    <FormControl><Input type="email" placeholder="david@company.com" {...field} /></FormControl>
                    <FormMessage /></FormItem>
                )} />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField control={form.control} name="role"
                render={({ field }) => (
                  <FormItem><FormLabel>Role</FormLabel>
                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                      <FormControl><SelectTrigger><SelectValue placeholder="Select role" /></SelectTrigger></FormControl>
                      <SelectContent>
                        <SelectItem value="software_engineer">Software Engineer</SelectItem>
                        <SelectItem value="designer">Designer</SelectItem>
                        <SelectItem value="sales">Sales</SelectItem>
                        <SelectItem value="manager">Manager</SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage /></FormItem>
                )} />
              <FormField control={form.control} name="department"
                render={({ field }) => (
                  <FormItem><FormLabel>Department</FormLabel>
                    <FormControl><Input placeholder="Engineering" {...field} /></FormControl>
                    <FormMessage /></FormItem>
                )} />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField control={form.control} name="start_date"
                render={({ field }) => (
                  <FormItem><FormLabel>Start Date</FormLabel>
                    <FormControl><Input type="date" {...field} /></FormControl>
                    <FormMessage /></FormItem>
                )} />
              <FormField control={form.control} name="manager_name"
                render={({ field }) => (
                  <FormItem><FormLabel>Manager</FormLabel>
                    <FormControl><Input placeholder="Jane Smith" {...field} /></FormControl>
                    <FormMessage /></FormItem>
                )} />
            </div>

            <FormField control={form.control} name="tools_requested"
              render={({ field }) => (
                <FormItem><FormLabel>Tools to Provision</FormLabel>
                  <ToolSelector value={field.value} onChange={field.onChange} />
                  <FormMessage /></FormItem>
              )} />
          </CardContent>

          <CardFooter className="border-t pt-4">
            <Button type="submit" className="w-full" size="lg" disabled={start.isPending}>
              {start.isPending ? 'Launching agents…' : '🚀 Start Onboarding'}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </Form>
  )
}
```

---

## 18. Component — ToolSelector

### `src/components/onboarding/ToolSelector.tsx`

```typescript
import { cn } from '@/lib/utils'

const TOOLS = [
  { id: 'gsuite', label: 'Google Workspace', icon: '🔵' },
  { id: 'slack',  label: 'Slack',            icon: '💜' },
  { id: 'github', label: 'GitHub',           icon: '⚫' },
  { id: 'jira',   label: 'Jira',             icon: '🔷' },
  { id: 'zoom',   label: 'Zoom',             icon: '🔵' },
] as const

interface Props { value: string[]; onChange: (v: string[]) => void }

export function ToolSelector({ value, onChange }: Props) {
  const toggle = (id: string) =>
    onChange(value.includes(id) ? value.filter((t) => t !== id) : [...value, id])

  return (
    <div className="flex flex-wrap gap-2">
      {TOOLS.map((t) => {
        const on = value.includes(t.id)
        return (
          <button key={t.id} type="button" onClick={() => toggle(t.id)}
            className={cn(
              'flex items-center gap-2 rounded-lg border px-3 py-2 text-sm transition-all select-none',
              on
                ? 'border-primary bg-primary/5 text-primary font-medium'
                : 'border-border bg-background text-muted-foreground hover:border-primary/40'
            )}>
            <span aria-hidden>{t.icon}</span>
            {t.label}
            {on && <span className="text-xs opacity-70">✓</span>}
          </button>
        )
      })}
    </div>
  )
}
```

---

## 19. Component — PlanPreview

### `src/components/onboarding/PlanPreview.tsx`

```typescript
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'

interface PlanItem { tool: string; name: string; icon: string; actions: string[] }

interface Props {
  employeeName: string
  items: PlanItem[]
  onConfirm: () => void
  onCancel: () => void
  isLoading: boolean
}

export function PlanPreview({ employeeName, items, onConfirm, onCancel, isLoading }: Props) {
  return (
    <Card className="border-2 border-primary/30">
      <CardHeader>
        <CardTitle className="text-sm">⚡ Agent Plan for {employeeName}</CardTitle>
        <p className="text-xs text-muted-foreground">
          Review these actions before agents execute. Cannot be undone mid-run.
        </p>
      </CardHeader>
      <CardContent className="divide-y">
        {items.map((item) => (
          <div key={item.tool} className="py-3 flex gap-3">
            <span className="text-xl mt-0.5" aria-hidden>{item.icon}</span>
            <div className="space-y-1">
              <p className="font-medium text-sm">{item.name}</p>
              <ul className="space-y-0.5">
                {item.actions.map((a, i) => (
                  <li key={i} className="flex gap-1.5 text-xs text-muted-foreground">
                    <span className="opacity-40">→</span>{a}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ))}
      </CardContent>
      <CardFooter className="gap-2 border-t pt-4">
        <Button onClick={onConfirm} disabled={isLoading} className="flex-1">
          {isLoading ? 'Launching…' : '✓ Confirm & Execute'}
        </Button>
        <Button variant="outline" onClick={onCancel} disabled={isLoading} className="flex-1">
          Cancel
        </Button>
      </CardFooter>
    </Card>
  )
}
```

---

## 20. Component — AgentCard

### `src/components/dashboard/AgentCard.tsx`

```typescript
import { useState } from 'react'
import { ChevronDown, ChevronRight, CheckCircle2, Loader2, AlertCircle, Circle } from 'lucide-react'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { cn } from '@/lib/utils'
import type { AgentStatus } from '@/api/types'

const CFG: Record<AgentStatus['status'], {
  label: string; variant: 'default'|'secondary'|'destructive'|'outline'; bar: string; pct: number
}> = {
  queued:   { label: 'Queued',   variant: 'outline',     bar: 'bg-muted',       pct: 0   },
  running:  { label: 'Running',  variant: 'secondary',   bar: 'bg-amber-400',   pct: 55  },
  blocked:  { label: 'Blocked',  variant: 'destructive', bar: 'bg-destructive', pct: 40  },
  complete: { label: 'Complete', variant: 'default',     bar: 'bg-green-500',   pct: 100 },
  failed:   { label: 'Failed',   variant: 'destructive', bar: 'bg-destructive', pct: 100 },
}

export function AgentCard({ agent }: { agent: AgentStatus }) {
  const [open, setOpen] = useState(agent.status === 'blocked' || agent.status === 'failed')
  const cfg = CFG[agent.status]

  return (
    <Card className={cn(
      'overflow-hidden transition-all duration-200',
      agent.status === 'blocked' && 'border-destructive ring-1 ring-destructive/20',
      agent.status === 'complete' && 'border-green-500/30',
    )}>
      <div className={cn('h-0.5', cfg.bar)} />

      <CardHeader className="flex flex-row items-center gap-3 py-3 cursor-pointer select-none"
        onClick={() => setOpen((o) => !o)} role="button" aria-expanded={open}>
        <span className="text-xl" aria-hidden>{agent.icon}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-sm">{agent.name}</span>
            <Badge variant={cfg.variant} className="text-xs">{cfg.label}</Badge>
          </div>
          {agent.current_step && (
            <p className="text-xs text-muted-foreground truncate mt-0.5">{agent.current_step}</p>
          )}
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          {agent.duration_seconds != null && (
            <span className="text-xs font-mono text-muted-foreground">{agent.duration_seconds}s</span>
          )}
          {open ? <ChevronDown className="h-4 w-4 text-muted-foreground" />
                : <ChevronRight className="h-4 w-4 text-muted-foreground" />}
        </div>
      </CardHeader>

      <div className="px-4 pb-2">
        <Progress value={cfg.pct} className="h-0.5" />
      </div>

      {open && (
        <CardContent className="pt-2 pb-4 space-y-1.5">
          {agent.completed_steps.map((s, i) => (
            <div key={i} className="flex items-start gap-2 text-xs">
              <CheckCircle2 className="h-3.5 w-3.5 text-green-500 mt-0.5 flex-shrink-0" />
              <span>{s}</span>
            </div>
          ))}
          {agent.current_step && agent.status === 'running' && (
            <div className="flex items-start gap-2 text-xs">
              <Loader2 className="h-3.5 w-3.5 text-amber-500 animate-spin mt-0.5 flex-shrink-0" />
              <span className="text-amber-600 font-medium">{agent.current_step}</span>
            </div>
          )}
          {agent.error && (
            <div className="flex items-start gap-2 text-xs mt-1 rounded bg-destructive/10 p-2">
              <AlertCircle className="h-3.5 w-3.5 text-destructive mt-0.5 flex-shrink-0" />
              <span className="text-destructive">{agent.error}</span>
            </div>
          )}
        </CardContent>
      )}
    </Card>
  )
}
```

---

## 21. Component — BlockerNotification

### `src/components/dashboard/BlockerNotification.tsx`

```typescript
import { AlertTriangle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { useHITL } from '@/hooks/useHITL'
import type { Blocker } from '@/api/types'

export function BlockerNotification({ blocker, runId }: { blocker: Blocker; runId: string }) {
  const { proceed, skip, isProceedPending, isSkipPending } = useHITL(runId, blocker.id)
  const busy = isProceedPending || isSkipPending

  const steps = blocker.blocker_type === 'ui_takeover'
    ? [`Open ${blocker.agent_name} admin in your browser`,
       'Complete the required action (MFA, CAPTCHA, etc.)',
       'Return here and press "Agent Proceed"']
    : ['Review the action the agent is requesting approval for',
       'Press "Approve" to allow, or "Skip" to bypass this tool']

  return (
    <Card className="border-2 border-destructive animate-in slide-in-from-top-2 duration-300">
      <CardHeader className="rounded-t-lg bg-destructive px-4 py-3 text-destructive-foreground">
        <div className="flex items-center gap-3">
          <div className="flex h-7 w-7 items-center justify-center rounded bg-white/20">
            <AlertTriangle className="h-4 w-4" aria-hidden />
          </div>
          <div className="flex-1">
            <p className="font-semibold text-sm">Agent Requires Your Action</p>
            <p className="text-xs opacity-75">
              {blocker.agent_name} · step {blocker.step} · {blocker.step_label}
            </p>
          </div>
          <span className="flex items-center gap-1 rounded-full bg-white/20 px-2 py-0.5 text-xs">
            <span className="animate-pulse">●</span> PAUSED
          </span>
        </div>
      </CardHeader>

      <CardContent className="space-y-4 pt-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground mb-1">
            What happened
          </p>
          <p className="text-sm">{blocker.description}</p>
        </div>

        {blocker.screenshot_url && (
          <div className="rounded-md bg-muted p-2">
            <p className="text-xs text-muted-foreground mb-1.5">📸 Agent screenshot</p>
            <img src={blocker.screenshot_url} alt="Agent screenshot" className="w-full rounded border" />
          </div>
        )}

        <div className="rounded-md border border-amber-200 bg-amber-50 p-3">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-amber-800">
            Action required
          </p>
          <ol className="space-y-1.5">
            {steps.map((step, i) => (
              <li key={i} className="flex gap-2 text-sm text-amber-900">
                <span className="flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-full bg-amber-500 text-white text-xs font-bold">
                  {i + 1}
                </span>
                {step}
              </li>
            ))}
          </ol>
        </div>

        <div className="flex gap-2">
          <Button className="flex-1" onClick={proceed} disabled={busy}>
            {isProceedPending ? 'Resuming…' : '▶ Agent Proceed'}
          </Button>
          <Button variant="outline" className="flex-1" onClick={skip} disabled={busy}>
            Skip {blocker.agent_name}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
```

---

## 22. Component — AuditLog

### `src/components/dashboard/AuditLog.tsx`

```typescript
import { useEffect, useRef } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import type { AuditEntry } from '@/api/types'

const LEVEL: Record<AuditEntry['level'], string> = {
  info:    'text-muted-foreground',
  warn:    'text-amber-600',
  error:   'text-destructive',
  success: 'text-green-600',
}

export function AuditLog({ entries }: { entries: AuditEntry[] }) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [entries.length])

  return (
    <Card className="sticky top-20">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-semibold">Audit Log</CardTitle>
          <span className="text-xs text-muted-foreground">{entries.length} events</span>
        </div>
      </CardHeader>
      <CardContent className="p-0">
        <div className="h-[440px] overflow-y-auto px-4 pb-4 space-y-0">
          {entries.map((e) => (
            <div key={e.id}
              className="flex gap-2 border-b border-border/40 py-2 last:border-0 animate-in fade-in duration-200">
              <time className="w-14 flex-shrink-0 pt-px font-mono text-[10px] text-muted-foreground/70"
                dateTime={e.timestamp}>
                {new Date(e.timestamp).toLocaleTimeString('en', {
                  hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
                })}
              </time>
              <span className="flex-shrink-0 text-sm" aria-hidden>{e.icon}</span>
              <p className={cn('text-xs leading-relaxed', LEVEL[e.level])}>{e.message}</p>
            </div>
          ))}
          <div ref={bottomRef} aria-hidden />
        </div>
      </CardContent>
    </Card>
  )
}
```

---

## 23. Component — StatusBadge

### `src/components/dashboard/StatusBadge.tsx`

```typescript
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import type { RunStatus } from '@/api/types'

const CFG: Record<RunStatus, { label: string; cls: string }> = {
  pending:              { label: 'Pending',        cls: 'bg-muted text-muted-foreground border'               },
  running:              { label: 'Running',         cls: 'bg-amber-100 text-amber-800 border-amber-300'        },
  blocked:              { label: 'Needs Attention', cls: 'bg-red-100 text-red-800 border-red-300 animate-pulse' },
  complete:             { label: 'Complete',        cls: 'bg-green-100 text-green-800 border-green-300'        },
  failed:               { label: 'Failed',          cls: 'bg-red-100 text-red-800 border-red-300'              },
  complete_with_errors: { label: 'Partial',         cls: 'bg-amber-100 text-amber-800 border-amber-300'        },
}

export function StatusBadge({ status }: { status: RunStatus }) {
  const { label, cls } = CFG[status]
  return (
    <Badge variant="outline" className={cn('font-medium text-xs', cls)}>
      {label}
    </Badge>
  )
}
```

---

## 24. Hook — useOnboardingRun

### `src/hooks/useOnboardingRun.ts`

```typescript
import { queryOptions, useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { onboardingApi } from '@/api/onboarding'
import type { EmployeeCreate } from '@/api/types'

const ACTIVE = new Set(['pending', 'running', 'blocked'])

// Exported so route loaders can use the same options object — never define inline in a hook
export const runQueryOptions = (runId: string) =>
  queryOptions({
    queryKey: ['runs', runId],
    queryFn:  () => onboardingApi.getRun(runId),
    refetchInterval: (q) => ACTIVE.has(q.state.data?.status ?? '') ? 2000 : false,
  })

export function useOnboardingRun(runId: string) {
  return useQuery(runQueryOptions(runId))
}

export function useStartOnboarding() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (e: EmployeeCreate) => onboardingApi.startRun(e),
    onSuccess: (run) => {
      qc.setQueryData(['runs', run.id], run)         // Pre-seed cache
      qc.invalidateQueries({ queryKey: ['runs', 'list'] })
    },
  })
}
```

---

## 25. Hook — useHITL

### `src/hooks/useHITL.ts`

```typescript
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { onboardingApi } from '@/api/onboarding'
import { toast } from 'sonner'

export function useHITL(runId: string, blockerId: string) {
  const qc = useQueryClient()
  const invalidate = () => qc.invalidateQueries({ queryKey: ['runs', runId] })

  const proceedMutation = useMutation({
    mutationFn: () => onboardingApi.proceedHITL(runId, blockerId),
    onSuccess: () => { invalidate(); toast({ title: 'Agent resumed' }) },
    onError: (e: Error) => toast({ title: 'Could not resume', description: e.message, variant: 'destructive' }),
  })

  const skipMutation = useMutation({
    mutationFn: () => onboardingApi.skipHITL(runId, blockerId),
    onSuccess: () => { invalidate(); toast({ title: 'Tool skipped' }) },
  })

  return {
    proceed:          () => proceedMutation.mutate(),
    skip:             () => skipMutation.mutate(),
    isProceedPending: proceedMutation.isPending,
    isSkipPending:    skipMutation.isPending,
  }
}
```

---

## 26. Hook — useRunWebSocket

### `src/hooks/useRunWebSocket.ts`

```typescript
import { useEffect, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'

const WS_BASE = import.meta.env.VITE_WS_URL ?? 'ws://localhost:8000'

const INVALIDATING = new Set([
  'agent_update', 'blocker_created', 'blocker_resolved', 'run_complete', 'run_failed',
])

export function useRunWebSocket(runId: string) {
  const qc = useQueryClient()
  const pingRef = useRef<ReturnType<typeof setInterval>>()

  useEffect(() => {
    const ws = new WebSocket(`${WS_BASE}/ws/runs/${runId}`)

    ws.onopen = () => {
      pingRef.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send('ping')
      }, 25_000)
    }

    ws.onmessage = ({ data }) => {
      try {
        const event = JSON.parse(data as string)
        if (INVALIDATING.has(event.type)) {
          // Trigger immediate background refetch — deduplication handled by TanStack Query
          qc.invalidateQueries({ queryKey: ['runs', runId] })
        }
      } catch { /* ignore pong and non-JSON messages */ }
    }

    return () => {
      clearInterval(pingRef.current)
      ws.close()
    }
  }, [runId, qc])
}
```

> **Why `invalidateQueries` instead of `setQueryData` from the WebSocket payload?** Updating cache from the WebSocket payload is tempting but makes the WebSocket the source of truth. If any payload field is missing or stale, the UI diverges silently. `invalidateQueries` forces a clean refetch — slightly slower but always correct.

---

## 27. Environment Variables

### `.env.local` (development — never commit)

```bash
# Leave VITE_API_URL empty — Vite proxy routes /api/* to localhost:8000
VITE_API_URL=
VITE_WS_URL=ws://localhost:8000
```

### `.env.production`

```bash
VITE_API_URL=https://api.onboardos.example.com
VITE_WS_URL=wss://api.onboardos.example.com
```

All frontend env vars **must be prefixed `VITE_`** — Vite strips any un-prefixed variable before bundling. Accessing an un-prefixed var evaluates to `undefined` in the browser with no error.

---

## 28. npm Scripts

### `package.json`

```json
{
  "scripts": {
    "dev":        "vite",
    "build":      "tsc -b && vite build",
    "preview":    "vite preview --port 4173",
    "type-check": "tsc --noEmit",
    "lint":       "eslint src --ext .ts,.tsx --report-unused-disable-directives",
    "test":       "vitest",
    "test:e2e":   "playwright test"
  }
}
```

Run `npm run dev` at least once before `type-check` — the router plugin must generate `routeTree.gen.ts` for the compiler to find it. Always run `npm run type-check` before committing. TypeScript catches API contract mismatches that runtime errors only surface in production.
