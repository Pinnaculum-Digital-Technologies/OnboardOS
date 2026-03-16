import { createFileRoute } from "@tanstack/react-router"
import { useMemo, useState } from "react"

import type { ServiceTemplateInput } from "@/api/types"
import { ServiceTemplateEditor } from "@/components/services/ServiceTemplateEditor"
import { clearTemplateFormErrors, parseTemplateSubmissionError, validateTemplateInput } from "@/components/services/templateFormErrors"
import type { TemplateFormErrorState } from "@/components/services/templateFormErrors"
import { ServiceTemplateList } from "@/components/services/ServiceTemplateList"
import { Card, CardContent } from "@/components/ui/card"
import {
  useCloneServiceTemplate,
  useCreateServiceTemplate,
  useServiceTemplates,
  useUpdateServiceTemplate,
} from "@/hooks/useServiceTemplates"

export const Route = createFileRoute("/services")({
  component: ServicesPage,
})

function ServicesPage() {
  const templatesQuery = useServiceTemplates()
  const createTemplate = useCreateServiceTemplate()
  const updateTemplate = useUpdateServiceTemplate()
  const cloneTemplate = useCloneServiceTemplate()
  const [selectedTemplateId, setSelectedTemplateId] = useState<string | null>(null)
  const [submissionError, setSubmissionError] = useState<TemplateFormErrorState | null>(null)

  if (templatesQuery.isPending) {
    return (
      <Card>
        <CardContent className="p-6 app-muted">Loading services...</CardContent>
      </Card>
    )
  }

  if (templatesQuery.isError || !templatesQuery.data) {
    return (
      <Card>
        <CardContent className="p-6" style={{ color: "var(--tone-failed-text)" }}>
          Could not load services.
        </CardContent>
      </Card>
    )
  }

  const visibleTemplates = templatesQuery.data.filter((template) => !template.is_builtin)

  const selectedTemplate = useMemo(
    () => visibleTemplates.find((template) => template.id === selectedTemplateId) ?? null,
    [selectedTemplateId, visibleTemplates],
  )

  async function handleCreate(payload: ServiceTemplateInput) {
    const preflightError = validateTemplateInput(payload)
    if (preflightError) {
      setSubmissionError(preflightError)
      return
    }

    try {
      setSubmissionError(null)
      const created = await createTemplate.mutateAsync(payload)
      setSelectedTemplateId(created.id)
      setSubmissionError(null)
    } catch (error) {
      setSubmissionError(parseTemplateSubmissionError(error, payload))
    }
  }

  async function handleUpdate(templateId: string, payload: ServiceTemplateInput) {
    const preflightError = validateTemplateInput(payload)
    if (preflightError) {
      setSubmissionError(preflightError)
      return
    }

    try {
      setSubmissionError(null)
      const updated = await updateTemplate.mutateAsync({ templateId, payload })
      setSelectedTemplateId(updated.id)
      setSubmissionError(null)
    } catch (error) {
      setSubmissionError(parseTemplateSubmissionError(error, payload))
    }
  }

  async function handleClone(templateId: string) {
    const cloned = await cloneTemplate.mutateAsync(templateId)
    setSelectedTemplateId(cloned.id)
    setSubmissionError(null)
  }

  function handleClearErrors(controlIds: string[]) {
    setSubmissionError((current) => clearTemplateFormErrors(current, controlIds))
  }

  return (
    <div className="space-y-6">
      <section className="app-panel app-panel-elevated rounded-[1.2rem] p-6">
        <p className="app-eyebrow">Admin configuration</p>
        <h1 className="mt-2 text-3xl app-title">Services</h1>
        <p className="mt-2 text-sm leading-6 app-muted">
          Create and maintain the services Nova can authenticate and run for your team.
        </p>
      </section>

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
        <ServiceTemplateList
          templates={visibleTemplates}
          selectedTemplateId={selectedTemplateId}
          onSelect={(template) => {
            setSelectedTemplateId(template?.id ?? null)
            setSubmissionError(null)
          }}
          onClone={(templateId) => void handleClone(templateId)}
        />
        <ServiceTemplateEditor
          selectedTemplate={selectedTemplate}
          onCreate={handleCreate}
          onUpdate={handleUpdate}
          onClone={handleClone}
          submissionError={submissionError}
          onClearErrors={handleClearErrors}
        />
      </div>
    </div>
  )
}
