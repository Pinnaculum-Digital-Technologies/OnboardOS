import type { CSSProperties } from "react"

import type { ConnectedServiceStatus, ServiceConnection } from "@/api/types"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { cn, timeAgo } from "@/lib/utils"

interface ServiceConnectionListProps {
  connections: ServiceConnection[]
  activeConnectionId: string | null
  onSelect: (connectionId: string) => void
  onStartAuth: (connectionId: string) => void
}

export function ServiceConnectionList({
  connections,
  activeConnectionId,
  onSelect,
  onStartAuth,
}: ServiceConnectionListProps) {
  return (
    <Card className="overflow-hidden">
      <CardHeader className="border-b border-[hsl(var(--border-soft))]">
        <p className="app-eyebrow">Saved services</p>
        <CardTitle>Connected service workspace</CardTitle>
        <p className="text-sm leading-6 app-muted">
          Each service keeps its own prompt, reusable admin session, and recovery state so HR can launch onboarding with
          confidence.
        </p>
      </CardHeader>
      <CardContent className="space-y-4 pt-6">
        {connections.length === 0 ? (
          <div className="rounded-[1.15rem] border border-dashed border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] px-5 py-8 text-sm leading-6 app-muted">
            Add your first connected service to capture an authenticated admin session for Nova.
          </div>
        ) : (
          connections.map((connection) => {
            const isActive = activeConnectionId === connection.id
            const statusMeta = getStatusMeta(connection.status)

            return (
              <article
                key={connection.id}
                data-testid={`connected-service-card-${connection.id}`}
                className={cn(
                  "rounded-[1.2rem] border p-5 transition-all duration-200",
                  isActive
                    ? "border-[hsl(var(--ring))] bg-[hsl(var(--surface-soft))] shadow-[0_0_0_1px_hsl(var(--ring))]"
                    : "border-[hsl(var(--border-soft))] bg-[hsl(var(--card))]",
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <button type="button" className="flex-1 text-left" onClick={() => onSelect(connection.id)}>
                    <div className="flex items-center gap-3">
                      <div
                        className="h-3 w-3 rounded-full"
                        style={{
                          background: statusMeta.dot,
                          boxShadow: `0 0 0 5px ${statusMeta.glow}`,
                        }}
                      />
                      <div>
                        <p className="text-lg font-semibold app-title">{connection.name}</p>
                        <p className="mt-1 text-sm app-muted">{connection.base_url}</p>
                      </div>
                    </div>
                    <p className="mt-4 line-clamp-2 text-sm leading-6 app-muted">{connection.instruction_prompt}</p>
                    <div className="mt-4 flex flex-wrap items-center gap-2 text-xs app-muted">
                      {connection.last_verified_at ? <span>Verified {timeAgo(connection.last_verified_at)}</span> : <span>Not verified yet</span>}
                      {connection.browser_profile_id ? <span>Saved session ready</span> : <span>No saved session</span>}
                    </div>
                    {connection.last_error ? <p className="mt-3 text-sm leading-6" style={{ color: "var(--tone-failed-text)" }}>{connection.last_error}</p> : null}
                  </button>

                  <Badge className="shrink-0" style={statusMeta.badgeStyle}>
                    {statusMeta.label}
                  </Badge>
                </div>

                <div className="mt-4 flex flex-wrap items-center gap-3">
                  <Button
                    type="button"
                    size="sm"
                    variant={connection.status === "ready" ? "outline" : "default"}
                    onClick={() => onStartAuth(connection.id)}
                  >
                    {getAuthActionLabel(connection.status)}
                  </Button>
                  <Button type="button" size="sm" variant="secondary" onClick={() => onSelect(connection.id)}>
                    {isActive ? "Viewing details" : "View details"}
                  </Button>
                </div>
              </article>
            )
          })
        )}
      </CardContent>
    </Card>
  )
}

function getAuthActionLabel(status: ConnectedServiceStatus): string {
  if (status === "reauth_required" || status === "failed") {
    return "Retry auth"
  }

  return "Authenticate service"
}

function getStatusMeta(status: ConnectedServiceStatus): {
  label: string
  badgeStyle: CSSProperties
  dot: string
  glow: string
} {
  const tone = status === "ready"
    ? "tone-complete"
    : status === "reauth_required" || status === "failed"
      ? "tone-failed"
      : status === "auth_required"
        ? "tone-waiting"
        : "tone-pending"

  const label = status === "ready"
    ? "Ready"
    : status === "reauth_required"
      ? "Re-auth required"
      : status === "auth_required"
        ? "Awaiting finish setup"
        : status === "failed"
          ? "Needs recovery"
          : "Draft"

  return {
    label,
    badgeStyle: {
      borderColor: `var(--${tone}-border)`,
      background: `var(--${tone}-bg)`,
      color: `var(--${tone}-text)`,
    },
    dot: `var(--${tone}-fill)`,
    glow: `var(--${tone}-glow)`,
  }
}
