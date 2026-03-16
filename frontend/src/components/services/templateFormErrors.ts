import type { ServiceTemplateInput } from "@/api/types"

export interface TemplateFormErrorState {
  banner: string
  controlErrors: Record<string, string>
}

export function validateTemplateInput(payload: ServiceTemplateInput): TemplateFormErrorState | null {
  const controlErrors: Record<string, string> = {}

  if (!payload.name.trim()) {
    controlErrors["service-name"] = "Service name is required"
  }
  if (!payload.slug.trim()) {
    controlErrors["service-slug"] = "Slug is required"
  }
  if (!payload.start_url.trim()) {
    controlErrors["service-url"] = "Start URL is required"
  }

  const fieldKeyIndexes = buildFieldKeyIndexes(payload)
  const duplicateFieldIndexes = Array.from(fieldKeyIndexes.values()).filter((indexes) => indexes.length > 1)

  duplicateFieldIndexes.forEach((indexes) => {
    indexes.forEach((index) => {
      controlErrors[`field-${index}-key`] = "Duplicate template field key"
    })
  })

  payload.fields.forEach((field, index) => {
    if (!field.key.trim()) {
      controlErrors[`field-${index}-key`] = "Template field key cannot be blank"
    }
    if (!field.label.trim()) {
      controlErrors[`field-${index}-label`] = "Template field label cannot be blank"
    }
  })

  const knownFieldKeys = new Set(payload.fields.map((field) => field.key.trim()).filter(Boolean))
  payload.stages.forEach((stage, stageIndex) => {
    if (stage.type === "click_action" && !stage.target?.trim()) {
      controlErrors[`stage-${stageIndex}-target`] = "Action label or selector is required"
    }

    if (stage.type === "verify" && !stage.verification_rule?.trim()) {
      controlErrors[`stage-${stageIndex}-verification-rule`] = "Verification rule is required"
    }

    if (stage.type !== "fill_fields") {
      return
    }

    const mappings = Object.entries(stage.field_mappings ?? {})
    if (!mappings.length) {
      controlErrors[`stage-${stageIndex}-mapping-0-source`] = "Source field is required"
      controlErrors[`stage-${stageIndex}-mapping-0-destination`] = "Destination field is required"
      return
    }

    mappings.forEach(([source, destination], mappingIndex) => {
      if (!source.trim()) {
        controlErrors[`stage-${stageIndex}-mapping-${mappingIndex}-source`] = "Source field is required"
      }
      if (!destination.trim()) {
        controlErrors[`stage-${stageIndex}-mapping-${mappingIndex}-destination`] = "Destination field is required"
      }
      if (knownFieldKeys.size > 0 && source.trim() && !knownFieldKeys.has(source.trim())) {
        controlErrors[`stage-${stageIndex}-mapping-${mappingIndex}-source`] = `Unknown template field key: ${source}`
      }
    })
  })

  const banner = selectBanner(controlErrors)
  if (!banner) {
    return null
  }

  return { banner, controlErrors }
}

export function parseTemplateSubmissionError(error: unknown, payload: ServiceTemplateInput): TemplateFormErrorState {
  const banner = extractErrorDetail(error)
  const controlErrors: Record<string, string> = {}

  if (banner === "Duplicate template field key") {
    buildFieldKeyIndexes(payload).forEach((indexes) => {
      if (indexes.length < 2) {
        return
      }
      indexes.forEach((index) => {
        controlErrors[`field-${index}-key`] = banner
      })
    })
  }

  if (banner === "Template field key cannot be blank") {
    payload.fields.forEach((field, index) => {
      if (!field.key.trim()) {
        controlErrors[`field-${index}-key`] = banner
      }
    })
  }

  if (banner === "Template field label cannot be blank") {
    payload.fields.forEach((field, index) => {
      if (!field.label.trim()) {
        controlErrors[`field-${index}-label`] = banner
      }
    })
  }

  if (banner.startsWith("Unknown template field key: ")) {
    const unknownKey = banner.replace("Unknown template field key: ", "")
    payload.stages.forEach((stage, index) => {
      if (stage.type !== "fill_fields") {
        return
      }
      Object.keys(stage.field_mappings ?? {}).forEach((source, mappingIndex) => {
        if (source === unknownKey) {
          controlErrors[`stage-${index}-mapping-${mappingIndex}-source`] = banner
        }
      })
    })
  }

  if (banner === "Action label or selector is required") {
    payload.stages.forEach((stage, index) => {
      if (stage.type === "click_action" && !stage.target?.trim()) {
        controlErrors[`stage-${index}-target`] = banner
      }
    })
  }

  if (banner === "Verification rule is required") {
    payload.stages.forEach((stage, index) => {
      if (stage.type === "verify" && !stage.verification_rule?.trim()) {
        controlErrors[`stage-${index}-verification-rule`] = banner
      }
    })
  }

  if (banner === "Source field is required" || banner === "Destination field is required") {
    payload.stages.forEach((stage, index) => {
      if (stage.type !== "fill_fields") {
        return
      }

      const mappings = Object.entries(stage.field_mappings ?? {})
      if (!mappings.length) {
        controlErrors[`stage-${index}-mapping-0-${banner === "Source field is required" ? "source" : "destination"}`] =
          banner
        return
      }

      mappings.forEach(([source, destination], mappingIndex) => {
        if (banner === "Source field is required" && !source.trim()) {
          controlErrors[`stage-${index}-mapping-${mappingIndex}-source`] = banner
        }
        if (banner === "Destination field is required" && !destination.trim()) {
          controlErrors[`stage-${index}-mapping-${mappingIndex}-destination`] = banner
        }
      })
    })
  }

  return { banner, controlErrors }
}

export function clearTemplateFormErrors(
  state: TemplateFormErrorState | null,
  controlIds: string[],
): TemplateFormErrorState | null {
  if (!state) {
    return null
  }

  const nextControlErrors = { ...state.controlErrors }
  controlIds.forEach((controlId) => {
    delete nextControlErrors[controlId]
  })

  if (!Object.keys(nextControlErrors).length) {
    return null
  }

  return {
    ...state,
    controlErrors: nextControlErrors,
  }
}

function extractErrorDetail(error: unknown): string {
  if (typeof error === "object" && error !== null) {
    const response = "response" in error ? error.response : undefined
    if (typeof response === "object" && response !== null && "data" in response) {
      const data = response.data
      if (typeof data === "object" && data !== null && "detail" in data && typeof data.detail === "string") {
        return data.detail
      }
    }
    if ("message" in error && typeof error.message === "string" && error.message) {
      return error.message
    }
  }

  return "Could not save service template"
}

function buildFieldKeyIndexes(payload: ServiceTemplateInput): Map<string, number[]> {
  const byKey = new Map<string, number[]>()

  payload.fields.forEach((field, index) => {
    const normalizedKey = field.key.trim()
    if (!normalizedKey) {
      return
    }
    byKey.set(normalizedKey, [...(byKey.get(normalizedKey) ?? []), index])
  })

  return byKey
}

function selectBanner(controlErrors: Record<string, string>): string | null {
  if (
    controlErrors["service-name"] ||
    controlErrors["service-slug"] ||
    controlErrors["service-url"]
  ) {
    return "Complete the required service details"
  }

  const firstError = Object.values(controlErrors)[0]
  return firstError ?? null
}
