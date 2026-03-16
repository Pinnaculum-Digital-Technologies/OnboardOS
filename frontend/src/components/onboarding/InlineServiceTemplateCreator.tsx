import { useState } from "react"

import type { ServiceTemplate } from "@/api/types"
import { ServiceTemplateForm } from "@/components/services/ServiceTemplateForm"
import { clearTemplateFormErrors, parseTemplateSubmissionError, validateTemplateInput } from "@/components/services/templateFormErrors"
import type { TemplateFormErrorState } from "@/components/services/templateFormErrors"
import { Button } from "@/components/ui/button"
import { useCreateServiceTemplate } from "@/hooks/useServiceTemplates"

interface InlineServiceTemplateCreatorProps {
  onCreated: (template: ServiceTemplate) => void
  onCancel: () => void
}

export function InlineServiceTemplateCreator({ onCreated, onCancel }: InlineServiceTemplateCreatorProps) {
  const createTemplate = useCreateServiceTemplate()
  const [submissionError, setSubmissionError] = useState<TemplateFormErrorState | null>(null)

  async function handleCreate(payload: Parameters<typeof validateTemplateInput>[0]) {
    const preflightError = validateTemplateInput(payload)
    if (preflightError) {
      setSubmissionError(preflightError)
      return
    }

    try {
      setSubmissionError(null)
      const created = await createTemplate.mutateAsync(payload)
      setSubmissionError(null)
      onCreated(created)
    } catch (error) {
      setSubmissionError(parseTemplateSubmissionError(error, payload))
    }
  }

  return (
    <div className="app-panel space-y-4 rounded-[1rem] p-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="app-eyebrow">Save and use this service</p>
          <h3 className="mt-2 text-lg app-title">Create custom service for this run</h3>
          <p className="mt-1 text-sm app-muted">Save it here and use it immediately in this onboarding run.</p>
        </div>
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel custom service
        </Button>
      </div>
      <ServiceTemplateForm
        submissionError={submissionError}
        onClearErrors={(controlIds) => setSubmissionError((current) => clearTemplateFormErrors(current, controlIds))}
        onSubmit={handleCreate}
      />
    </div>
  )
}
