import type { ServiceConnection, ServiceTemplate, TemplateReadinessReport } from "@/api/types"

interface ServiceTemplateSelectorProps {
  templates: ServiceTemplate[]
  value: string[]
  readinessReports?: TemplateReadinessReport[]
  connections?: ServiceConnection[]
  onChange: (templateIds: string[]) => void
}

export function ServiceTemplateSelector({
  templates,
  value,
  readinessReports = [],
  connections = [],
  onChange,
}: ServiceTemplateSelectorProps) {
  function toggle(templateId: string) {
    onChange(
      value.includes(templateId)
        ? value.filter((current) => current !== templateId)
        : [...value, templateId],
    )
  }

  return (
    <div className="grid gap-3">
      {templates.map((template) => {
        const readiness = readinessReports.find((report) => report.template_id === template.id)
        const isSelected = value.includes(template.id)
        const stageLabel = `${template.stages.length} stage${template.stages.length === 1 ? "" : "s"}`
        const readyConnection = connections.find(
          (connection) => connection.template_id === template.id && connection.status === "ready",
        )
        const reauthConnection = connections.find(
          (connection) => connection.template_id === template.id && connection.status === "reauth_required",
        )

        return (
          <label
            key={template.id}
            className="app-panel flex cursor-pointer items-start gap-3 rounded-[1rem] p-4"
          >
            <input
              aria-label={template.name}
              checked={isSelected}
              className="mt-1"
              onChange={() => toggle(template.id)}
              type="checkbox"
            />
            <div className="space-y-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span>{template.icon ?? "•"}</span>
                  <span className="font-semibold app-title">{template.name}</span>
                </div>
                {template.description ? <p className="text-sm app-muted">{template.description}</p> : null}
                <p className="text-xs app-muted">{template.start_url}</p>
              </div>

              <div className="flex flex-wrap gap-2">
                <MetadataChip label={template.is_builtin ? "Built-in template" : "Custom template"} />
                <MetadataChip label={stageLabel} />
                {readiness ? <MetadataChip label={capitalize(readiness.status)} tone={readiness.status} /> : null}
              </div>

              {isSelected && readiness?.issues.length ? (
                <div className="space-y-1">
                  {readiness.issues.map((issue) => (
                    <p key={`${template.id}-${issue.code}`} className="text-sm app-muted">
                      {issue.message}
                    </p>
                  ))}
                </div>
              ) : null}

              {isSelected ? (
                <div className="space-y-1">
                  {readyConnection ? (
                    <p className="text-sm app-muted">Ready connection: {readyConnection.name}</p>
                  ) : reauthConnection ? (
                    <p className="text-sm app-muted">Connection requires re-authentication</p>
                  ) : (
                    <p className="text-sm app-muted">No ready connection available</p>
                  )}
                </div>
              ) : null}
            </div>
          </label>
        )
      })}
    </div>
  )
}

interface MetadataChipProps {
  label: string
  tone?: "ready" | "warning" | "blocked"
}

function MetadataChip({ label, tone }: MetadataChipProps) {
  const toneClasses =
    tone === "blocked"
      ? "border-[hsl(var(--destructive))/0.24] bg-[hsl(var(--destructive))/0.08] text-[hsl(var(--destructive))]"
      : tone === "warning"
        ? "border-[hsl(var(--warning))/0.28] bg-[hsl(var(--warning))/0.12] text-[hsl(var(--warning-foreground))]"
        : tone === "ready"
          ? "border-[hsl(var(--primary))/0.24] bg-[hsl(var(--primary))/0.08] text-[hsl(var(--primary))]"
          : "border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] text-[hsl(var(--muted-foreground))]"

  return <span className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold ${toneClasses}`}>{label}</span>
}

function capitalize(value: string) {
  return `${value.slice(0, 1).toUpperCase()}${value.slice(1)}`
}
