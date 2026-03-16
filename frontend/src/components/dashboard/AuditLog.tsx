import type { AuditEntry } from "@/api/types"
import { motion } from "framer-motion"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { getLogLevelMeta } from "@/lib/status"
import { formatDate } from "@/lib/utils"

interface AuditLogProps {
  entries: AuditEntry[]
}

export function AuditLog({ entries }: AuditLogProps) {
  return (
    <Card className="h-full overflow-hidden border-none bg-transparent shadow-none">
      <CardHeader className="border-b border-[hsl(var(--border-soft))] px-0 pb-4 pt-0">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="app-eyebrow">Activity and notes</p>
            <CardTitle className="mt-2 text-xl">Audit log</CardTitle>
          </div>
          <div className="app-chip rounded-lg px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em]">
            {entries.length} events
          </div>
        </div>
      </CardHeader>
      <CardContent className="px-0 pb-0">
        <div className="space-y-3">
          {entries.length === 0 && <p className="text-sm app-muted">No events yet.</p>}
          {entries.map((entry, index) => {
            const meta = getLogLevelMeta(entry.level)

            return (
              <motion.div
                key={entry.id}
                className="relative rounded-xl border p-4 pl-14"
                style={meta.surfaceStyle}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.03, duration: 0.22 }}
              >
                {index < entries.length - 1 && (
                  <span
                    className="absolute left-[1.45rem] top-10 h-[calc(100%+0.85rem)] w-px"
                    style={{ background: "linear-gradient(180deg, hsl(var(--border)), transparent)" }}
                  />
                )}
                <span className="absolute left-4 top-4 h-3 w-3 rounded-full" style={meta.dotStyle} />
                <div className="flex items-start gap-3">
                  <span className="text-lg" aria-hidden>
                    {entry.icon}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium" style={meta.textStyle}>
                      {entry.message}
                    </p>
                    <p className="mt-1 text-xs uppercase tracking-[0.18em] text-[hsl(var(--muted-foreground))]">
                      {formatDate(entry.timestamp)}
                      {entry.agent ? ` • ${entry.agent}` : ""}
                    </p>
                  </div>
                </div>
              </motion.div>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
}
