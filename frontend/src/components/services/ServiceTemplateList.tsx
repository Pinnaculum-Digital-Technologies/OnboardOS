import type { ServiceTemplate } from "@/api/types"
import { Button } from "@/components/ui/button"

interface ServiceTemplateListProps {
  templates: ServiceTemplate[]
  selectedTemplateId?: string | null
  onSelect?: (template: ServiceTemplate | null) => void
  onClone?: (templateId: string) => void
}

export function ServiceTemplateList({ templates, selectedTemplateId, onSelect, onClone }: ServiceTemplateListProps) {
  if (templates.length === 0) {
    return (
      <div className="app-panel-soft rounded-[1rem] p-4 text-sm app-muted">
        No custom services yet. Create your first service on the right to get started.
      </div>
    )
  }

  return (
    <div className="grid gap-3">
      {templates.map((template) => (
        <div
          key={template.id}
          className="app-panel rounded-[1rem] p-4"
          style={
            selectedTemplateId === template.id
              ? {
                  borderColor: "var(--tone-running-border)",
                  background: "var(--tone-running-bg)",
                }
              : undefined
          }
        >
          <div className="flex items-center gap-2">
            <span>{template.icon ?? "•"}</span>
            <span className="font-semibold app-title">{template.name}</span>
          </div>
          {template.description ? <p className="mt-2 text-sm app-muted">{template.description}</p> : null}
          <p className="mt-2 text-xs app-muted">{template.start_url}</p>
          <div className="mt-3 flex gap-2">
            <Button type="button" variant="outline" size="sm" onClick={() => onSelect?.(template)}>
              Edit
            </Button>
            {template.is_builtin ? (
              <Button type="button" variant="secondary" size="sm" onClick={() => onClone?.(template.id)}>
                Duplicate
              </Button>
            ) : null}
          </div>
        </div>
      ))}
    </div>
  )
}
