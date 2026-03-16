import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { motion } from "framer-motion"

import { IntakeForm } from "@/components/onboarding/IntakeForm"
import { RuntimeConfigCard } from "@/components/runtime/RuntimeConfigCard"

export const Route = createFileRoute("/onboard")({
  component: OnboardPage,
})

function OnboardPage() {
  const navigate = useNavigate()

  return (
    <div className="space-y-6">
      <motion.section
        className="app-panel app-panel-elevated rounded-[1.2rem] p-6"
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.34 }}
      >
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="space-y-3">
            <p className="app-eyebrow">New onboarding run</p>
            <div>
              <h1 className="text-3xl app-title sm:text-4xl">Prepare the employee record and confirm system readiness</h1>
              <p className="mt-2 max-w-3xl text-sm leading-6 app-muted">
                Enter the employee details, confirm the selected services, and start the run when the runtime is ready.
              </p>
            </div>
          </div>
          <div className="rounded-lg border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] px-4 py-3 text-sm app-muted">
            Intake, runtime, and launch
          </div>
        </div>
      </motion.section>

      <RuntimeConfigCard
        title="Nova Act runtime readiness"
        description="Review runtime status, then expand settings only if you need to change credentials or browser behavior."
      />

      <IntakeForm
        onCreated={(run) => {
          void navigate({
            to: "/dashboard/$runId",
            params: { runId: run.id },
          })
        }}
      />
    </div>
  )
}
