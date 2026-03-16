import type { ServiceTemplate, ServiceTemplateInput } from "@/api/types"
import { Button } from "@/components/ui/button"
import { ServiceTemplateForm } from "@/components/services/ServiceTemplateForm"
import type { TemplateFormErrorState } from "@/components/services/templateFormErrors"

interface ServiceTemplateEditorProps {
  selectedTemplate: ServiceTemplate | null
  onCreate: (payload: ServiceTemplateInput) => Promise<void> | void
  onUpdate: (templateId: string, payload: ServiceTemplateInput) => Promise<void> | void
  onClone?: (templateId: string) => Promise<void> | void
  submissionError?: TemplateFormErrorState | null
  onClearErrors?: (controlIds: string[]) => void
}

export function ServiceTemplateEditor({ selectedTemplate, onCreate, onUpdate, onClone, submissionError, onClearErrors }: ServiceTemplateEditorProps) {
  if (selectedTemplate?.is_builtin) {
    return (
      <div className="app-panel-soft space-y-4 rounded-[1rem] p-4">
        <p className="font-semibold app-title">Read-only service</p>
        <p className="text-sm app-muted">
          This service is read-only. Duplicate it if you need a custom version for your team.
        </p>
        {onClone ? (
          <Button type="button" variant="outline" onClick={() => void onClone(selectedTemplate.id)}>
            Duplicate service
          </Button>
        ) : null}
      </div>
    )
  }

  return (
    <ServiceTemplateForm
      {...(submissionError !== undefined ? { submissionError } : {})}
      {...(onClearErrors ? { onClearErrors } : {})}
      template={selectedTemplate}
      onSubmit={(payload) => {
        if (selectedTemplate) {
          return onUpdate(selectedTemplate.id, payload)
        }
        return onCreate(payload)
      }}
    />
  )
}
