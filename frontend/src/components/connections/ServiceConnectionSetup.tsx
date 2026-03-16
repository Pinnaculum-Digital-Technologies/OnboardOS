import type { CSSProperties } from "react"
import { useState } from "react"

import type { ConnectedServiceStatus, ConnectionAuthSession, ServiceConnection } from "@/api/types"
import { Badge } from "@/components/ui/badge"
import { Button, buttonVariants } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { cn, timeAgo } from "@/lib/utils"

interface ServiceConnectionSetupProps {
  onCreate: (payload: { name: string; base_url: string; instruction_prompt: string }) => Promise<void>
  selectedConnection: ServiceConnection | null
  authSession: ConnectionAuthSession | null
  onStartAuth: (connectionId: string) => Promise<void>
  onFinishSetup: (connectionId: string) => Promise<void>
  onDelete: (connectionId: string) => Promise<void>
}

export function ServiceConnectionSetup({
  selectedConnection,
  authSession,
  onCreate,
  onStartAuth,
  onFinishSetup,
  onDelete,
}: ServiceConnectionSetupProps) {
  const [name, setName] = useState("")
  const [baseUrl, setBaseUrl] = useState("")
  const [instructionPrompt, setInstructionPrompt] = useState("")

  const statusMeta = selectedConnection ? getStatusMeta(selectedConnection.status) : null
  const actionLabel = selectedConnection ? getAuthActionLabel(selectedConnection.status) : "Authenticate service"
  const showRecoveryCard = authSession?.start_url === "about:blank"
  const canFinishPersistedAuth = selectedConnection?.status === "auth_required"
  const showOpenServiceUrl = authSession?.start_url === "about:blank"
    || selectedConnection?.status === "reauth_required"
    || selectedConnection?.status === "failed"
    || selectedConnection?.status === "auth_required"

  async function handleCreate() {
    await onCreate({ name, base_url: baseUrl, instruction_prompt: instructionPrompt })
    setName("")
    setBaseUrl("")
    setInstructionPrompt("")
  }

  return (
    <div className="space-y-4">
      <Card className="overflow-hidden">
        <CardHeader className="border-b border-[hsl(var(--border-soft))]">
          <p className="app-eyebrow">Add service</p>
          <CardTitle>Save a service Nova can onboard through</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 pt-6">
          <p className="text-sm leading-6 app-muted">
            Keep this simple: save the service URL, tell Nova the outcome you want, then capture one reusable admin session.
          </p>
          <div className="space-y-2">
            <Label htmlFor="service-name">Service name</Label>
            <Input id="service-name" aria-label="Service name" value={name} onChange={(event) => setName(event.target.value)} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="service-url">Service URL</Label>
            <Input id="service-url" aria-label="Service URL" value={baseUrl} onChange={(event) => setBaseUrl(event.target.value)} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="instruction-prompt">What should Nova do here?</Label>
            <textarea
              id="instruction-prompt"
              aria-label="What should Nova do here?"
              className="min-h-32 w-full rounded-xl border border-[hsl(var(--input))] bg-[hsl(var(--surface-soft))] px-3 py-3 text-sm text-[hsl(var(--foreground))] shadow-[inset_0_1px_0_rgba(255,255,255,0.04)] outline-none transition focus-visible:border-[hsl(var(--ring))] focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))]/20"
              value={instructionPrompt}
              onChange={(event) => setInstructionPrompt(event.target.value)}
              placeholder="Invite the employee, assign the right access, and confirm the account is active."
            />
            <p className="text-sm app-muted">
              Focus on the result Nova should achieve. The employee details will be added automatically at run time.
            </p>
          </div>
          <Button
            type="button"
            disabled={!name.trim() || !baseUrl.trim() || !instructionPrompt.trim()}
            onClick={() => void handleCreate()}
          >
            Save service
          </Button>
        </CardContent>
      </Card>

      <Card className="overflow-hidden">
        <CardHeader className="border-b border-[hsl(var(--border-soft))]">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="app-eyebrow">Service workspace</p>
              <CardTitle>{selectedConnection ? selectedConnection.name : "Select a service to continue"}</CardTitle>
            </div>
            {statusMeta ? <Badge style={statusMeta.badgeStyle}>{statusMeta.label}</Badge> : null}
          </div>
        </CardHeader>
        <CardContent className="space-y-5 pt-6">
          {selectedConnection ? (
            <>
              <div className="rounded-[1.15rem] border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] px-4 py-4">
                <p className="text-sm font-semibold app-title">Selected service: {selectedConnection.name}</p>
                <p className="mt-1 text-sm app-muted">{selectedConnection.base_url}</p>
                <div className="mt-3 flex flex-wrap items-center gap-3 text-xs app-muted">
                  {selectedConnection.last_verified_at ? <span>Verified {timeAgo(selectedConnection.last_verified_at)}</span> : <span>Verification pending</span>}
                  {selectedConnection.browser_profile_id ? <span>Saved admin session available</span> : <span>No saved session yet</span>}
                </div>
              </div>

              <div className="space-y-3 rounded-[1.15rem] border border-[hsl(var(--border-soft))] bg-[hsl(var(--card))] px-4 py-4">
                <div className="flex items-center gap-3">
                  <div
                    className="h-3 w-3 rounded-full"
                    style={{
                      background: statusMeta?.dot,
                      boxShadow: statusMeta ? `0 0 0 5px ${statusMeta.glow}` : undefined,
                    }}
                  />
                  <p className="text-sm font-semibold app-title">Prompt preview</p>
                </div>
                <p className="text-sm leading-7 app-muted">{selectedConnection.instruction_prompt}</p>
              </div>

              <div className="space-y-4 rounded-[1.15rem] border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] px-4 py-4">
                <div>
                  <p className="app-eyebrow">Authenticate service</p>
                  <h3 className="mt-2 text-lg font-semibold app-title">Finish sign-in and capture the session</h3>
                  <p className="mt-2 text-sm leading-6 app-muted">
                    {authSession
                      ? "Sign in in the opened browser, land on the logged-in admin page, then click Finish setup."
                      : getAuthenticateCopy(selectedConnection.status)}
                  </p>
                </div>

                {selectedConnection.last_error && !authSession ? (
                  <div className="rounded-[1rem] border px-4 py-4 text-sm leading-6" style={getNoticeStyle("failed")}>
                    {selectedConnection.last_error}
                  </div>
                ) : null}

                {authSession ? (
                  <div
                    className="space-y-2 rounded-[1rem] border px-4 py-4 text-sm leading-6"
                    style={getNoticeStyle(showRecoveryCard ? "waiting" : "pending")}
                  >
                    <p className="font-semibold app-title">
                      {showRecoveryCard ? "The service URL did not stay open automatically." : "Auth session ready"}
                    </p>
                    {authSession.last_error ? <p>{authSession.last_error}</p> : <p>Nova opened the service and is waiting for your normal admin sign-in flow.</p>}
                    <p>
                      Start URL: {authSession.start_url}
                    </p>
                    {showRecoveryCard ? (
                      <p>
                        Open {selectedConnection.base_url} in the same browser window, complete sign-in there, then return here to finish setup.
                      </p>
                    ) : null}
                  </div>
                ) : null}

                <div className="flex flex-wrap items-center gap-3">
                  {authSession || canFinishPersistedAuth ? (
                    <Button type="button" onClick={() => void onFinishSetup(selectedConnection.id)}>
                      Finish setup
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      variant={selectedConnection.status === "ready" ? "outline" : "default"}
                      onClick={() => void onStartAuth(selectedConnection.id)}
                    >
                      {actionLabel}
                    </Button>
                  )}

                  {(authSession?.start_url === "about:blank" || selectedConnection.status === "auth_required") ? (
                    <Button type="button" variant="outline" onClick={() => void onStartAuth(selectedConnection.id)}>
                      Retry auth
                    </Button>
                  ) : null}

                  {showOpenServiceUrl ? (
                    <a
                      className={cn(buttonVariants({ variant: "secondary", size: "sm" }))}
                      href={selectedConnection.base_url}
                      rel="noreferrer"
                      target="_blank"
                    >
                      Open service URL
                    </a>
                  ) : null}

                  <Button type="button" size="sm" variant="destructive" onClick={() => void onDelete(selectedConnection.id)}>
                    Delete service
                  </Button>
                </div>
              </div>
            </>
          ) : (
            <div className="rounded-[1.15rem] border border-dashed border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] px-5 py-8 text-sm leading-6 app-muted">
              Pick a service from the left to review its prompt, check session health, and authenticate it for Nova.
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function getAuthActionLabel(status: ConnectedServiceStatus): string {
  if (status === "reauth_required" || status === "failed") {
    return "Retry auth"
  }

  return "Authenticate service"
}

function getAuthenticateCopy(status: ConnectedServiceStatus): string {
  if (status === "ready") {
    return "This service already has a saved admin session. Re-run authentication only if you want to refresh or verify it."
  }
  if (status === "reauth_required" || status === "failed") {
    return "This service needs a fresh admin sign-in before Nova can use it again."
  }
  if (status === "auth_required") {
    return "If the service is already open on the logged-in admin page, click Finish setup. Otherwise retry auth to open a fresh sign-in session."
  }

  return "Start authentication, sign in normally in the opened browser, stop on the logged-in admin page, and come back here to finish setup."
}

function getStatusMeta(status: ConnectedServiceStatus): {
  label: string
  badgeStyle: CSSProperties
  dot: string
  glow: string
} {
  const tone = status === "ready"
    ? "tone-complete"
    : status === "reauth_required" || status === "failed"
      ? "tone-failed"
      : status === "auth_required"
        ? "tone-waiting"
        : "tone-pending"

  const label = status === "ready"
    ? "Ready"
    : status === "reauth_required"
      ? "Re-auth required"
      : status === "auth_required"
        ? "Awaiting finish setup"
        : status === "failed"
          ? "Needs recovery"
          : "Draft"

  return {
    label,
    badgeStyle: {
      borderColor: `var(--${tone}-border)`,
      background: `var(--${tone}-bg)`,
      color: `var(--${tone}-text)`,
    },
    dot: `var(--${tone}-fill)`,
    glow: `var(--${tone}-glow)`,
  }
}

function getNoticeStyle(tone: "pending" | "waiting" | "failed"): CSSProperties {
  const prefix = tone === "waiting" ? "tone-waiting" : tone === "failed" ? "tone-failed" : "tone-pending"

  return {
    borderColor: `var(--${prefix}-border)`,
    background: `var(--${prefix}-surface)`,
    color: `var(--${prefix}-text)`,
  }
}
