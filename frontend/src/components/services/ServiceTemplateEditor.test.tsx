import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import type { ServiceTemplate } from "@/api/types"
import { ServiceTemplateEditor } from "@/components/services/ServiceTemplateEditor"

const customTemplate: ServiceTemplate = {
  id: "custom-notion",
  name: "Notion",
  slug: "notion",
  description: "Workspace access",
  icon: "⚪",
  start_url: "https://notion.so",
  is_builtin: false,
  is_editable: true,
  status: "active",
  created_at: "2026-03-11T00:00:00Z",
  updated_at: "2026-03-11T00:00:00Z",
  fields: [],
  stages: [],
}

describe("ServiceTemplateEditor", () => {
  it("creates a new custom service when no selection is active", async () => {
    const onCreate = vi.fn().mockResolvedValue(undefined)
    const onUpdate = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateEditor selectedTemplate={null} onCreate={onCreate} onUpdate={onUpdate} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Notion" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "notion" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://notion.so" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onCreate).toHaveBeenCalledOnce()
      expect(onUpdate).not.toHaveBeenCalled()
    })
  })

  it("updates the selected custom service", async () => {
    const onCreate = vi.fn().mockResolvedValue(undefined)
    const onUpdate = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateEditor selectedTemplate={customTemplate} onCreate={onCreate} onUpdate={onUpdate} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Notion Workspace" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onUpdate).toHaveBeenCalledWith(
        "custom-notion",
        expect.objectContaining({ name: "Notion Workspace" }),
      )
      expect(onCreate).not.toHaveBeenCalled()
    })
  })
})
