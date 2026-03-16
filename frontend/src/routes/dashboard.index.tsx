import { Link, createFileRoute } from "@tanstack/react-router"

import { buttonVariants } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

export const Route = createFileRoute("/dashboard/")({
  component: DashboardIndexPage,
})

function DashboardIndexPage() {
  return (
    <Card className="mx-auto max-w-3xl">
      <CardHeader className="space-y-3">
        <p className="app-eyebrow">Dashboard</p>
        <CardTitle className="text-3xl">Choose a run to open the workspace</CardTitle>
      </CardHeader>
      <CardContent className="space-y-5 text-sm leading-7 app-muted">
        <p>Select an onboarding run from history or start a new intake to open the live HR workspace.</p>
        <div className="flex flex-wrap gap-3">
          <Link className={buttonVariants()} to="/history">
            Open history
          </Link>
          <Link className={buttonVariants({ variant: "outline" })} to="/onboard">
            Start a new run
          </Link>
        </div>
      </CardContent>
    </Card>
  )
}
