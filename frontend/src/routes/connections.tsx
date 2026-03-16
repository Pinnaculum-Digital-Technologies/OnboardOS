import { createFileRoute } from "@tanstack/react-router"
import { useEffect, useState } from "react"

import type { ConnectionAuthSession, ServiceConnection } from "@/api/types"
import { ServiceConnectionList } from "@/components/connections/ServiceConnectionList"
import { ServiceConnectionSetup } from "@/components/connections/ServiceConnectionSetup"
import { Card, CardContent } from "@/components/ui/card"
import {
  useCompleteServiceConnectionAuth,
  useCreateServiceConnection,
  useDeleteServiceConnection,
  useServiceConnections,
  useStartServiceConnectionAuth,
} from "@/hooks/useServiceConnections"

export const Route = createFileRoute("/connections")({
  component: ConnectionsPage,
})

function ConnectionsPage() {
  const connectionsQuery = useServiceConnections()
  const createConnection = useCreateServiceConnection()
  const startAuth = useStartServiceConnectionAuth()
  const completeAuth = useCompleteServiceConnectionAuth()
  const deleteConnection = useDeleteServiceConnection()
  const [selectedConnectionId, setSelectedConnectionId] = useState<string | null>(null)
  const [localConnections, setLocalConnections] = useState<ServiceConnection[]>([])
  const [authSessionsByServiceId, setAuthSessionsByServiceId] = useState<Record<string, ConnectionAuthSession>>({})

  useEffect(() => {
    const nextConnections = connectionsQuery.data ?? []
    setLocalConnections(nextConnections)
    setSelectedConnectionId((current) => {
      if (current && nextConnections.some((connection) => connection.id === current)) {
        return current
      }
      return nextConnections[0]?.id ?? null
    })
  }, [connectionsQuery.data])

  const connections = localConnections
  const activeConnection = connections.find((connection) => connection.id === selectedConnectionId) ?? null
  const activeAuthSession = activeConnection ? authSessionsByServiceId[activeConnection.id] ?? null : null
  const readyCount = connections.filter((connection) => connection.status === "ready").length
  const needsAttentionCount = connections.filter((connection) =>
    connection.status === "reauth_required" || connection.status === "failed",
  ).length

  if (connectionsQuery.isPending) {
    return (
      <Card>
        <CardContent className="p-6 app-muted">Loading connected services...</CardContent>
      </Card>
    )
  }

  if (connectionsQuery.isError) {
    return (
      <Card>
        <CardContent className="p-6">
          <p className="text-sm" style={{ color: "var(--tone-failed-text)" }}>
            Could not load connected services right now.
          </p>
        </CardContent>
      </Card>
    )
  }

  async function handleCreate(payload: { name: string; base_url: string; instruction_prompt: string }) {
    const created = await createConnection.mutateAsync(payload)
    setLocalConnections((current) => upsertConnection(current, created))
    setSelectedConnectionId(created.id)
  }

  async function handleStartAuth(connectionId: string) {
    const result = await startAuth.mutateAsync(connectionId)
    setLocalConnections((current) => upsertConnection(current, result.service))
    setSelectedConnectionId(result.service.id)
    setAuthSessionsByServiceId((current) => ({
      ...current,
      [result.service.id]: result.auth_session,
    }))
  }

  async function handleFinishSetup(connectionId: string) {
    try {
      const result = await completeAuth.mutateAsync({
        connectionId,
        payload: { profile_path: null, remote_profile_id: null },
      })
      setLocalConnections((current) => upsertConnection(current, result.service))
      setAuthSessionsByServiceId((current) => {
        const next = { ...current }
        delete next[connectionId]
        return next
      })
    } catch {
      setAuthSessionsByServiceId((current) => {
        const next = { ...current }
        delete next[connectionId]
        return next
      })
      await connectionsQuery.refetch()
    }
  }

  async function handleDelete(connectionId: string) {
    await deleteConnection.mutateAsync(connectionId)
    setLocalConnections((current) => current.filter((connection) => connection.id !== connectionId))
    setAuthSessionsByServiceId((current) => {
      const next = { ...current }
      delete next[connectionId]
      return next
    })
    setSelectedConnectionId((current) => {
      if (current !== connectionId) {
        return current
      }
      return connections.find((connection) => connection.id !== connectionId)?.id ?? null
    })
  }

  return (
    <div className="space-y-6">
      <section className="relative overflow-hidden rounded-[1.6rem] border border-[hsl(var(--border-soft))] bg-[radial-gradient(circle_at_top_left,_rgba(59,130,246,0.16),_transparent_42%),linear-gradient(135deg,_hsl(var(--card))_0%,_hsl(var(--surface-soft))_100%)] p-6 shadow-[var(--hero-shadow)]">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="max-w-3xl space-y-3">
            <p className="app-eyebrow">Connected services</p>
            <div>
              <h1 className="text-3xl app-title sm:text-4xl">Connected Services</h1>
              <p className="mt-2 text-lg font-semibold app-title">One admin workspace for Nova-powered onboarding</p>
              <p className="mt-3 max-w-2xl text-sm leading-7 app-muted">
                Save each service once, capture the authenticated admin session, and keep Nova ready to onboard new hires
                from one clean hub.
              </p>
            </div>
          </div>
          <div className="grid min-w-[16rem] gap-3 sm:grid-cols-2">
            <SummaryTile label="Ready services" value={String(readyCount)} tone="complete" />
            <SummaryTile label="Needs attention" value={String(needsAttentionCount)} tone={needsAttentionCount > 0 ? "failed" : "pending"} />
          </div>
        </div>
      </section>

      <div className="grid gap-6 xl:grid-cols-[1.08fr_0.92fr]">
        <ServiceConnectionList
          connections={connections}
          activeConnectionId={selectedConnectionId}
          onSelect={setSelectedConnectionId}
          onStartAuth={(connectionId) => void handleStartAuth(connectionId)}
        />
        <ServiceConnectionSetup
          selectedConnection={activeConnection}
          authSession={activeAuthSession}
          onCreate={(payload) => handleCreate(payload)}
          onStartAuth={(connectionId) => handleStartAuth(connectionId)}
          onFinishSetup={(connectionId) => handleFinishSetup(connectionId)}
          onDelete={(connectionId) => handleDelete(connectionId)}
        />
      </div>
    </div>
  )
}

function SummaryTile({
  label,
  value,
  tone,
}: {
  label: string
  value: string
  tone: "pending" | "complete" | "failed"
}) {
  const accent = tone === "complete" ? "tone-complete" : tone === "failed" ? "tone-failed" : "tone-pending"

  return (
    <div
      className="rounded-[1.15rem] border px-4 py-4"
      style={{
        borderColor: `var(--${accent}-border)`,
        background: `var(--${accent}-surface)`,
      }}
    >
      <p className="text-[11px] font-semibold uppercase tracking-[0.2em] app-muted">{label}</p>
      <p className="mt-2 text-3xl font-semibold app-title">{value}</p>
    </div>
  )
}

function upsertConnection(current: ServiceConnection[], next: ServiceConnection): ServiceConnection[] {
  const existingIndex = current.findIndex((connection) => connection.id === next.id)
  if (existingIndex === -1) {
    return [...current, next]
  }

  return current.map((connection) => (connection.id === next.id ? next : connection))
}
