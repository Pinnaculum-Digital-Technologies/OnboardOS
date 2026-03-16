import { type ReactNode } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { motion } from "framer-motion"
import { useForm } from "react-hook-form"
import { z } from "zod"

import type { OnboardingRun, Role, ServiceConnection } from "@/api/types"
import { PlanPreview } from "@/components/onboarding/PlanPreview"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useCreateRun } from "@/hooks/useOnboardingRun"
import { useServiceConnections } from "@/hooks/useServiceConnections"
import { timeAgo } from "@/lib/utils"

const formSchema = z.object({
  full_name: z.string().min(2),
  email: z.string().email(),
  role: z.enum(["software_engineer", "designer", "sales", "manager"]),
  department: z.string().min(2),
  start_date: z.string().min(1),
  manager_name: z.string().min(2),
  phone_number: z.string().optional(),
  connected_service_ids: z.array(z.string()).default([]),
})

type FormValues = z.infer<typeof formSchema>

interface IntakeFormProps {
  onCreated: (run: OnboardingRun) => void
}

const roleOptions: Array<{ label: string; value: Role }> = [
  { label: "Software Engineer", value: "software_engineer" },
  { label: "Designer", value: "designer" },
  { label: "Sales", value: "sales" },
  { label: "Manager", value: "manager" },
]

export function IntakeForm({ onCreated }: IntakeFormProps) {
  const createRun = useCreateRun()
  const connectionsQuery = useServiceConnections()
  const form = useForm<FormValues>({
    resolver: zodResolver(formSchema),
    defaultValues: {
      full_name: "",
      email: "",
      role: "software_engineer",
      department: "Engineering",
      start_date: "",
      manager_name: "",
      phone_number: "",
      connected_service_ids: [],
    },
  })

  const role = form.watch("role")
  const employeeName = form.watch("full_name").trim()
  const selectedConnectionIds = form.watch("connected_service_ids")
  const connections = connectionsQuery.data ?? []
  const readyConnections = connections.filter((connection) => connection.status === "ready")
  const attentionConnections = connections.filter((connection) => connection.status !== "ready")
  const selectedConnections = readyConnections.filter((connection) => selectedConnectionIds.includes(connection.id))
  const hasMissingConnections = selectedConnectionIds.length === 0

  const toggleConnectionId = (connectionId: string) => {
    const current = form.getValues("connected_service_ids")
    form.setValue(
      "connected_service_ids",
      current.includes(connectionId) ? current.filter((value) => value !== connectionId) : [...current, connectionId],
      { shouldValidate: true },
    )
  }

  const onSubmit = form.handleSubmit(async (values) => {
    if (hasMissingConnections) {
      return
    }

    const payload = {
      ...values,
      phone_number: values.phone_number || null,
      tools_requested: [],
    }
    const run = await createRun.mutateAsync(payload)
    onCreated(run)
  })

  const selectedServiceSummaries = selectedConnections.map((connection) => ({
    label: connection.name,
    connectionName: connection.name,
    connectionStatus: "ready" as const,
    promptPreview: connection.instruction_prompt,
  }))

  return (
    <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.34 }}>
      <Card>
        <CardHeader className="border-b border-[hsl(var(--border-soft))]">
          <p className="app-eyebrow">Employee record</p>
          <CardTitle className="text-2xl">New hire intake</CardTitle>
        </CardHeader>
        <CardContent className="pt-6">
          <form className="grid gap-6 2xl:grid-cols-[1.18fr_0.82fr]" onSubmit={onSubmit}>
            <div className="space-y-6">
              <StepSection
                step="Step 1"
                title="Employee details"
                description="Basic information for the onboarding run."
              >
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Full name" error={form.formState.errors.full_name?.message} htmlFor="full_name">
                    <Input id="full_name" {...form.register("full_name")} placeholder="Ada Lovelace" />
                  </Field>
                  <Field label="Work email" error={form.formState.errors.email?.message} htmlFor="email">
                    <Input id="email" {...form.register("email")} placeholder="ada@example.com" />
                  </Field>
                  <Field label="Role" htmlFor="role">
                    <select
                      id="role"
                      className="flex h-11 w-full rounded-xl border border-[hsl(var(--input))] bg-[hsl(var(--surface-soft))] px-3 py-2 text-sm text-[hsl(var(--foreground))] shadow-[inset_0_1px_0_rgba(255,255,255,0.04)] outline-none transition focus-visible:border-[hsl(var(--ring))] focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))]/20"
                      {...form.register("role")}
                    >
                      {roleOptions.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  </Field>
                  <Field label="Department" error={form.formState.errors.department?.message} htmlFor="department">
                    <Input id="department" {...form.register("department")} placeholder="Engineering" />
                  </Field>
                  <Field label="Start date" error={form.formState.errors.start_date?.message} htmlFor="start_date">
                    <Input id="start_date" type="date" {...form.register("start_date")} />
                  </Field>
                  <Field label="Manager name" error={form.formState.errors.manager_name?.message} htmlFor="manager_name">
                    <Input id="manager_name" {...form.register("manager_name")} placeholder="Grace Hopper" />
                  </Field>
                  <Field label="Phone number" htmlFor="phone_number">
                    <Input id="phone_number" {...form.register("phone_number")} placeholder="+1 555 0100" />
                  </Field>
                </div>
              </StepSection>

              <StepSection
                step="Step 2"
                title="Ready services"
                description="Choose the authenticated services Nova should use for this onboarding run."
              >
                {connectionsQuery.isPending ? (
                  <div className="app-panel-soft rounded-[1rem] p-5 text-sm leading-6 app-muted">
                    Loading connected services...
                  </div>
                ) : connectionsQuery.isError ? (
                  <div className="app-panel-soft rounded-[1rem] p-5 text-sm leading-6" style={{ color: "var(--tone-failed-text)" }}>
                    Could not load connected services right now.
                  </div>
                ) : readyConnections.length > 0 ? (
                  <div className="space-y-4">
                    <div className="grid gap-3">
                      {readyConnections.map((connection) => {
                        const isSelected = selectedConnectionIds.includes(connection.id)

                        return (
                          <label key={connection.id} className="app-panel flex cursor-pointer items-start gap-4 rounded-[1rem] p-4">
                            <input
                              aria-label={connection.name}
                              checked={isSelected}
                              className="mt-1"
                              onChange={() => toggleConnectionId(connection.id)}
                              type="checkbox"
                            />
                            <div className="flex-1 space-y-3">
                              <div className="flex flex-wrap items-start justify-between gap-3">
                                <div>
                                  <p className="text-base font-semibold app-title">{connection.name}</p>
                                  <p className="mt-1 text-xs app-muted">{connection.base_url}</p>
                                </div>
                                <span className="rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em]" style={getReadyPillStyle()}>
                                  Ready
                                </span>
                              </div>
                              <p className="text-sm leading-6 app-muted">{connection.instruction_prompt}</p>
                              <div className="flex flex-wrap items-center gap-3 text-xs app-muted">
                                {connection.last_verified_at ? <span>Verified {timeAgo(connection.last_verified_at)}</span> : <span>Verification pending</span>}
                                <span>Saved admin session ready</span>
                              </div>
                            </div>
                          </label>
                        )
                      })}
                    </div>
                    <div className="flex flex-wrap items-center gap-3">
                      <a className="text-sm font-medium text-[hsl(var(--primary))] underline-offset-4 hover:underline" href="/connections">
                        Manage connected services
                      </a>
                    </div>
                  </div>
                ) : (
                  <div className="app-panel-soft rounded-[1rem] p-5 space-y-3">
                    <p className="app-eyebrow">No ready services</p>
                    <p className="text-sm leading-6 app-muted">
                      Connect and authenticate at least one service first, then come back here to launch onboarding.
                    </p>
                    <div className="flex flex-wrap items-center gap-3">
                      <a className="text-sm font-medium text-[hsl(var(--primary))] underline-offset-4 hover:underline" href="/connections">
                        Manage connected services
                      </a>
                    </div>
                  </div>
                )}

                {attentionConnections.length > 0 ? (
                  <div className="app-panel-soft rounded-[1rem] p-5">
                    <p className="app-eyebrow">Needs attention</p>
                    <div className="mt-4 space-y-3">
                      {attentionConnections.map((connection) => (
                        <div key={connection.id} className="rounded-[0.95rem] border border-[hsl(var(--border-soft))] bg-[hsl(var(--card))] px-4 py-4">
                          <p className="text-sm font-semibold app-title">{getAttentionLabel(connection)}</p>
                          <p className="mt-2 text-sm leading-6 app-muted">
                            {connection.last_error ?? "Open Connected Services to refresh the admin session before launch."}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : null}
              </StepSection>
            </div>

            <div className="space-y-4">
              <StepSection
                step="Step 3"
                title="Review and launch"
                description="Confirm the employee, inspect the selected prompts, and start the run."
              >
                <PlanPreview
                  role={role}
                  requested={[]}
                  selectedLabels={selectedConnections.map((connection) => connection.name)}
                  selectedServices={selectedServiceSummaries}
                />

                <div className="app-panel-soft rounded-[1rem] p-5">
                  <p className="app-eyebrow">Launch summary</p>
                  <ul className="mt-2 space-y-2 text-sm leading-6 app-muted">
                    <li>Employee: {employeeName || "Add the employee name"}</li>
                    <li>Ready services selected: {selectedConnections.length}</li>
                    <li>
                      {selectedConnections.length > 0
                        ? "All selected services have saved admin sessions."
                        : "Select at least one ready service before launch."}
                    </li>
                  </ul>
                </div>

                <div className="app-panel-soft rounded-[1rem] p-5">
                  <p className="app-eyebrow">Launch</p>
                  <ul className="mt-2 space-y-2 text-sm leading-6 app-muted">
                    <li>Nova reuses the saved authenticated admin session for each selected service.</li>
                    <li>Human review pauses the run only when the service needs help.</li>
                    <li>The selected prompt stays attached to the service snapshot for this run.</li>
                  </ul>
                  <div className="mt-4 flex flex-wrap items-center gap-3">
                    <Button disabled={createRun.isPending || hasMissingConnections} size="lg" type="submit">
                      {createRun.isPending ? "Starting..." : hasMissingConnections ? "Choose a service to continue" : "Start onboarding"}
                    </Button>
                  </div>
                  {createRun.isError ? (
                    <p className="mt-3 text-sm" style={{ color: "var(--tone-failed-text)" }}>
                      {(createRun.error as Error).message}
                    </p>
                  ) : null}
                </div>
              </StepSection>
            </div>
          </form>
        </CardContent>
      </Card>
    </motion.div>
  )
}

function getReadyPillStyle() {
  return {
    borderColor: "var(--tone-complete-border)",
    background: "var(--tone-complete-bg)",
    color: "var(--tone-complete-text)",
  }
}

function getAttentionLabel(connection: ServiceConnection): string {
  if (connection.status === "reauth_required" || connection.status === "failed") {
    return `${connection.name} needs re-authentication`
  }

  if (connection.status === "auth_required" || connection.status === "draft") {
    return `${connection.name} needs authentication`
  }

  return `${connection.name} needs attention`
}

interface FieldProps {
  label: string
  error?: string | undefined
  htmlFor?: string
  children: ReactNode
}

function Field({ label, error, htmlFor, children }: FieldProps) {
  return (
    <div className="space-y-2">
      <Label htmlFor={htmlFor}>{label}</Label>
      {children}
      {error && <p className="text-sm" style={{ color: "var(--tone-failed-text)" }}>{error}</p>}
    </div>
  )
}

interface StepSectionProps {
  step: string
  title: string
  description: string
  children: ReactNode
}

function StepSection({ step, title, description, children }: StepSectionProps) {
  return (
    <section className="space-y-4">
      <div>
        <p className="app-eyebrow">{step}</p>
        <h2 className="mt-2 text-xl app-title">{title}</h2>
        <p className="mt-2 text-sm app-muted">{description}</p>
      </div>
      {children}
    </section>
  )
}
