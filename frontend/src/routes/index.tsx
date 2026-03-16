import { Link, createFileRoute } from "@tanstack/react-router"
import { motion } from "framer-motion"
import { ArrowRight, ClipboardCheck, FolderSync, ShieldCheck } from "lucide-react"

import { buttonVariants } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"

export const Route = createFileRoute("/")({
  component: HomePage,
})

function HomePage() {
  return (
    <div className="space-y-6">
      <section className="grid gap-5 xl:grid-cols-[1.28fr_0.72fr]">
        <motion.div
          className="app-panel app-panel-elevated rounded-[1.2rem] p-7"
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.38 }}
        >
          <div className="space-y-6">
            <div
              className="inline-flex items-center rounded-md border px-3 py-2 text-[10px] font-semibold uppercase tracking-[0.18em]"
              style={{
                borderColor: "hsl(var(--border-soft))",
                background: "hsl(var(--surface-soft))",
                color: "hsl(var(--muted-foreground))",
              }}
            >
              Nova Act operations
            </div>
            <div className="space-y-3">
              <p className="app-eyebrow">HR onboarding operations</p>
              <h1 className="app-title text-4xl sm:text-[2.9rem]">
                Launch and monitor onboarding runs
              </h1>
              <p className="max-w-3xl text-base leading-7 app-muted">
                Use Nova Act to provision access across business systems, keep approvals in one place, and close each
                run with a visible outcome and audit history.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link className={buttonVariants({ size: "lg" })} to="/onboard">
                Start run
              </Link>
              <Link className={cn(buttonVariants({ variant: "outline", size: "lg" }))} to="/history">
                Open history
              </Link>
            </div>
          </div>
        </motion.div>

        <motion.div
          className="app-panel rounded-[1.2rem] p-6"
          initial={{ opacity: 0, x: 18 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.42 }}
        >
          <div className="space-y-4">
            <div>
              <p className="app-eyebrow">Operational overview</p>
              <h2 className="mt-2 text-2xl app-title">What this workspace covers</h2>
            </div>
            <div className="space-y-3">
              <FlowItem title="Employee intake" body="Capture the employee once and prepare the selected services." />
              <FlowItem title="Service execution" body="Track which service is active, blocked, complete, or failed." />
              <FlowItem title="Review and closeout" body="Handle approvals, then verify final outcome and handoff status." />
            </div>
          </div>
        </motion.div>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        <FeatureCard icon={ShieldCheck} title="Controlled review" body="Approvals remain visible to HR and managers at the right step." />
        <FeatureCard icon={ClipboardCheck} title="Run history" body="Each onboarding run keeps its visible result, timestamps, and follow-up trail." />
        <FeatureCard icon={FolderSync} title="Service tracking" body="Operational status stays visible across every selected service." />
      </section>
    </div>
  )
}

interface FeatureCardProps {
  icon: typeof ShieldCheck
  title: string
  body: string
}

function FeatureCard({ icon: Icon, title, body }: FeatureCardProps) {
  return (
    <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.28 }}>
      <Card>
        <CardContent className="space-y-4">
          <div className="inline-flex rounded-lg border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] p-3 text-[hsl(var(--primary))]">
            <Icon className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-xl app-title">{title}</h2>
            <p className="mt-2 text-sm leading-6 app-muted">{body}</p>
          </div>
          <ArrowRight className="h-4 w-4 text-[hsl(var(--muted-foreground))]" />
        </CardContent>
      </Card>
    </motion.div>
  )
}

interface FlowItemProps {
  title: string
  body: string
}

function FlowItem({ title, body }: FlowItemProps) {
  return (
    <div className="app-panel-soft rounded-[0.95rem] px-4 py-3">
      <p className="text-sm font-semibold app-title">{title}</p>
      <p className="mt-2 text-sm leading-6 app-muted">{body}</p>
    </div>
  )
}
