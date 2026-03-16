import { useEffect, useState } from "react"

import type { ServiceTemplate, ServiceTemplateInput, TemplateField, TemplateStage, TemplateStageType } from "@/api/types"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import type { TemplateFormErrorState } from "@/components/services/templateFormErrors"

interface ServiceTemplateFormProps {
  template?: ServiceTemplate | null
  onSubmit: (payload: ServiceTemplateInput) => Promise<void> | void
  submissionError?: TemplateFormErrorState | null
  onClearErrors?: (controlIds: string[]) => void
}

const emptyTemplate: ServiceTemplateInput = {
  name: "",
  slug: "",
  description: "",
  icon: "",
  start_url: "",
  fields: [],
  stages: [{ order: 1, type: "open_page", title: "Open admin page", instructions: null, target: null, field_mappings: {}, requires_approval: false, verification_rule: null, continue_on_failure: false, status: "pending" }],
}

const stageTypeOptions: Array<{ label: string; value: TemplateStageType }> = [
  { label: "Open page", value: "open_page" },
  { label: "Fill fields", value: "fill_fields" },
  { label: "Click action", value: "click_action" },
  { label: "Approval", value: "approval" },
  { label: "Verify", value: "verify" },
]

const fieldSourceTypeOptions: Array<{ label: string; value: TemplateField["source_type"] }> = [
  { label: "Employee record", value: "employee" },
  { label: "Admin input", value: "admin_input" },
  { label: "Constant", value: "constant" },
]

function createEmptyField(index: number): TemplateField {
  return {
    key: "",
    label: `Field ${index}`,
    source_type: "employee",
    source_key: null,
    required: false,
    default_value: null,
  }
}

function createEmptyStage(order: number): TemplateStage {
  return {
    order,
    type: "open_page",
    title: `Stage ${order}`,
    instructions: null,
    target: null,
    field_mappings: {},
    requires_approval: false,
    verification_rule: null,
    continue_on_failure: false,
    status: "pending",
  }
}

function normalizeStages(stages: TemplateStage[]): TemplateStage[] {
  return stages.map((stage, index) => ({
    ...stage,
    order: index + 1,
  }))
}

function getPrimaryStageMapping(stage: TemplateStage): { source: string; destination: string } {
  const entries = Object.entries(stage.field_mappings ?? {})
  if (!entries.length) {
    return { source: "", destination: "" }
  }
  const [source, destination] = entries[0]
  return { source, destination }
}

function buildFieldMappings(mappings: Array<{ source: string; destination: string }>): Record<string, string> {
  return Object.fromEntries(
    mappings
      .map(({ source, destination }) => ({
        source: source.trim(),
        destination: destination.trim(),
      }))
      .filter(({ source, destination }) => source && destination)
      .map(({ source, destination }) => [source, destination]),
  )
}

function buildStageFieldMappings(mapping: { source: string; destination: string }): Record<string, string> {
  const source = mapping.source.trim()
  const destination = mapping.destination.trim()

  if (!source && !destination) {
    return {}
  }

  return {
    [source]: destination,
  }
}

function getStageTargetLabel(stage: TemplateStage): string {
  switch (stage.type) {
    case "fill_fields":
      return "Form or section"
    case "click_action":
      return "Action label or selector"
    case "approval":
      return "Approval subject"
    case "verify":
      return "Evidence target"
    case "open_page":
    default:
      return "Open page target"
  }
}

function getStageTargetHelper(stage: TemplateStage): string | null {
  switch (stage.type) {
    case "fill_fields":
      return "Use this to describe the form section where the value should be entered."
    case "click_action":
      return "Use the visible button text or a short selector hint."
    case "verify":
      return "Describe the page area or artifact the runner should confirm."
    default:
      return null
  }
}

export function ServiceTemplateForm({ template, onSubmit, submissionError = null, onClearErrors }: ServiceTemplateFormProps) {
  const [values, setValues] = useState<ServiceTemplateInput>(emptyTemplate)
  const [stageMappingDrafts, setStageMappingDrafts] = useState<Array<{ source: string; destination: string }>>(
    emptyTemplate.stages.map(getPrimaryStageMapping),
  )

  useEffect(() => {
    if (template) {
      const stages = template.stages.length ? normalizeStages(template.stages) : emptyTemplate.stages
      setValues({
        name: template.name,
        slug: template.slug,
        description: template.description ?? "",
        icon: template.icon ?? "",
        start_url: template.start_url,
        fields: template.fields,
        stages,
      })
      setStageMappingDrafts(stages.map(getPrimaryStageMapping))
      return
    }
    setValues(emptyTemplate)
    setStageMappingDrafts(emptyTemplate.stages.map(getPrimaryStageMapping))
  }, [template])

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await onSubmit({
      ...values,
      description: values.description || null,
      icon: values.icon || null,
      fields: values.fields
        .map((field) => ({
          ...field,
          key: field.key.trim(),
          label: field.label.trim(),
          source_key: field.source_key?.trim() ? field.source_key.trim() : null,
          default_value: field.default_value?.trim() ? field.default_value.trim() : null,
        }))
        .filter((field) => field.key && field.label),
      stages: normalizeStages(values.stages).map((stage) => ({
        ...stage,
        instructions: stage.instructions || null,
        target: stage.target || null,
        field_mappings:
          stage.type === "fill_fields"
            ? buildStageFieldMappings(stageMappingDrafts[stage.order - 1] ?? getPrimaryStageMapping(stage))
            : buildFieldMappings(Object.entries(stage.field_mappings ?? {}).map(([source, destination]) => ({ source, destination }))),
        verification_rule: stage.type === "verify" ? stage.verification_rule || null : null,
        requires_approval: stage.type === "approval",
      })),
    })
  }

  function updateStage(index: number, patch: Partial<TemplateStage>) {
    setValues((current) => ({
      ...current,
      stages: current.stages.map((stage, stageIndex) => (stageIndex === index ? { ...stage, ...patch } : stage)),
    }))
  }

  function clearErrorsFor(...controlIds: string[]) {
    if (!controlIds.length) {
      return
    }
    onClearErrors?.(controlIds)
  }

  function getControlError(controlId: string): string | null {
    return submissionError?.controlErrors[controlId] ?? null
  }

  function updateField(index: number, patch: Partial<TemplateField>) {
    setValues((current) => ({
      ...current,
      fields: current.fields.map((field, fieldIndex) => (fieldIndex === index ? { ...field, ...patch } : field)),
    }))
  }

  function addField() {
    setValues((current) => ({
      ...current,
      fields: [...current.fields, createEmptyField(current.fields.length + 1)],
    }))
  }

  function removeField(index: number) {
    setValues((current) => ({
      ...current,
      fields: current.fields.filter((_, fieldIndex) => fieldIndex !== index),
    }))
  }

  function updateStageFieldMapping(index: number, mappingIndex: number, key: "source" | "destination", value: string) {
    const mappings = [stageMappingDrafts[index] ?? getPrimaryStageMapping(values.stages[index])]
    const nextMappings = mappings.map((mapping, currentIndex) =>
      currentIndex === mappingIndex ? { ...mapping, [key]: value } : mapping,
    )

    setStageMappingDrafts((current) => current.map((mapping, currentIndex) => (currentIndex === index ? nextMappings[0] : mapping)))
    updateStage(index, { field_mappings: buildFieldMappings(nextMappings) })
  }

  function addStage() {
    setValues((current) => ({
      ...current,
      stages: [...current.stages, createEmptyStage(current.stages.length + 1)],
    }))
    setStageMappingDrafts((current) => [...current, { source: "", destination: "" }])
  }

  function removeStage(index: number) {
    setValues((current) => ({
      ...current,
      stages: normalizeStages(current.stages.filter((_, stageIndex) => stageIndex !== index)),
    }))
    setStageMappingDrafts((current) => current.filter((_, stageIndex) => stageIndex !== index))
  }

  function moveStage(index: number, direction: -1 | 1) {
    setValues((current) => {
      const nextIndex = index + direction
      if (nextIndex < 0 || nextIndex >= current.stages.length) {
        return current
      }
      const stages = [...current.stages]
      const [stage] = stages.splice(index, 1)
      stages.splice(nextIndex, 0, stage)
      return {
        ...current,
        stages: normalizeStages(stages),
      }
    })
    setStageMappingDrafts((current) => {
      const nextIndex = index + direction
      if (nextIndex < 0 || nextIndex >= current.length) {
        return current
      }
      const drafts = [...current]
      const [draft] = drafts.splice(index, 1)
      drafts.splice(nextIndex, 0, draft)
      return drafts
    })
  }

  return (
    <form className="app-panel-soft space-y-4 rounded-[1rem] p-4" onSubmit={handleSubmit}>
      <p className="font-semibold app-title">{template ? "Edit service" : "Create service"}</p>
      {submissionError ? (
        <div className="rounded-xl border border-[hsl(var(--destructive))] bg-[hsl(var(--destructive))]/10 px-3 py-2 text-sm text-[hsl(var(--destructive))]" role="alert">
          {submissionError.banner}
        </div>
      ) : null}
      <div className="space-y-2">
        <Label htmlFor="service-name">Service name</Label>
        <Input
          id="service-name"
          value={values.name}
          aria-invalid={Boolean(getControlError("service-name"))}
          onChange={(event) => {
            clearErrorsFor("service-name")
            setValues({ ...values, name: event.target.value })
          }}
        />
        {getControlError("service-name") ? (
          <p className="text-sm text-[hsl(var(--destructive))]">{getControlError("service-name")}</p>
        ) : null}
      </div>
      <div className="space-y-2">
        <Label htmlFor="service-slug">Slug</Label>
        <Input
          id="service-slug"
          value={values.slug}
          aria-invalid={Boolean(getControlError("service-slug"))}
          onChange={(event) => {
            clearErrorsFor("service-slug")
            setValues({ ...values, slug: event.target.value })
          }}
        />
        {getControlError("service-slug") ? (
          <p className="text-sm text-[hsl(var(--destructive))]">{getControlError("service-slug")}</p>
        ) : null}
      </div>
      <div className="space-y-2">
        <Label htmlFor="service-url">Start URL</Label>
        <Input
          id="service-url"
          value={values.start_url}
          aria-invalid={Boolean(getControlError("service-url"))}
          onChange={(event) => {
            clearErrorsFor("service-url")
            setValues({ ...values, start_url: event.target.value })
          }}
        />
        {getControlError("service-url") ? (
          <p className="text-sm text-[hsl(var(--destructive))]">{getControlError("service-url")}</p>
        ) : null}
      </div>
      <div className="space-y-2">
        <Label htmlFor="service-description">Description</Label>
        <textarea
          id="service-description"
          className="min-h-24 w-full rounded-xl border border-[hsl(var(--input))] bg-[hsl(var(--surface-soft))] px-3 py-2 text-sm text-[hsl(var(--foreground))] outline-none transition focus-visible:border-[hsl(var(--ring))] focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))]/20"
          value={values.description ?? ""}
          onChange={(event) => setValues({ ...values, description: event.target.value })}
        />
      </div>
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-3">
          <p className="font-semibold app-title">Template fields</p>
          <Button type="button" variant="outline" size="sm" onClick={addField}>
            Add field
          </Button>
        </div>
        {values.fields.length ? (
          <div className="space-y-4">
            {values.fields.map((field, index) => (
              <div key={`field-${index}`} className="app-panel rounded-[1rem] p-4">
                <div className="mb-4 flex items-center justify-between gap-2">
                  <p className="font-semibold app-title">Field {index + 1}</p>
                  <Button
                    type="button"
                    variant="destructive"
                    size="sm"
                    onClick={() => removeField(index)}
                    aria-label={`Remove field ${index + 1}`}
                  >
                    Remove
                  </Button>
                </div>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor={`field-${index}-label`}>Field {index + 1} label</Label>
                    <Input
                      id={`field-${index}-label`}
                      value={field.label}
                      aria-invalid={Boolean(getControlError(`field-${index}-label`))}
                      onChange={(event) => {
                        clearErrorsFor(`field-${index}-label`)
                        updateField(index, { label: event.target.value })
                      }}
                    />
                    {getControlError(`field-${index}-label`) ? (
                      <p className="text-sm text-[hsl(var(--destructive))]">{getControlError(`field-${index}-label`)}</p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor={`field-${index}-key`}>Field {index + 1} key</Label>
                    <Input
                      id={`field-${index}-key`}
                      value={field.key}
                      aria-invalid={Boolean(getControlError(`field-${index}-key`))}
                      onChange={(event) => {
                        clearErrorsFor(`field-${index}-key`)
                        updateField(index, { key: event.target.value })
                      }}
                    />
                    {getControlError(`field-${index}-key`) ? (
                      <p className="text-sm text-[hsl(var(--destructive))]">{getControlError(`field-${index}-key`)}</p>
                    ) : null}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor={`field-${index}-source-type`}>Field {index + 1} source type</Label>
                    <select
                      id={`field-${index}-source-type`}
                      className="flex h-11 w-full rounded-xl border border-[hsl(var(--input))] bg-[hsl(var(--surface-soft))] px-3 py-2 text-sm text-[hsl(var(--foreground))] outline-none transition focus-visible:border-[hsl(var(--ring))] focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))]/20"
                      value={field.source_type}
                      onChange={(event) => updateField(index, { source_type: event.target.value as TemplateField["source_type"] })}
                    >
                      {fieldSourceTypeOptions.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor={`field-${index}-source-key`}>Field {index + 1} source key</Label>
                    <Input
                      id={`field-${index}-source-key`}
                      value={field.source_key ?? ""}
                      onChange={(event) => updateField(index, { source_key: event.target.value })}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm app-muted">Define reusable inputs for stages like email, team, or manager.</p>
        )}
      </div>
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-3">
          <p className="font-semibold app-title">Stages</p>
          <Button type="button" variant="outline" size="sm" onClick={addStage}>
            Add stage
          </Button>
        </div>
        <div className="space-y-4">
          {values.stages.map((stage, index) => (
            <div key={`${stage.order}-${index}`} className="app-panel rounded-[1rem] p-4">
              <div className="mb-4 flex items-center justify-between gap-2">
                <p className="font-semibold app-title">Stage {index + 1}</p>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => moveStage(index, -1)}
                    disabled={index === 0}
                    aria-label={`Move stage ${index + 1} up`}
                  >
                    Up
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => moveStage(index, 1)}
                    disabled={index === values.stages.length - 1}
                    aria-label={`Move stage ${index + 1} down`}
                  >
                    Down
                  </Button>
                  <Button
                    type="button"
                    variant="destructive"
                    size="sm"
                    onClick={() => removeStage(index)}
                    disabled={values.stages.length === 1}
                    aria-label={`Remove stage ${index + 1}`}
                  >
                    Remove
                  </Button>
                </div>
              </div>
              <div className="grid gap-4">
                <div className="space-y-2">
                  <Label htmlFor={`stage-${index}-title`}>Stage {index + 1} title</Label>
                  <Input
                    id={`stage-${index}-title`}
                    value={stage.title}
                    onChange={(event) => updateStage(index, { title: event.target.value })}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor={`stage-${index}-type`}>Stage {index + 1} type</Label>
                  <select
                    id={`stage-${index}-type`}
                    className="flex h-11 w-full rounded-xl border border-[hsl(var(--input))] bg-[hsl(var(--surface-soft))] px-3 py-2 text-sm text-[hsl(var(--foreground))] outline-none transition focus-visible:border-[hsl(var(--ring))] focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))]/20"
                    value={stage.type}
                    onChange={(event) =>
                      updateStage(index, {
                        type: event.target.value as TemplateStageType,
                        field_mappings: event.target.value === "fill_fields" ? stage.field_mappings : {},
                        verification_rule: event.target.value === "verify" ? stage.verification_rule : null,
                      })
                    }
                  >
                    {stageTypeOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor={`stage-${index}-target`}>{getStageTargetLabel(stage)}</Label>
                  <Input
                    id={`stage-${index}-target`}
                    value={stage.target ?? ""}
                    aria-invalid={Boolean(getControlError(`stage-${index}-target`))}
                    onChange={(event) => {
                      clearErrorsFor(`stage-${index}-target`)
                      updateStage(index, { target: event.target.value })
                    }}
                  />
                  {getStageTargetHelper(stage) ? (
                    <p className="text-xs app-muted">{getStageTargetHelper(stage)}</p>
                  ) : null}
                  {getControlError(`stage-${index}-target`) ? (
                    <p className="text-sm text-[hsl(var(--destructive))]">{getControlError(`stage-${index}-target`)}</p>
                  ) : null}
                </div>
                {stage.type === "fill_fields" ? (
                  <div className="space-y-3">
                    {[(stageMappingDrafts[index] ?? getPrimaryStageMapping(stage))].map((mapping, mappingIndex) => (
                      <div key={`stage-${index}-mapping-${mappingIndex}`} className="grid gap-4 md:grid-cols-2">
                        <div className="space-y-2">
                          <Label htmlFor={`stage-${index}-mapping-${mappingIndex}-source`}>Stage {index + 1} source field</Label>
                          <Input
                            id={`stage-${index}-mapping-${mappingIndex}-source`}
                            list="template-field-options"
                            value={mapping.source}
                            aria-invalid={Boolean(getControlError(`stage-${index}-mapping-${mappingIndex}-source`))}
                            onChange={(event) => {
                              clearErrorsFor(`stage-${index}-mapping-${mappingIndex}-source`)
                              updateStageFieldMapping(index, mappingIndex, "source", event.target.value)
                            }}
                          />
                          {getControlError(`stage-${index}-mapping-${mappingIndex}-source`) ? (
                            <p className="text-sm text-[hsl(var(--destructive))]">{getControlError(`stage-${index}-mapping-${mappingIndex}-source`)}</p>
                          ) : null}
                        </div>
                        <div className="space-y-2">
                          <Label htmlFor={`stage-${index}-mapping-${mappingIndex}-destination`}>Stage {index + 1} destination field</Label>
                          <Input
                            id={`stage-${index}-mapping-${mappingIndex}-destination`}
                            value={mapping.destination}
                            aria-invalid={Boolean(getControlError(`stage-${index}-mapping-${mappingIndex}-destination`))}
                            onChange={(event) => {
                              clearErrorsFor(`stage-${index}-mapping-${mappingIndex}-destination`)
                              updateStageFieldMapping(index, mappingIndex, "destination", event.target.value)
                            }}
                          />
                          {getControlError(`stage-${index}-mapping-${mappingIndex}-destination`) ? (
                            <p className="text-sm text-[hsl(var(--destructive))]">
                              {getControlError(`stage-${index}-mapping-${mappingIndex}-destination`)}
                            </p>
                          ) : null}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : null}
                <div className="space-y-2">
                  <Label htmlFor={`stage-${index}-instructions`}>Stage {index + 1} instructions</Label>
                  <textarea
                    id={`stage-${index}-instructions`}
                    className="min-h-20 w-full rounded-xl border border-[hsl(var(--input))] bg-[hsl(var(--surface-soft))] px-3 py-2 text-sm text-[hsl(var(--foreground))] outline-none transition focus-visible:border-[hsl(var(--ring))] focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))]/20"
                    value={stage.instructions ?? ""}
                    onChange={(event) => updateStage(index, { instructions: event.target.value })}
                  />
                </div>
                {stage.type === "verify" ? (
                  <div className="space-y-2">
                    <Label htmlFor={`stage-${index}-verification-rule`}>Stage {index + 1} verification rule</Label>
                    <Input
                      id={`stage-${index}-verification-rule`}
                      value={stage.verification_rule ?? ""}
                      aria-invalid={Boolean(getControlError(`stage-${index}-verification-rule`))}
                      onChange={(event) => {
                        clearErrorsFor(`stage-${index}-verification-rule`)
                        updateStage(index, { verification_rule: event.target.value })
                      }}
                    />
                    {getControlError(`stage-${index}-verification-rule`) ? (
                      <p className="text-sm text-[hsl(var(--destructive))]">{getControlError(`stage-${index}-verification-rule`)}</p>
                    ) : null}
                  </div>
                ) : null}
              </div>
            </div>
          ))}
        </div>
      </div>
      <datalist id="template-field-options">
        {values.fields.map((field, index) => (
          <option key={`${field.key || field.label}-${index}`} value={field.key}>
            {field.label} ({field.key})
          </option>
        ))}
      </datalist>
      <Button type="submit">Save service</Button>
    </form>
  )
}
