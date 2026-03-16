import type { AgentStatus, AuditEntry, Blocker } from "@/api/types"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { buildAgentTaskRail, getStatusMeta, getTaskStateMeta } from "@/lib/status"
import { formatDuration, timeAgo } from "@/lib/utils"

interface AgentDetailPanelProps {
  agent: AgentStatus
  auditEntries: AuditEntry[]
  blocker?: Blocker | undefined
}

export function AgentDetailPanel({ agent, auditEntries, blocker }: AgentDetailPanelProps) {
  const statusMeta = getStatusMeta(agent.status)
  const tasks = buildAgentTaskRail(agent)
  const currentTask =
    tasks.find((task) => task.state === "running" || task.state === "waiting" || task.state === "failed") ??
    tasks.at(-1) ??
    tasks[0]
  const liveStatusLabel = agent.current_step ?? currentTask?.label ?? "Queued"

  return (
    <Card className="overflow-hidden">
      <CardHeader className="gap-4 border-b border-[hsl(var(--border-soft))] pb-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <p className="app-eyebrow">Agent details</p>
            <CardTitle className="text-2xl app-title">{agent.name}</CardTitle>
            <p className="text-sm leading-6 app-muted">
              Drill into the current browser stage, recent activity, and anything waiting on review.
            </p>
          </div>
          <span
            className="rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em]"
            style={statusMeta.badgeStyle}
          >
            {agent.status.replace(/_/g, " ")}
          </span>
        </div>

        <div className="grid gap-3 sm:grid-cols-4">
          <DetailField label="Current stage" value={liveStatusLabel} />
          <DetailField label="Updated" value={timeAgo(agent.updated_at)} />
          <DetailField label="Progress" value={`${agent.progress}%`} />
          <DetailField label="Duration" value={formatDuration(agent.duration_seconds)} />
        </div>
      </CardHeader>

      <CardContent className="grid gap-4 pt-6 xl:grid-cols-[1.15fr_0.85fr]">
        <section className="space-y-3">
          <p className="app-eyebrow">Stage rail</p>
          <ol className="space-y-3">
            {tasks.map((task) => {
              const taskMeta = getTaskStateMeta(task.state)

              return (
                <li key={task.id} className="app-panel-soft rounded-lg px-4 py-3">
                  <div className="flex items-start gap-3">
                    <span
                      aria-hidden
                      className="mt-1 h-2.5 w-2.5 shrink-0 rounded-full"
                      style={taskMeta.dotStyle}
                    />
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-[hsl(var(--foreground))]">{task.label}</p>
                      <p className="mt-1 text-xs uppercase tracking-[0.18em]" style={taskMeta.textStyle}>
                        {task.state}
                      </p>
                    </div>
                  </div>
                </li>
              )
            })}
          </ol>
        </section>

        <section className="space-y-3">
          {blocker ? (
            <div
              className="rounded-lg border px-4 py-3 text-sm leading-6"
              style={{
                borderColor: "var(--tone-waiting-border)",
                background: "var(--tone-waiting-surface)",
                color: "var(--tone-waiting-text)",
              }}
            >
              <p className="app-eyebrow">Needs review</p>
              <p className="mt-2">{blocker.description}</p>
            </div>
          ) : null}

          <div className="app-panel-soft rounded-lg px-4 py-3">
            <p className="app-eyebrow">Latest activity</p>
            <div className="mt-3 space-y-3">
              {auditEntries.length ? (
                auditEntries.slice(0, 5).map((entry) => (
                  <div key={entry.id} className="flex items-start gap-3 text-sm leading-6">
                    <span aria-hidden className="mt-0.5 text-base">
                      {entry.icon}
                    </span>
                    <div>
                      <p className="text-[hsl(var(--foreground))]">{entry.message}</p>
                      <p className="text-xs app-muted">{timeAgo(entry.timestamp)}</p>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-sm app-muted">No agent activity has been recorded yet.</p>
              )}
            </div>
          </div>

          {agent.error ? (
            <div
              className="rounded-lg border px-4 py-3 text-sm leading-6"
              style={{
                borderColor: "var(--tone-failed-border)",
                background: "var(--tone-failed-surface)",
                color: "var(--tone-failed-text)",
              }}
            >
              <p className="app-eyebrow">Failure reason</p>
              <p className="mt-2">{agent.error}</p>
            </div>
          ) : null}
        </section>
      </CardContent>
    </Card>
  )
}

interface DetailFieldProps {
  label: string
  value: string
}

function DetailField({ label, value }: DetailFieldProps) {
  return (
    <div className="app-panel-soft rounded-lg px-4 py-3">
      <p className="app-eyebrow">{label}</p>
      <p className="mt-2 text-sm leading-6 text-[hsl(var(--foreground))]">{value}</p>
    </div>
  )
}
