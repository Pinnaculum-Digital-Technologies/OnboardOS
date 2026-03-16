import type { OnboardingRun } from "@/api/types"
import { Button } from "@/components/ui/button"
import { useArchiveRun, useRestartRun } from "@/hooks/useOnboardingRun"
import { cn } from "@/lib/utils"


const RESTARTABLE_STATUSES = new Set<OnboardingRun["status"]>(["complete", "complete_with_errors", "failed"])
const ARCHIVABLE_STATUSES = new Set<OnboardingRun["status"]>(["blocked", "complete", "complete_with_errors", "failed"])

interface RunLifecycleActionsProps {
  run: OnboardingRun
  className?: string
  onArchived?: () => void
  onRestarted?: (newRunId: string) => void
}

export function RunLifecycleActions({
  run,
  className,
  onArchived,
  onRestarted,
}: RunLifecycleActionsProps) {
  const { archiveRun, isPending: isArchivePending } = useArchiveRun()
  const { restartRun, isPending: isRestartPending } = useRestartRun()

  const canRestart = RESTARTABLE_STATUSES.has(run.status)
  const canArchive = ARCHIVABLE_STATUSES.has(run.status)

  if (!canRestart && !canArchive) {
    return null
  }

  async function handleArchive() {
    if (!window.confirm("Archive this run from the active ledger?")) {
      return
    }

    try {
      await archiveRun(run.id)
      onArchived?.()
    } catch {
      // Error toasts are handled by the mutation hook.
    }
  }

  async function handleRestart() {
    if (!window.confirm("Start a fresh workflow from this run?")) {
      return
    }

    try {
      const restarted = await restartRun(run.id)
      onRestarted?.(restarted.id)
    } catch {
      // Error toasts are handled by the mutation hook.
    }
  }

  return (
    <div className={cn("flex flex-wrap items-center gap-2", className)}>
      {canRestart ? (
        <Button
          className="text-[11px] uppercase tracking-[0.22em]"
          size="sm"
          type="button"
          variant="secondary"
          onClick={() => void handleRestart()}
          disabled={isRestartPending || isArchivePending}
        >
          Restart run
        </Button>
      ) : null}
      {canArchive ? (
        <Button
          className="text-[11px] uppercase tracking-[0.22em]"
          size="sm"
          type="button"
          variant="outline"
          onClick={() => void handleArchive()}
          disabled={isArchivePending || isRestartPending}
        >
          Archive run
        </Button>
      ) : null}
    </div>
  )
}
