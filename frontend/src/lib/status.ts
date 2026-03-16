import type { CSSProperties } from "react"

import type { AgentStatus, AgentStatusValue, LogLevel, RunStatus, ToolId } from "@/api/types"

export type StatusValue = RunStatus | AgentStatusValue
export type TaskVisualState = "pending" | "running" | "waiting" | "complete" | "failed"

interface StatusMeta {
  badgeStyle: CSSProperties
  dotStyle: CSSProperties
  accentStyle: CSSProperties
  textStyle: CSSProperties
}

export interface TaskNode {
  id: string
  label: string
  state: TaskVisualState
  isCurrent: boolean
}

const STEP_CATALOG: Record<ToolId, string[]> = {
  gsuite: ["Starting", "Open admin console", "Create user", "Assign baseline permissions", "Verify account"],
  slack: ["Starting", "Open workspace admin", "Prepare invitation", "Supervisor approval required", "Assign channels", "Confirm invite"],
  github: ["Starting", "Open organization settings", "Invite member", "Assign teams", "Verify membership"],
}

function normalizeStep(value: string): string {
  return value.trim().toLowerCase().replace(/\s+/g, " ")
}

function tonePrefix(tone: TaskVisualState | "info" | "success" | "warn" | "error") {
  switch (tone) {
    case "running":
      return "tone-running"
    case "waiting":
      return "tone-waiting"
    case "complete":
    case "success":
      return "tone-complete"
    case "failed":
    case "error":
      return "tone-failed"
    case "warn":
      return "tone-waiting"
    case "info":
      return "tone-pending"
    case "pending":
    default:
      return "tone-pending"
  }
}

function toneMeta(tone: TaskVisualState | "info" | "success" | "warn" | "error") {
  const prefix = tonePrefix(tone)

  return {
    badgeStyle: {
      borderColor: `var(--${prefix}-border)`,
      background: `var(--${prefix}-bg)`,
      color: `var(--${prefix}-text)`,
    } satisfies CSSProperties,
    dotStyle: {
      background: `var(--${prefix}-fill)`,
      boxShadow: `0 0 0 6px var(--${prefix}-glow), 0 0 22px var(--${prefix}-halo)`,
    } satisfies CSSProperties,
    accentStyle: {
      background: `linear-gradient(90deg, transparent, var(--${prefix}-fill), transparent)`,
    } satisfies CSSProperties,
    textStyle: {
      color: `var(--${prefix}-text)`,
    } satisfies CSSProperties,
    surfaceStyle: {
      borderColor: `var(--${prefix}-border)`,
      background: `var(--${prefix}-surface)`,
      color: `var(--${prefix}-text)`,
    } satisfies CSSProperties,
    lineStyle: {
      background: `linear-gradient(180deg, var(--${prefix}-fill), transparent)`,
    } satisfies CSSProperties,
  }
}

export function getStatusMeta(status: StatusValue): StatusMeta {
  if (status === "running") {
    return toneMeta("running")
  }
  if (status === "blocked" || status === "complete_with_errors") {
    return toneMeta("waiting")
  }
  if (status === "complete") {
    return toneMeta("complete")
  }
  if (status === "failed") {
    return toneMeta("failed")
  }
  return toneMeta("pending")
}

export function getAgentActivityLabel(status: AgentStatusValue): string | null {
  if (status === "running") {
    return "Active now"
  }

  if (status === "blocked") {
    return "Nova needs review"
  }

  if (status === "failed") {
    return "Nova could not continue"
  }

  return null
}

export function getTaskStateMeta(state: TaskVisualState) {
  return toneMeta(state)
}

export function getLogLevelMeta(level: LogLevel) {
  return toneMeta(level)
}

export function buildAgentTaskRail(agent: AgentStatus): TaskNode[] {
  const steps = [...(STEP_CATALOG[agent.tool as ToolId] ?? [])]
  const dynamicSteps = [...agent.completed_steps, agent.current_step].filter((value): value is string => Boolean(value))
  const currentStepKey = normalizeStep(agent.current_step ?? "")
  const completed = new Set(agent.completed_steps.map((step) => normalizeStep(step)))

  for (const step of dynamicSteps) {
    if (!steps.some((candidate) => normalizeStep(candidate) === normalizeStep(step))) {
      steps.push(step)
    }
  }

  const initialStates = steps.map((step) => {
    const stepKey = normalizeStep(step)
    let state: TaskVisualState = "pending"

    if (completed.has(stepKey)) {
      state = "complete"
    } else if (currentStepKey && stepKey === currentStepKey) {
      if (agent.status === "failed") {
        state = "failed"
      } else if (agent.status === "blocked") {
        state = "waiting"
      } else if (agent.status === "running") {
        state = "running"
      } else if (agent.status === "complete") {
        state = "complete"
      }
    }

    return {
      id: `${agent.id}-${stepKey}`,
      label: step,
      state,
      isCurrent: stepKey === currentStepKey,
    }
  })

  const currentIndex = initialStates.findIndex((step) => step.isCurrent)
  const furthestCompleteIndex = initialStates.reduce((highest, step, index) => {
    return step.state === "complete" ? Math.max(highest, index) : highest
  }, -1)

  let furthestResolvedIndex = furthestCompleteIndex
  if (agent.status === "complete") {
    furthestResolvedIndex = initialStates.length - 1
  } else if (currentIndex >= 0) {
    furthestResolvedIndex = Math.max(
      furthestResolvedIndex,
      currentIndex - (agent.status === "running" || agent.status === "blocked" || agent.status === "failed" ? 1 : 0),
    )
  }

  return initialStates.map((step, index) => {
    if (step.state === "pending" && index <= furthestResolvedIndex) {
      return {
        ...step,
        state: "complete",
      }
    }

    return step
  })
}
