import type { Role, ToolId } from "@/api/types"

export const toolCatalog: Record<ToolId, { label: string; hint: string }> = {
  gsuite: { label: "Google Workspace", hint: "Email, calendar, docs" },
  slack: { label: "Slack", hint: "Workspace invite and channels" },
  github: { label: "GitHub", hint: "Org access and team membership" },
}

export const roleDefaults: Record<Role, ToolId[]> = {
  software_engineer: ["gsuite", "slack", "github"],
  designer: ["gsuite", "slack"],
  sales: ["gsuite", "slack"],
  manager: ["gsuite", "slack", "github"],
}

export function planTools(role: Role, requested: ToolId[]): ToolId[] {
  const selected = Array.from(new Set(requested))
  if (selected.length > 0) {
    return selected
  }
  return roleDefaults[role]
}
