import { Card, CardContent } from "@/components/ui/card"
import { CompletionSummary, WelcomeHandoff, RunStatus } from "@/api/types"
import { formatDuration } from "@/lib/utils"

interface CompletionPanelProps {
  status: RunStatus
  summary?: CompletionSummary | null
  handoff?: WelcomeHandoff | null
}

export function CompletionPanel({ status, summary, handoff }: CompletionPanelProps) {
  const isTerminal = ["complete", "failed", "complete_with_errors"].includes(status)

  if (!isTerminal || !summary || !handoff) {
    return (
      <Card className="border-none bg-transparent shadow-none">
        <CardContent className="px-0 pb-0 pt-0 text-sm leading-7 app-muted">
          Completion and welcome handoff details will appear here once all tools finish provisioning.
        </CardContent>
      </Card>
    )
  }

  const isSuccess = summary.terminal_status === "complete"
  const isPartial = summary.terminal_status === "complete_with_errors"

  return (
    <div className="space-y-4">
      <div
        className="app-panel relative overflow-hidden rounded-[1.2rem] border p-5"
        style={{
          borderColor: `var(--tone-${isSuccess ? "complete" : isPartial ? "waiting" : "failed"}-border)`,
          background: `var(--tone-${isSuccess ? "complete" : isPartial ? "waiting" : "failed"}-bg)`,
        }}
      >
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="app-eyebrow">Run outcome</p>
            <h3 className="mt-3 text-2xl font-semibold app-title">
              {isSuccess ? "All tools succeeded" : isPartial ? "Partially completed" : "Run failed"}
            </h3>
          </div>
          <span className="rounded-lg border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface))] px-3 py-2 text-lg font-mono tracking-tight text-[hsl(var(--foreground))]">
            {summary.successful_tools} / {summary.total_tools} tools
          </span>
        </div>
        <p className="mt-2 text-sm app-muted">Total duration: {formatDuration(summary.duration_seconds)}</p>
      </div>

      <div className="app-panel-soft rounded-[1.2rem] p-5">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="app-eyebrow">Welcome handoff</p>
            <p className="mt-2 text-sm app-muted">Final message state for the new hire.</p>
          </div>
          <span
            className="app-chip rounded-lg px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em]"
            style={{
              color: `var(--tone-${handoff.status === "mocked" || handoff.status === "queued" ? "complete" : "failed"}-text)`,
            }}
          >
            {handoff.status}
          </span>
        </div>
        {handoff.reason ? (
          <p className="mt-3 text-sm leading-6 app-muted">Reason: {handoff.reason.replace(/_/g, " ")}</p>
        ) : (
          <p className="mt-3 text-sm italic leading-relaxed app-muted">"{handoff.message_preview}"</p>
        )}
      </div>
    </div>
  )
}
