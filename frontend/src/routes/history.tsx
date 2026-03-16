import { Link, createFileRoute } from "@tanstack/react-router"
import { motion } from "framer-motion"
import { z } from "zod"

import { RunLifecycleActions } from "@/components/dashboard/RunLifecycleActions"
import { StatusBadge } from "@/components/dashboard/StatusBadge"
import { buttonVariants } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { runsListQueryOptions, useRuns } from "@/hooks/useOnboardingRun"
import { cn, formatDate, timeAgo } from "@/lib/utils"

const searchSchema = z.object({
  status: z.enum(["all", "complete", "complete_with_errors", "failed", "blocked"]).default("all"),
})

export const Route = createFileRoute("/history")({
  validateSearch: searchSchema,
  loader: ({ context: { queryClient } }) => queryClient.ensureQueryData(runsListQueryOptions),
  component: HistoryPage,
})

function HistoryPage() {
  const { status } = Route.useSearch()
  const navigate = Route.useNavigate()
  const runsQuery = useRuns()
  const runs = runsQuery.data ?? []
  const filteredRuns = status === "all" ? runs : runs.filter((run) => run.status === status)

  return (
    <div className="space-y-6">
      <motion.section
        className="app-panel app-panel-elevated rounded-[1.6rem] p-6"
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.34 }}
      >
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="space-y-2">
            <p className="app-eyebrow">Operations ledger</p>
            <div>
              <h1 className="text-3xl app-title sm:text-4xl">Run history</h1>
              <p className="mt-2 text-sm leading-6 app-muted">
                Filter recent onboarding runs and reopen the live workspace when follow-up is needed.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            {(["all", "complete", "complete_with_errors", "failed", "blocked"] as const).map((value) => (
              <button
                key={value}
                className={cn(
                  "rounded-lg border px-4 py-2 text-[11px] font-semibold uppercase tracking-[0.22em] transition",
                  status !== value && "hover:text-[hsl(var(--foreground))]",
                )}
                style={
                  status === value
                    ? {
                        borderColor: "var(--tone-running-border)",
                        background: "var(--tone-running-bg)",
                        color: "var(--tone-running-text)",
                      }
                    : {
                        borderColor: "hsl(var(--border-soft))",
                        background: "hsl(var(--surface-soft))",
                        color: "hsl(var(--muted-foreground))",
                      }
                }
                type="button"
                onClick={() => {
                  void navigate({
                    search: (prev) => ({
                      ...prev,
                      status: value,
                    }),
                  })
                }}
              >
                {value.replace(/_/g, " ")}
              </button>
            ))}
          </div>
        </div>
      </motion.section>

      <div className="grid gap-4">
        {filteredRuns.map((run, index) => {
          const activeBlockers = run.blockers.filter((blocker) => !blocker.resolved).length
          const completeAgents = run.agents.filter((agent) => agent.status === "complete").length
          const serviceNames = run.connected_services.length
            ? run.connected_services.map((service) => service.name).join(", ")
            : run.agents.map((agent) => agent.name).join(", ")
          const followUpLabel = activeBlockers
            ? `${activeBlockers} review item${activeBlockers === 1 ? "" : "s"} waiting`
            : run.welcome_handoff
              ? `Welcome handoff ${run.welcome_handoff.status.replace(/_/g, " ")}`
              : "No follow-up pending"

          return (
            <motion.div
              key={run.id}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05, duration: 0.24 }}
            >
              <Card className="overflow-hidden">
                <CardContent className="grid gap-4 p-6 lg:grid-cols-[1.1fr_0.95fr_auto] lg:items-center">
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-3">
                      <h2 className="text-2xl app-title">{run.employee.full_name}</h2>
                      <StatusBadge status={run.status} />
                    </div>
                    <p className="text-sm app-muted">
                      {run.employee.role.replace(/_/g, " ")} · {run.employee.department} · {timeAgo(run.created_at)}
                    </p>
                    <p className="text-sm leading-6 app-muted">{serviceNames || "No services configured"}</p>
                  </div>
                  <div className={cn("grid gap-3", run.welcome_handoff ? "sm:grid-cols-4" : "sm:grid-cols-3")}>
                    <LedgerPill label="Services" value={`${run.agents.length}`} />
                    <LedgerPill label="Complete" value={`${completeAgents}/${run.agents.length}`} />
                    <LedgerPill label="Created" value={formatDate(run.created_at)} />
                    {run.welcome_handoff && (
                      <LedgerPill
                        label="Handoff"
                        value={run.welcome_handoff.status.replace(/_/g, " ")}
                      />
                    )}
                  </div>
                  <div className="flex flex-col items-stretch gap-3 lg:items-end">
                    <div className="app-panel-soft rounded-lg px-4 py-3 text-sm leading-6 app-muted lg:max-w-xs">
                      {followUpLabel}
                    </div>
                    <div className="flex flex-wrap justify-end gap-2">
                      <RunLifecycleActions
                        run={run}
                        onRestarted={(newRunId) => {
                          void navigate({
                            to: "/dashboard/$runId",
                            params: { runId: newRunId },
                          })
                        }}
                      />
                      <Link className={buttonVariants({ variant: "outline" })} params={{ runId: run.id }} to="/dashboard/$runId">
                        Open dashboard
                      </Link>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )
        })}

        {!filteredRuns.length && (
          <Card>
            <CardContent className="p-8 text-sm app-muted">No runs match this filter. Start a new onboarding request to begin.</CardContent>
          </Card>
        )}
      </div>
    </div>
  )
}

interface LedgerPillProps {
  label: string
  value: string
}

function LedgerPill({ label, value }: LedgerPillProps) {
  return (
    <div className="app-panel-soft rounded-lg px-4 py-3">
      <p className="app-eyebrow">{label}</p>
      <p className="mt-2 text-sm leading-6 text-[hsl(var(--foreground))]">{value}</p>
    </div>
  )
}
