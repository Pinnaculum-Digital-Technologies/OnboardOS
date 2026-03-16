import type { Blocker } from "@/api/types"
import { motion } from "framer-motion"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useHITL } from "@/hooks/useHITL"
import { formatDate } from "@/lib/utils"

interface BlockerNotificationProps {
  blocker: Blocker
  runId: string
  index?: number
}

export function BlockerNotification({ blocker, runId, index = 0 }: BlockerNotificationProps) {
  const { proceed, skip, isProceedPending, isSkipPending } = useHITL(runId, blocker.id)

  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08, duration: 0.32 }}
    >
      <Card className="relative overflow-hidden">
        <div
          className="pointer-events-none absolute left-8 top-0 bottom-0 w-px"
          style={{ background: "linear-gradient(180deg, var(--tone-waiting-fill), transparent)" }}
        />
        <CardHeader className="pb-4">
          <div className="flex items-start gap-4">
            <span
              className="mt-1 flex h-10 w-10 items-center justify-center rounded-xl border text-lg"
              style={{
                borderColor: "var(--tone-waiting-border)",
                background: "var(--tone-waiting-bg)",
                color: "var(--tone-waiting-text)",
              }}
            >
              !
            </span>
            <div className="space-y-2">
              <p className="app-eyebrow">Review request</p>
              <CardTitle className="text-xl">{blocker.agent_name} needs a decision</CardTitle>
              <p className="text-sm app-muted">
                Step {blocker.step} · {blocker.step_label}
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4 pl-20">
          <div className="space-y-2">
            <p className="text-sm leading-6 app-muted">{blocker.description}</p>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] app-muted">
              Created {formatDate(blocker.created_at)}
            </p>
          </div>
          {blocker.screenshot_url ? (
            <div className="overflow-hidden rounded-xl border border-border/70 bg-background/80 shadow-[var(--soft-shadow)]">
              <img
                src={blocker.screenshot_url}
                alt={`${blocker.agent_name} review context`}
                className="max-h-80 w-full object-cover object-top"
              />
            </div>
          ) : null}
          {blocker.resolved ? (
            <p
              className="rounded-xl border px-4 py-3 text-sm font-medium"
              style={{
                borderColor: "var(--tone-complete-border)",
                background: "var(--tone-complete-bg)",
                color: "var(--tone-complete-text)",
              }}
            >
              Resolved via {blocker.resolution}
            </p>
          ) : (
            <div className="flex flex-wrap gap-3">
              <Button onClick={proceed} disabled={isProceedPending || isSkipPending}>
                Approve and continue
              </Button>
              <Button variant="outline" onClick={skip} disabled={isProceedPending || isSkipPending}>
                Skip this tool
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  )
}
