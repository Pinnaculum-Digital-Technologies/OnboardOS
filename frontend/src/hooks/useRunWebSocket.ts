import { useEffect, useRef } from "react"
import { useQueryClient } from "@tanstack/react-query"

const INVALIDATING_EVENTS = new Set([
  "run_created",
  "run_status",
  "agent_update",
  "blocker_created",
  "blocker_resolved",
  "audit_log",
  "snapshot",
])

export function useRunWebSocket(runId: string) {
  const queryClient = useQueryClient()
  const socketRef = useRef<WebSocket | null>(null)
  const heartbeatRef = useRef<number | null>(null)

  useEffect(() => {
    if (!runId) {
      return
    }

    let disposed = false
    let connectTimer = 0
    const defaultBase = `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}`
    const base = import.meta.env.VITE_WS_URL || defaultBase

    connectTimer = window.setTimeout(() => {
      if (disposed) {
        return
      }

      const socket = new WebSocket(`${base}/ws/runs/${runId}`)
      socketRef.current = socket

      socket.onopen = () => {
        heartbeatRef.current = window.setInterval(() => {
          if (socket.readyState === WebSocket.OPEN) {
            socket.send("ping")
          }
        }, 25000)
      }

      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data) as { event?: string; type?: string }
          const eventName = message.event ?? message.type
          if (!eventName || !INVALIDATING_EVENTS.has(eventName)) {
            return
          }
        } catch {
          return
        }

        void queryClient.invalidateQueries({ queryKey: ["runs", runId] })
        void queryClient.invalidateQueries({ queryKey: ["runs", "list"] })
      }
    }, 0)

    return () => {
      disposed = true
      window.clearTimeout(connectTimer)
      if (heartbeatRef.current != null) {
        window.clearInterval(heartbeatRef.current)
        heartbeatRef.current = null
      }
      socketRef.current?.close()
      socketRef.current = null
    }
  }, [queryClient, runId])
}
