import { type ReactNode, useEffect, useState } from "react"
import { motion } from "framer-motion"

import type { RuntimeConfig, RuntimeToolMode, ToolRuntimeStatus } from "@/api/types"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useRuntimeConfig, useUpdateRuntimeConfig } from "@/hooks/useRuntimeConfig"

const MODE_COPY: Record<RuntimeToolMode, { label: string; tone: "pending" | "waiting" | "complete" }> = {
  not_ready: { label: "Needs config", tone: "pending" },
  saved_session: { label: "Saved session", tone: "complete" },
  live_auth: { label: "Live sign-in", tone: "waiting" },
}

interface RuntimeConfigCardProps {
  title?: string
  description?: string
}

export function RuntimeConfigCard({
  title = "Nova Act runtime readiness",
  description = "Verify Nova Act readiness for each supported service and update credentials only when a tool still needs live configuration.",
}: RuntimeConfigCardProps) {
  const configQuery = useRuntimeConfig()
  const updateConfig = useUpdateRuntimeConfig()
  const [apiKey, setApiKey] = useState("")
  const [githubOrg, setGithubOrg] = useState("")
  const [visibleBrowser, setVisibleBrowser] = useState(true)
  const [persistToEnv, setPersistToEnv] = useState(true)
  const [isExpanded, setIsExpanded] = useState(false)

  useEffect(() => {
    if (!configQuery.data) {
      return
    }
    setGithubOrg(configQuery.data.github_org ?? "")
    setVisibleBrowser(!configQuery.data.nova_act_headless)
  }, [configQuery.data])

  const onSubmit = async () => {
    const payload = {
      github_org: githubOrg.trim(),
      nova_act_headless: !visibleBrowser,
      persist_to_env: persistToEnv,
      ...(apiKey.trim() ? { nova_act_api_key: apiKey.trim() } : {}),
    }
    await updateConfig.mutateAsync(payload)
    setApiKey("")
  }

  if (configQuery.isPending) {
    return (
      <Card>
        <CardContent className="p-6 text-sm app-muted">Checking backend runtime configuration...</CardContent>
      </Card>
    )
  }

  if (configQuery.isError || !configQuery.data) {
    return (
      <Card>
        <CardContent className="p-6 text-sm" style={{ color: "var(--tone-failed-text)" }}>
          Could not load the backend runtime configuration.
        </CardContent>
      </Card>
    )
  }

  const config = configQuery.data
  const summaryTone = config.all_tools_live_ready
    ? "complete"
    : config.live_agent_ready
      ? "waiting"
      : "pending"
  const nextDemoStep = getNextDemoStep(config)

  return (
    <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.32 }}>
      <Card>
        <CardHeader className="border-b border-[hsl(var(--border-soft))]">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-2">
              <p className="app-eyebrow">Nova Act live controls</p>
              <CardTitle className="text-3xl">{title}</CardTitle>
              <p className="max-w-3xl text-sm leading-7 app-muted">{description}</p>
            </div>
            <div
              className="rounded-full border px-4 py-2 text-[11px] font-semibold uppercase tracking-[0.22em]"
              style={{
                borderColor: `var(--tone-${summaryTone}-border)`,
                background: `var(--tone-${summaryTone}-bg)`,
                color: `var(--tone-${summaryTone}-text)`,
              }}
            >
              {config.all_tools_live_ready ? "All live agents ready" : config.live_agent_ready ? "Partially live-ready" : "Runtime setup required"}
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4 pt-6">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-[1rem] border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] px-4 py-4">
            <div className="space-y-2">
              <p className="app-eyebrow">Runtime summary</p>
              <p className="text-sm text-[hsl(var(--foreground))]">{nextDemoStep}</p>
            </div>
            <Button size="sm" variant="outline" onClick={() => setIsExpanded((value) => !value)}>
              Runtime settings
            </Button>
          </div>

          {isExpanded ? (
            <div className="grid gap-4 xl:grid-cols-[1.05fr_0.95fr]">
              <div className="space-y-5">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Nova Act API key">
                    <Input
                      type="password"
                      autoComplete="off"
                      placeholder={config.nova_act_api_key_set ? "Key already loaded. Enter a new one to replace it." : "Paste your Nova Act API key"}
                      value={apiKey}
                      onChange={(event) => setApiKey(event.target.value)}
                    />
                  </Field>
                  <Field label="GitHub organization">
                    <Input placeholder="acme-inc" value={githubOrg} onChange={(event) => setGithubOrg(event.target.value)} />
                  </Field>
                  <div className="space-y-3">
                    <Label>Browser visibility</Label>
                    <label className="app-panel-soft flex min-h-11 items-center gap-3 rounded-xl px-4 py-3 text-sm text-[hsl(var(--foreground))]">
                      <input
                        type="checkbox"
                        checked={visibleBrowser}
                        onChange={(event) => setVisibleBrowser(event.target.checked)}
                      />
                      Keep the browser visible for live sign-in and review
                    </label>
                  </div>
                </div>

                <label className="app-panel-soft flex items-center gap-3 rounded-2xl px-4 py-3 text-sm text-[hsl(var(--foreground))]">
                  <input type="checkbox" checked={persistToEnv} onChange={(event) => setPersistToEnv(event.target.checked)} />
                  Save these settings to <code>/backend/.env</code> for future restarts
                </label>

                <div className="flex flex-wrap items-center gap-3">
                  <Button onClick={() => void onSubmit()} disabled={updateConfig.isPending}>
                    {updateConfig.isPending ? "Saving..." : "Apply runtime settings"}
                  </Button>
                  {updateConfig.isSuccess ? <p className="text-sm" style={{ color: "var(--tone-complete-text)" }}>Runtime configuration updated.</p> : null}
                  {updateConfig.isError ? (
                    <p className="text-sm" style={{ color: "var(--tone-failed-text)" }}>
                      {(updateConfig.error as Error).message}
                    </p>
                  ) : null}
                </div>
              </div>

              <div className="space-y-4">
                <div className="app-panel-soft rounded-[1.5rem] p-5">
                  <p className="app-eyebrow">Tool-by-tool readiness</p>
                  <div className="mt-4 space-y-3">
                    {config.tools.map((tool) => (
                      <ToolStatusRow key={tool.tool} tool={tool} />
                    ))}
                  </div>
                </div>
                <div className="app-panel-soft rounded-[1.5rem] p-5">
                  <p className="app-eyebrow">Runtime notes</p>
                  <div className="mt-4 space-y-2 text-sm leading-7 app-muted">
                    <p>Execution mode: Nova Act only</p>
                    <p>Sessions path: {config.sessions_dir}</p>
                    {config.issues.length ? config.issues.map((issue) => <p key={issue}>• {issue}</p>) : <p>No blocking configuration issues detected.</p>}
                  </div>
                </div>
              </div>
            </div>
          ) : null}
        </CardContent>
      </Card>
    </motion.div>
  )
}

interface FieldProps {
  label: string
  children: ReactNode
}

function Field({ label, children }: FieldProps) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      {children}
    </div>
  )
}

function ToolStatusRow({ tool }: { tool: ToolRuntimeStatus }) {
  const tone = tool.live_enabled ? MODE_COPY[tool.mode].tone : "pending"
  const label = tool.live_enabled ? MODE_COPY[tool.mode].label : "Needs config"

  return (
    <div className="app-panel rounded-[1.35rem] px-4 py-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold app-title">{tool.label}</p>
          <p className="mt-2 text-sm leading-6 app-muted">{tool.detail}</p>
        </div>
        <span
          className="rounded-full border px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.2em]"
          style={{
            borderColor: `var(--tone-${tone}-border)`,
            background: `var(--tone-${tone}-bg)`,
            color: `var(--tone-${tone}-text)`,
          }}
        >
          {label}
        </span>
      </div>
    </div>
  )
}

function getNextDemoStep(config: RuntimeConfig): string {
  if (!config.nova_act_available) {
    return "Install nova-act in the backend environment before attempting a live demo."
  }

  if (!config.nova_act_api_key_set) {
    return "Set NOVA_ACT_API_KEY, keep the browser visible, then rerun this page to unlock live browser automation."
  }

  if (config.live_agent_ready && !config.all_tools_live_ready) {
    const demoTool = config.tools.find((tool) => tool.live_enabled)
    if (demoTool) {
      return `Use ${demoTool.label} for the live demo first. Do not start runs that include tools still marked as Needs config.`
    }
  }

  if (config.all_tools_live_ready) {
    const savedSessionTool = config.tools.find((tool) => tool.mode === "saved_session")
    const demoTool = savedSessionTool ?? config.tools[0]
    if (demoTool) {
      return `Recommended live demo path: ${demoTool.label}. Start a run with the browser visible so sign-in and human review are easy to show.`
    }
  }

  return "Finish the configuration issues listed on the right, then refresh this page to verify which tools are launch-ready."
}
