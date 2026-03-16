import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { NovaActivityPanel } from "./NovaActivityPanel"

describe("NovaActivityPanel", () => {
  it("shows the current service, action, latest activity, and human next step", () => {
    render(
      <NovaActivityPanel
        currentAction="Click action: Invite member button"
        currentService="Slack"
        latestActivity="Invite prepared in Slack admin"
        nextHumanAction="Review the invitation before Nova continues."
        stateLabel="Nova needs review"
      />,
    )

    expect(screen.getByText("Nova activity")).toBeTruthy()
    expect(screen.getByText("Slack")).toBeTruthy()
    expect(screen.getByText("Click action: Invite member button")).toBeTruthy()
    expect(screen.getByText("Invite prepared in Slack admin")).toBeTruthy()
    expect(screen.getByText("Review the invitation before Nova continues.")).toBeTruthy()
    expect(screen.getByText("Nova needs review")).toBeTruthy()
  })
})
