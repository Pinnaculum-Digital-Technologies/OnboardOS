import type { ReactNode } from "react"

import axios from "axios"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import { motion } from "framer-motion"
import { z } from "zod"

import { AgentCard } from "@/components/dashboard/AgentCard"
import { AgentDetailPanel } from "@/components/dashboard/AgentDetailPanel"
import { AuditLog } from "@/components/dashboard/AuditLog"
import { BlockerNotification } from "@/components/dashboard/BlockerNotification"
import { CompletionPanel } from "@/components/dashboard/CompletionPanel"
import { NovaActivityPanel } from "@/components/dashboard/NovaActivityPanel"
import { RunLifecycleActions } from "@/components/dashboard/RunLifecycleActions"
import { StatusBadge } from "@/components/dashboard/StatusBadge"
import { Card, CardContent } from "@/components/ui/card"
import { runQueryOptions } from "@/hooks/useOnboardingRun"
import { useAgentAlerts } from "@/hooks/useAgentAlerts"
import { useRunWebSocket } from "@/hooks/useRunWebSocket"
import { formatDate, formatDuration } from "@/lib/utils"

const searchSchema = z.object({
  agent: z.string().optional(),
})

export const Route = createFileRoute("/dashboard/$runId")({
  validateSearch: searchSchema,
  loader: ({ context: { queryClient }, params: { runId } }) => queryClient.ensureQueryData(runQueryOptions(runId)),
  component: DashboardPage,
})

function DashboardPage() {
  const { runId } = Route.useParams()
  const { agent } = Route.useSearch()
  const navigate = Route.useNavigate()
  const runQuery = useQuery(runQueryOptions(runId))
  useRunWebSocket(runId)

  if (runQuery.isPending) {
    return (
      <Card className="w-full">
        <CardContent className="p-8 app-muted">Loading this onboarding run...</CardContent>
      </Card>
    )
  }

  if (runQuery.isError || !runQuery.data) {
    const statusCode = axios.isAxiosError(runQuery.error) ? runQuery.error.response?.status : undefined
    if (statusCode === 404) {
      return (
        <Card className="w-full">
          <CardContent className="space-y-4 p-8">
            <div>
              <p className="app-eyebrow">Run unavailable</p>
              <h1 className="mt-2 text-2xl app-title">Run not found</h1>
              <p className="mt-2 text-sm leading-6 app-muted">
                This run may have expired after a backend restart or been removed from in-memory storage.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <button
                className="app-button app-button-primary rounded-lg px-4 py-2 text-sm font-medium"
                onClick={() => {
                  void navigate({ to: "/onboard" })
                }}
                type="button"
              >
                Go to onboarding
              </button>
              <button
                className="app-button app-button-secondary rounded-lg px-4 py-2 text-sm font-medium"
                onClick={() => {
                  void navigate({ to: "/history" })
                }}
                type="button"
              >
                View run history
              </button>
            </div>
          </CardContent>
        </Card>
      )
    }

    return (
      <Card className="w-full">
        <CardContent className="p-8" style={{ color: "var(--tone-failed-text)" }}>
          Could not load this run.
        </CardContent>
      </Card>
    )
  }

  const run = runQuery.data
  useAgentAlerts(run.agents)
  const completion = run.agents.length
    ? Math.round(run.agents.reduce((sum, agent) => sum + agent.progress, 0) / run.agents.length)
    : 0
  const currentFocusAgent =
    run.agents.find((agent) => agent.status === "blocked") ??
    run.agents.find((agent) => agent.status === "running") ??
    run.agents.find((agent) => agent.status === "queued") ??
    run.agents[0]
  const openBlockers = run.blockers.filter((blocker) => !blocker.resolved)
  const completedAgents = run.agents.filter((agent) => agent.status === "complete").length
  const plannedServices = run.connected_services.length
    ? run.connected_services.map((service) => service.name).join(", ")
    : run.agents.map((agent) => agent.name).join(", ")
  const isTerminal = ["complete", "complete_with_errors", "failed"].includes(run.status)
  const focusedAgent = agent ? run.agents.find((candidate) => candidate.tool === agent) ?? null : null
  const focusedBlocker = focusedAgent
    ? openBlockers.find((blocker) => blocker.agent_name.toLowerCase() === focusedAgent.name.toLowerCase())
    : undefined
  const focusedAuditEntries = focusedAgent
    ? [...run.audit_log]
        .filter((entry) => entry.agent === focusedAgent.tool)
        .reverse()
    : []
  const latestActivity = currentFocusAgent
    ? [...run.audit_log]
        .reverse()
        .find((entry) => entry.agent === currentFocusAgent.tool)?.message ?? "Nova is preparing the next browser step."
    : "Nova is preparing the first browser step."
  const focusTitle = openBlockers.length
    ? `${openBlockers[0].agent_name} is waiting for approval`
    : currentFocusAgent
      ? `${currentFocusAgent.name} is in progress`
      : isTerminal
        ? "Provisioning finished"
        : "Run ready to start"
  const focusBody = openBlockers.length
    ? "A person needs to confirm the current step before provisioning can continue."
    : currentFocusAgent?.current_step
      ? `The workspace is focused on ${currentFocusAgent.current_step}.`
      : isTerminal
        ? "All services reached a terminal state. Review completion and handoff details when needed."
        : "Nova Act is preparing the first browser step."
  const novaStateLabel = openBlockers.length
    ? "Nova needs review"
    : currentFocusAgent?.status === "failed"
      ? "Nova could not continue"
      : run.status === "complete_with_errors"
        ? "Run completed with follow-up needed"
        : isTerminal
          ? "Nova finished this run"
          : "Nova is working"
  const nextHumanAction = openBlockers.length
    ? openBlockers[0]?.description ?? "Review the current service so Nova can continue."
    : currentFocusAgent?.status === "failed"
      ? currentFocusAgent.error ?? "Review the latest failure and decide whether to retry or adjust the saved service instructions."
      : null

  return (
    <div className="space-y-6">
      <motion.section
        className="app-panel app-panel-elevated relative overflow-hidden rounded-[1.6rem] p-6"
        initial={{ opacity: 0, y: 22 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.38, ease: "easeOut" }}
      >
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[hsl(var(--border-soft))] pb-5">
          <div className="space-y-2">
            <p className="app-eyebrow">Run workspace</p>
            <div>
              <h1 className="text-3xl app-title sm:text-4xl">{run.employee.full_name}</h1>
              <p className="mt-2 text-sm leading-6 app-muted">
                {run.employee.email} · {run.employee.department} · manager {run.employee.manager_name}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <RunLifecycleActions
              run={run}
              onArchived={() => {
                void navigate({ to: "/history" })
              }}
              onRestarted={(newRunId) => {
                void navigate({
                  to: "/dashboard/$runId",
                  params: { runId: newRunId },
                })
              }}
            />
            <div className="app-panel-soft rounded-lg px-4 py-3 text-right">
              <p className="app-eyebrow">Created</p>
              <p className="mt-2 text-sm font-medium text-[hsl(var(--foreground))]">{formatDate(run.created_at)}</p>
            </div>
            <StatusBadge status={run.status} />
          </div>
        </div>

        <div className="mt-6 grid gap-4 xl:grid-cols-[1.35fr_0.65fr]">
          <div
            className="rounded-[1.25rem] border p-5"
            style={{
              borderColor: openBlockers.length ? "var(--tone-waiting-border)" : "var(--tone-running-border)",
              background: openBlockers.length ? "var(--tone-waiting-bg)" : "var(--tone-running-bg)",
            }}
          >
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="space-y-3">
                <p className="app-eyebrow">{openBlockers.length ? "Needs review" : isTerminal ? "Run outcome" : "Current action"}</p>
                <div>
                  <h2 className="text-2xl font-semibold app-title">{focusTitle}</h2>
                  <p className="mt-2 max-w-2xl text-sm leading-6 app-muted">{focusBody}</p>
                </div>
              </div>
              <div className="app-panel rounded-xl px-4 py-3">
                <p className="app-eyebrow">Progress</p>
                <p className="mt-2 text-2xl font-semibold app-title">{completion}%</p>
              </div>
            </div>

            <div className="mt-5 grid gap-3 sm:grid-cols-3">
              <OperationalField label="Current service" value={currentFocusAgent?.name ?? "No active service"} />
              <OperationalField
                label="Current step"
                value={currentFocusAgent?.current_step ?? (isTerminal ? "Completed" : "Queued")}
              />
              <OperationalField
                label={openBlockers.length ? "Open reviews" : "Services complete"}
                value={openBlockers.length ? `${openBlockers.length}` : `${completedAgents}/${run.agents.length}`}
              />
            </div>
          </div>

          <div className="app-panel-soft rounded-[1.25rem] p-5">
            <div className="flex items-center justify-between gap-3">
              <p className="app-eyebrow">Run summary</p>
              <span className="app-chip rounded-lg px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em]">
                {formatDuration(run.duration_seconds)}
              </span>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-1">
              <OperationalField label="Role" value={run.employee.role.replace(/_/g, " ")} compact />
              <OperationalField label="Start date" value={run.employee.start_date} compact />
              <OperationalField label="Phone" value={run.employee.phone_number ?? "Not provided"} compact />
              <OperationalField label="Services" value={plannedServices || "No services selected"} compact />
            </div>
          </div>
        </div>
      </motion.section>

      <NovaActivityPanel
        currentAction={currentFocusAgent?.current_step ?? (isTerminal ? "Run completed" : "Queued")}
        currentService={currentFocusAgent?.name ?? "No active service"}
        latestActivity={latestActivity}
        nextHumanAction={nextHumanAction}
        stateLabel={novaStateLabel}
      />

      {openBlockers.length ? (
        <section className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="app-eyebrow">Review queue</p>
              <h2 className="mt-2 text-2xl app-title">People actions</h2>
            </div>
            <p className="text-sm app-muted">Resolve the current blocker to let Nova Act continue.</p>
          </div>
          <div className="space-y-4">
            {openBlockers.map((blocker, index) => (
              <BlockerNotification key={blocker.id} blocker={blocker} runId={run.id} index={index} />
            ))}
          </div>
        </section>
      ) : null}

      {focusedAgent ? (
        <section className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="app-eyebrow">Focused service</p>
              <h2 className="mt-2 text-2xl app-title">Detailed execution view</h2>
            </div>
            <p className="text-sm app-muted">This deep link keeps the run workspace open while showing one agent in detail.</p>
          </div>
          <AgentDetailPanel agent={focusedAgent} auditEntries={focusedAuditEntries} blocker={focusedBlocker} />
        </section>
      ) : null}

      <section className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="app-eyebrow">Services</p>
            <h2 className="mt-2 text-2xl app-title">Provisioning status</h2>
          </div>
          <p className="text-sm app-muted">
            {completedAgents} of {run.agents.length} service{run.agents.length === 1 ? "" : "s"} completed
          </p>
        </div>
        <div className="grid gap-4 xl:grid-cols-3">
          {run.agents.map((agent, index) => (
            <AgentCard key={agent.id} runId={run.id} agent={agent} index={index} isFocused={focusedAgent?.tool === agent.tool} />
          ))}
        </div>
      </section>

      <div className="grid gap-4 xl:grid-cols-2">
        <DisclosurePanel title="Completion" subtitle="Terminal outcome and welcome handoff" defaultOpen={isTerminal}>
          <CompletionPanel status={run.status} summary={run.completion_summary} handoff={run.welcome_handoff} />
        </DisclosurePanel>
        <DisclosurePanel title="Activity log" subtitle="Operational trace for this run">
          <AuditLog entries={[...run.audit_log].reverse()} />
        </DisclosurePanel>
      </div>
    </div>
  )
}

interface OperationalFieldProps {
  label: string
  value: string
  compact?: boolean
}

function OperationalField({ label, value, compact = false }: OperationalFieldProps) {
  return (
    <div className={compact ? "app-panel rounded-lg px-4 py-3" : "app-panel rounded-xl px-4 py-4"}>
      <p className="app-eyebrow">{label}</p>
      <p className="mt-2 text-sm leading-6 text-[hsl(var(--foreground))]">{value}</p>
    </div>
  )
}

interface DisclosurePanelProps {
  title: string
  subtitle: string
  defaultOpen?: boolean
  children: ReactNode
}

function DisclosurePanel({ title, subtitle, defaultOpen = false, children }: DisclosurePanelProps) {
  return (
    <details className="app-panel rounded-[1.25rem] p-5" open={defaultOpen}>
      <summary className="flex cursor-pointer list-none items-center justify-between gap-4">
        <div>
          <p className="app-eyebrow">{title}</p>
          <p className="mt-2 text-sm app-muted">{subtitle}</p>
        </div>
        <span className="app-chip rounded-lg px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em]">
          Expand
        </span>
      </summary>
      <div className="mt-4">{children}</div>
    </details>
  )
}
