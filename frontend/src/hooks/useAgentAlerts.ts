import { useEffect, useRef } from "react"
import { toast } from "sonner"

import type { AgentStatus } from "@/api/types"

const STALL_THRESHOLD_MS = 45_000
const BOOTSTRAP_ERROR_PATTERN = /(bootstrap|browser startup|browser bootstrap|nova act)/i

export function useAgentAlerts(agents: AgentStatus[]) {
  const deliveredAlertsRef = useRef<Set<string>>(new Set())

  useEffect(() => {
    for (const agent of agents) {
      const updatedAt = new Date(agent.updated_at).getTime()
      const currentStep = agent.current_step ?? "Current stage unavailable"

      if (agent.status === "running" && Number.isFinite(updatedAt) && Date.now() - updatedAt > STALL_THRESHOLD_MS) {
        const alertKey = `${agent.id}:stall:${agent.updated_at}`
        if (!deliveredAlertsRef.current.has(alertKey)) {
          deliveredAlertsRef.current.add(alertKey)
          toast(`${agent.name} is taking longer than expected`, {
            description: `Current stage: ${currentStep}`,
          })
        }
      }

      if (agent.status === "failed" && agent.error) {
        const alertKey = `${agent.id}:failed:${agent.updated_at}:${agent.error}`
        if (!deliveredAlertsRef.current.has(alertKey)) {
          deliveredAlertsRef.current.add(alertKey)
          if (BOOTSTRAP_ERROR_PATTERN.test(agent.error)) {
            toast.error(`${agent.name} could not start Nova Act`, {
              description: agent.error,
            })
          } else {
            toast.error(`${agent.name} failed`, {
              description: agent.error,
            })
          }
        }
      }
    }
  }, [agents])
}
