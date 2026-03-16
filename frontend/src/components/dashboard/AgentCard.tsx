import { motion } from "framer-motion"
import { Link } from "@tanstack/react-router"

import type { AgentStatus } from "@/api/types"
import { StatusBadge } from "@/components/dashboard/StatusBadge"
import { buttonVariants } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { buildAgentTaskRail, getAgentActivityLabel, getStatusMeta } from "@/lib/status"
import { cn, formatDuration, timeAgo } from "@/lib/utils"

interface AgentCardProps {
  runId: string
  agent: AgentStatus
  index?: number
  isFocused?: boolean
}

export function AgentCard({ runId, agent, index = 0, isFocused = false }: AgentCardProps) {
  const statusMeta = getStatusMeta(agent.status)
  const tasks = buildAgentTaskRail(agent)
  const currentTask =
    tasks.find((task) => task.state === "running" || task.state === "waiting" || task.state === "failed") ??
    tasks.at(-1) ??
    tasks[0]
  const completedTasks = tasks.filter((task) => task.state === "complete")
  const nextTask = tasks.find((task) => task.state === "pending")
  const activityLabel = getAgentActivityLabel(agent.status)
  const liveStatusLabel = agent.current_step ?? currentTask?.label ?? "Queued"
  const isActive = agent.status === "running"
  const cardClassName = [
    "relative h-full overflow-hidden",
    isActive ? "agent-card-running" : "",
    isFocused ? "ring-2 ring-[hsl(var(--primary))] ring-offset-0" : "",
  ]
    .filter(Boolean)
    .join(" ")

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08, duration: 0.28, ease: "easeOut" }}
    >
        <Card
        className={cardClassName}
        data-agent-active={isActive ? "true" : "false"}
        data-agent-visual-state={agent.status}
      >
        <div aria-hidden className="pointer-events-none absolute inset-x-6 top-0 h-px opacity-80" style={statusMeta.accentStyle} />
        <CardHeader className="gap-4 pb-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex min-w-0 items-start gap-3">
              <span
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] text-2xl shadow-[var(--soft-shadow)]"
                aria-hidden
              >
                {agent.icon}
              </span>
              <div className="min-w-0 space-y-2">
                <CardTitle className="text-[1.2rem] leading-6">{agent.name} service</CardTitle>
                <div className="flex flex-wrap items-center gap-2">
                  {activityLabel ? (
                    <span
                      className="rounded-full border px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em]"
                      style={statusMeta.badgeStyle}
                    >
                      {activityLabel}
                    </span>
                  ) : null}
                  <span className="inline-flex items-center gap-2 rounded-full border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.22em] text-[hsl(var(--foreground))]">
                    <span aria-hidden className="h-2 w-2 rounded-full" style={statusMeta.dotStyle} />
                    {liveStatusLabel}
                  </span>
                  <span className="text-xs app-muted">{formatDuration(agent.duration_seconds)}</span>
                </div>
              </div>
            </div>
            <StatusBadge status={agent.status} />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between text-[11px] uppercase tracking-[0.22em] app-muted">
              <span>Progress</span>
              <span className="text-[hsl(var(--foreground))]">{agent.progress}%</span>
            </div>
            <Progress value={agent.progress} />
          </div>
        </CardHeader>

        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <TaskField label="Current stage" value={liveStatusLabel} />
            <TaskField label="Updated" value={timeAgo(agent.updated_at)} />
            <TaskField label="Completed" value={completedTasks.at(-1)?.label ?? "Nothing finished yet"} />
            <TaskField
              label="Next"
              value={nextTask?.label ?? (agent.status === "complete" ? "Run complete" : "No queued step")}
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs uppercase tracking-[0.22em] app-muted">Open the focused view to inspect stage-level work.</p>
            <Link
              className={cn(buttonVariants({ variant: "outline", size: "sm" }), "text-[11px] uppercase tracking-[0.22em]")}
              params={{ runId }}
              search={{ agent: agent.tool }}
              to="/dashboard/$runId"
            >
              View details
            </Link>
          </div>

          {completedTasks.length > 0 ? (
            <div className="space-y-2">
              <p className="app-eyebrow">Recent completions</p>
              <div className="flex flex-wrap gap-2">
                {completedTasks.slice(-3).map((task) => (
                  <span key={task.id} className="app-panel-soft rounded-full px-3 py-1 text-xs font-medium text-[hsl(var(--foreground))]">
                    {task.label}
                  </span>
                ))}
              </div>
            </div>
          ) : null}

          {agent.error ? (
            <div
              className="rounded-xl border px-4 py-3 text-sm"
              style={{
                borderColor: "var(--tone-failed-border)",
                background: "var(--tone-failed-surface)",
                color: "var(--tone-failed-text)",
              }}
            >
              {agent.error}
            </div>
          ) : null}
        </CardContent>
      </Card>
    </motion.div>
  )
}

interface TaskFieldProps {
  label: string
  value: string
}

function TaskField({ label, value }: TaskFieldProps) {
  return (
    <div className="app-panel rounded-lg px-4 py-3">
      <p className="app-eyebrow">{label}</p>
      <p className="mt-2 text-sm leading-6 text-[hsl(var(--foreground))]">{value}</p>
    </div>
  )
}
