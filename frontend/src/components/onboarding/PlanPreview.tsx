import type { Role, ToolId } from "@/api/types"
import { planTools, toolCatalog } from "@/lib/planning"

interface SelectedServiceSummary {
  label: string
  connectionName?: string | null
  connectionStatus?: "ready" | "missing" | "reauth_required"
  promptPreview?: string | null
}

interface PlanPreviewProps {
  role: Role
  requested: ToolId[]
  selectedLabels?: string[]
  selectedServices?: SelectedServiceSummary[]
}

export function PlanPreview({ role, requested, selectedLabels, selectedServices }: PlanPreviewProps) {
  const planned = planTools(role, requested)
  const labels = selectedLabels ?? planned.map((tool) => toolCatalog[tool].label)
  const services: SelectedServiceSummary[] = selectedServices ?? labels.map((label) => ({ label }))

  return (
    <div className="app-panel-soft rounded-[1rem] p-5">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="app-eyebrow">Selected services</p>
          <p className="mt-2 text-sm app-muted">{labels.length} service{labels.length === 1 ? "" : "s"} in this run</p>
        </div>
        <span className="rounded-md border border-[hsl(var(--border-soft))] bg-[hsl(var(--card))] px-3 py-2 text-xs font-semibold text-[hsl(var(--foreground))]">
          {role.replace(/_/g, " ")}
        </span>
      </div>
      <ul className="mt-4 space-y-3">
        {services.map((service, index) => (
          <li key={service.label} className="app-panel rounded-[0.9rem] px-4 py-3">
            <div className="flex items-center gap-3">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{
                  background: index === 0 ? "var(--tone-complete-fill)" : "var(--tone-running-fill)",
                  boxShadow: index === 0 ? "0 0 0 3px var(--tone-complete-glow)" : "0 0 0 3px var(--tone-running-glow)",
                }}
              />
              <div>
                <span className="text-sm font-semibold text-[hsl(var(--foreground))]">{service.label}</span>
                {service.connectionName ? (
                  <p className="text-xs app-muted">Using {service.connectionName}</p>
                ) : service.connectionStatus === "reauth_required" ? (
                  <p className="text-xs app-muted">Connection requires re-authentication</p>
                ) : service.connectionStatus === "missing" ? (
                  <p className="text-xs app-muted">No ready connection selected</p>
                ) : null}
                {service.promptPreview ? <p className="mt-2 text-xs leading-6 app-muted">{service.promptPreview}</p> : null}
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
