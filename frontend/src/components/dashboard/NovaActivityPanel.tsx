import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

interface NovaActivityPanelProps {
  currentService: string
  currentAction: string
  latestActivity: string
  stateLabel: string
  nextHumanAction?: string | null
}

export function NovaActivityPanel({
  currentService,
  currentAction,
  latestActivity,
  stateLabel,
  nextHumanAction,
}: NovaActivityPanelProps) {
  return (
    <Card className="overflow-hidden">
      <CardHeader className="gap-4 border-b border-[hsl(var(--border-soft))] pb-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="app-eyebrow">Nova activity</p>
            <CardTitle className="mt-2 text-2xl app-title">{stateLabel}</CardTitle>
          </div>
          <span className="app-panel-soft rounded-full px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em]">
            {currentService}
          </span>
        </div>
      </CardHeader>
      <CardContent className="space-y-4 pt-6">
        <ActivityField label="Current action" value={currentAction} />
        <ActivityField label="Latest activity" value={latestActivity} />
        {nextHumanAction ? <ActivityField label="What Nova needs from you" value={nextHumanAction} /> : null}
      </CardContent>
    </Card>
  )
}

interface ActivityFieldProps {
  label: string
  value: string
}

function ActivityField({ label, value }: ActivityFieldProps) {
  return (
    <div className="app-panel-soft rounded-lg px-4 py-3">
      <p className="app-eyebrow">{label}</p>
      <p className="mt-2 text-sm leading-6 text-[hsl(var(--foreground))]">{value}</p>
    </div>
  )
}
