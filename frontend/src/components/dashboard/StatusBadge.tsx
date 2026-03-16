import type { RunStatus, AgentStatusValue } from "@/api/types"
import { Badge } from "@/components/ui/badge"
import { getStatusMeta } from "@/lib/status"

interface StatusBadgeProps {
  status: RunStatus | AgentStatusValue
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const meta = getStatusMeta(status)

  return (
    <Badge style={meta.badgeStyle}>
      <span aria-hidden className="h-2 w-2 rounded-full" style={meta.dotStyle} />
      {status.replace(/_/g, " ")}
    </Badge>
  )
}
