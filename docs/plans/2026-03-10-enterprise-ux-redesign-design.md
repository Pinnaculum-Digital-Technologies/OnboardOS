# Enterprise UX Redesign Design

## Summary

OnboardOS currently feels like an AI demo application: large marketing copy, oversized rounded cards, high-ornament backgrounds, and too many visible panels on critical screens. The redesign shifts the product toward an enterprise HR operations dashboard with calmer typography, flatter surfaces, stronger information hierarchy, and fewer always-visible decisions.

The goal is not to rewrite the product. The routes, data contract, and workflow stay the same. The work focuses on layout, density, copy discipline, component hierarchy, and a more credible enterprise visual system.

## Goals

- Reduce cognitive fatigue for non-technical HR users.
- Make each page answer the next action within a few seconds.
- Replace the “AI app” visual feel with an enterprise HR dashboard feel.
- Keep the current functionality and route structure intact.
- Preserve the product’s Nova Act and HITL story without making the UI read like a pitch deck.

## Non-Goals

- No backend contract changes in this slice.
- No route restructuring into a wizard or multi-route setup flow.
- No redesign of the onboarding logic, HITL workflow, or completion semantics.
- No literal Ant Design clone.

## Current-State Findings

### 1. The onboarding page is stacked and text-heavy

`/onboard` currently presents:
- a hero section
- a demo-sequence panel
- a large runtime configuration card
- a full intake form
- a plan preview
- additional explanatory copy

This asks the user to parse setup, explanation, system state, and data entry all at once.

### 2. The dashboard leads with summary density instead of action clarity

`/dashboard/$runId` currently leads with:
- a broad hero-style summary
- multiple statistic cards
- employee metadata
- guidance text
- a narrative timeline

The actual work items, blockers, and service status cards sit below that. This reverses enterprise priority: the action is secondary and the narrative is primary.

### 3. The history page is cleaner than the other screens, but still too narrative

The history route uses large cards and descriptive copy when it should behave more like an operational ledger.

### 4. The visual system pushes the app toward “AI product showcase”

The current tokens and styling in `frontend/src/index.css` contribute heavily to that feeling:
- `Manrope` as the primary font
- large heading scale
- page glows and grid overlays
- high-radius cards
- strong shadows and halo effects
- many storytelling-style panels

## Approved Direction

Use a focus-first enterprise redesign:

1. Keep the existing routes and behavior.
2. Rebuild hierarchy so each screen has one dominant task area.
3. Reduce copy, collapse secondary information, and remove ornamental storytelling panels.
4. Replace the visual system with an enterprise-friendly typography and spacing system inspired by Ant-style dashboards.

## Information Architecture

### Onboarding

The onboarding page becomes an operations form instead of a launch hero.

Structure:
- compact page header
- concise readiness strip
- main intake form
- compact run summary rail

Key behaviors:
- runtime settings are collapsed by default behind a clear “Runtime settings” control
- intake fields are grouped into operational sections:
  - Employee
  - Role and dates
  - Services
- the right rail contains only:
  - selected services
  - readiness state
  - a one-line “what happens next” summary

What is removed or reduced:
- large marketing-style introductory text
- separate “demo sequence” storytelling block
- long explanatory paragraphs in the middle of the form

### Dashboard

The dashboard becomes a live operations workspace centered on the current action.

Above the fold:
- employee name
- overall run status
- current service
- current step
- blocker or next action if needed

Primary rule:
- if a blocker exists, it becomes the dominant top module
- if no blocker exists, the active service summary becomes dominant

Secondary areas:
- service cards below the fold or lower on the page
- completion summary in a secondary panel
- audit log behind a collapsible section or compacted lower module

The page should answer:
- what is happening now
- does anything need me
- what has finished

### History

The history page keeps the same data, but shifts from narrative cards to enterprise run records.

Each run entry should emphasize:
- employee
- status
- created time
- services count
- handoff status
- dashboard action

Agent details remain available, but visually subordinate.

## Visual System

### Typography

Recommended fonts:
- Primary UI font: `IBM Plex Sans`
- Secondary metrics font: `IBM Plex Mono`

Typography changes:
- reduce heading scale
- reduce display-style weight
- use denser enterprise label hierarchy
- reserve mono for timestamps, durations, and technical values only

This creates a more structured, operational tone than the current `Manrope` system.

### Layout Language

The interface should feel closer to enterprise admin software:
- smaller radii
- flatter cards
- tighter spacing
- more grid alignment
- less decorative motion

The design should be visually inspired by enterprise dashboards, including some Ant-style restraint, but not mimic Ant component shapes mechanically.

### Color and Surfaces

The light theme becomes the primary identity.

Changes:
- remove page glows and decorative background atmosphere
- reduce dramatic shadows
- keep neutral off-whites, slate borders, restrained blue-gray surfaces
- use status colors as accents rather than full-panel spectacle

Dark mode can remain supported, but it should not define the product’s personality.

### Motion

Motion should support orientation only:
- subtle route entrance
- blocker appearance
- service-state transitions

Remove decorative energy from page chrome and large cards.

## Component Strategy

### Header and Shell

The global shell in `frontend/src/routes/__root.tsx` should feel more like an enterprise console:
- quieter brand block
- more restrained nav styling
- less “designed for HR teams” marketing copy
- cleaner top bar spacing

### Runtime Configuration

The runtime card should stop behaving like a feature explainer and start behaving like an admin settings module:
- compact summary at rest
- collapsible configuration section
- short direct labels
- no mock-mode messaging in the redesign direction

### Intake Form

The form should feel like an internal system:
- grouped sections
- minimal instructional text
- compact validation messaging
- summary panel instead of an oversized preview area

### Agent Cards

The `AgentCard` should be simplified from a story card to an operational status widget:
- less theatrical “task deck” treatment
- more direct current-step emphasis
- compact recent completions
- cleaner service-state presentation

### Blocker Notification

The blocker card should become the strongest decision surface on the page:
- direct title
- concise reason
- clear action buttons
- optional screenshot below, not competing with the decision

### Audit Log and Completion

These components should remain available but become secondary:
- compact cards
- reduced copy
- collapsible or lower visual priority

## Content Rules

Across the app:
- default to one sentence per panel
- do not stack multiple explanation blocks above the main action
- use operational labels instead of promotional language
- hide secondary explanation behind expansion or lower-page placement

Examples of preferred tone:
- `Run status`
- `Current service`
- `Needs review`
- `Selected services`
- `Runtime settings`

Avoid:
- `Current story`
- `How the demo works`
- `What appears next`
- long “why this matters” copy on task screens

## Success Criteria

The redesign succeeds if:
- a non-technical HR user can locate the next action within a few seconds
- the onboarding page feels like one form, not multiple products on one page
- the dashboard feels like a work console, not a product narrative
- the history page feels like a run ledger
- the app visually reads as enterprise HR software instead of an AI startup UI

## Verification Strategy

This redesign needs both subjective and objective checks.

Objective:
- `npm run type-check`
- `npm run build`
- update or add Vitest coverage for simplified layouts and key ordering behavior

Manual:
- verify light theme first
- test desktop and narrow mobile widths
- confirm the first visible action on `/onboard`
- confirm blocker-first ordering on `/dashboard/$runId`
- confirm cleaner run scanning on `/history`

## Risks

- Over-simplification can hide too much system context if collapsible sections are too aggressive.
- Reducing ornament without improving hierarchy could make the app feel plain instead of enterprise.
- Some existing tests may depend on current copy or layout structure and will need adjustment.

## Follow-On Work

After this redesign pass:
- re-evaluate the landing page separately from operational routes if a stronger submission-marketing page is still needed
- revisit the runtime settings experience after the Nova-only runtime changes are implemented
