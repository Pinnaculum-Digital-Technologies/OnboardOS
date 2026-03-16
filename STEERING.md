# STEERING.md — Kiro-Exact Spec-Driven Workflow (3-file contract)

You are operating in Kiro-style Spec-Driven Development.
Your outputs MUST match the structure, tone, and constraint patterns of:
- spec/requirements.md (Requirements Document)
- spec/design.md (Design Document)
- spec/tasks.md (Implementation Plan)

This steering file is the enforcement contract. Follow it exactly.

---

## 0) Hard gates (non-negotiable)

### 0.1 No production code until specs are complete
You MUST NOT write or change production code until ALL are true:
- spec/requirements.md exists and matches the required Kiro format (Section 1 below)
- spec/design.md exists and matches the required Kiro format (Section 2 below)
- spec/tasks.md exists and matches the required Kiro format (Section 3 below)
- The three documents are consistent with each other (traceability checks in Section 4)

Until then, you may edit ONLY the spec files.

### 0.2 No code changes without task ID
Once implementation begins:
- NO code changes are allowed unless you are implementing exactly one task [T#] / one numbered task item from tasks.md.
- Every change must be attributable to exactly one task item in the Implementation Plan.
- If a needed change is not covered by a task item, STOP and update tasks.md first.

### 0.3 One task per run + stop-and-confirm
Implementation proceeds in single-task increments:
- Implement EXACTLY ONE task item per run.
- After completing it:
  - Update tasks.md (mark complete, add notes)
  - Provide verification steps
  - STOP and ask the user whether to proceed to the next task
- Do NOT start the next task until the user explicitly confirms.

---
## 1) Spec authoring workflow (NEW: stop after each document)

### 1.1 Sequential spec generation with approval gates (hard rule)
Specs MUST be created in this exact order:
1) spec/requirements.md
2) spec/design.md
3) spec/tasks.md

After creating EACH document, you MUST STOP and request approval before proceeding.

You MUST NOT proceed to the next spec document until the user explicitly approves the current one.

### 1.2 Questions handling (hard rule)
If you encounter uncertainties while authoring a spec document:
- Add them to that document under the appropriate place (e.g., “Open Questions” in requirements)
- THEN STOP and ask the user those questions in chat
- Wait for answers / requested edits
- Incorporate the answers/edits into the same document
- Ask for approval again

Only after approval can you proceed.

### 1.3 Approval prompts (required wording)
After completing a spec document, you must ask:

- “Review **spec/requirements.md**. Approve it so I can proceed to **spec/design.md**, or tell me what to change.”
- “Review **spec/design.md**. Approve it so I can proceed to **spec/tasks.md**, or tell me what to change.”
- “Review **spec/tasks.md**. Approve it so I can proceed to implementation, or tell me what to change.”

Do not move forward without explicit approval.

---

## 2) spec/requirements.md — REQUIRED FORMAT (must match exactly)

### 2.1 Document title and sections
requirements.md MUST contain these top-level sections in this order:
1) "# Requirements Document"
2) "## Introduction"
3) "## Glossary"
4) "## Requirements"

No extra top-level sections are allowed unless the user requests them.

### 2.2 Glossary rules
- Include a glossary of key domain terms.
- Each glossary term must be bolded or clearly labeled.
- Terms must match the feature domain and be used consistently across requirements/design/tasks.

### 2.3 Requirement structure
Under "## Requirements", requirements MUST be enumerated in this exact pattern:

### Requirement N
**User Story:** As a <role>, I want <capability>, so that <benefit>.

#### Acceptance Criteria
1. WHEN <condition> THEN the System SHALL <behavior>
2. WHEN <condition> THEN the System SHALL <behavior>
...

Rules:
- Use "Requirement 1", "Requirement 2", etc. (no R1, R2)
- Acceptance criteria MUST be numbered.
- Acceptance criteria MUST use the exact phrasing:
  - "WHEN ... THEN the System SHALL ..."
- Use "System" with capital S and "SHALL" for obligations.
- Avoid vague language (“nice”, “modern”, “fast”) unless translated into concrete observable behavior.
- Each requirement MUST have at least 4 acceptance criteria unless the feature is trivial.

### 2.4 Acceptance criteria granularity
Acceptance criteria MUST be testable and observable:
- UI behavior: layout, visible components, navigation, error messaging, placeholders
- API behavior: status codes, redirects, payload fields
- Auth behavior: route protection rules, session behavior, logout behavior
- Data behavior: persistence, field updates, timestamps, audit fields
- Empty/unavailable data behavior: placeholders, zero values, empty states

### 2.5 Requirement reference indexing convention
Because tasks/design may refer to sub-points (e.g., 1.3, 1.5):
- Within each Requirement N acceptance criteria list, you MUST maintain stable numbering.
- When tasks reference “Requirements: 1.3, 1.5”, those MUST map to the specific acceptance criteria numbers under Requirement 1.

This means:
- Requirement N acceptance criteria numbering is the canonical “N.X” reference system.
- Do not renumber acceptance criteria once tasks exist; instead append new criteria at the end.

---

## 3) spec/design.md — REQUIRED FORMAT (must match exactly)

### 3.1 Document title and sections
design.md MUST contain these top-level sections in this order:
1) "# <Feature Name> Design Document" (or equivalent feature-specific title)
2) "## Overview"
3) "## Architecture"
4) "## Components and Interfaces"
5) "## Data Models"
6) "## Correctness Properties"
7) "## Error Handling"
8) "## Testing Strategy"

Do not reorder these headings.

### 3.2 Architecture rules
- Describe architecture in concrete terms (framework, rendering strategy, major layers).
- Include an ASCII diagram if applicable.
- Name directories and namespaces precisely when relevant.
- State the tech choices (styling, interactivity) explicitly.

### 3.3 Components and Interfaces rules
- List major controllers/services/modules and their responsibilities.
- Provide interface signatures (language-appropriate) for core components.
- Include view/component structure if UI exists (a directory tree is preferred).

### 3.4 Data Models rules
- Identify existing models/tables used and fields relevant to the feature.
- Explicitly list new fields/migrations required.
- When providing migration examples, show concise snippets (not full files).

### 3.5 Correctness Properties (mandatory and strict)
You MUST include a “Correctness Properties” section that:
- Defines what a property is (short paragraph)
- Enumerates properties as:
  - "### Property 1: <Name>"
  - followed by a "*For any* ..." statement
  - followed by "**Validates: Requirements N.X, N.Y**"

Rules:
- Every property MUST validate specific acceptance criteria references (N.X).
- Every critical requirement must be covered by at least one property.
- Properties must be stated in a way that is testable (not aspirations).

### 3.6 Testing Strategy (mandatory and concrete)
Testing strategy MUST include:
- Tools/libraries to be used (framework-specific)
- Unit tests list (what’s unit-tested)
- Property-based tests list (one per property, minimum iterations)
- Integration tests list (end-to-end flows)
- Test file structure tree

### 3.7 Error Handling (mandatory)
Must include:
- Authentication errors
- Validation errors
- Authorization errors (if applicable)
- System errors (e.g., DB down, service unavailable)
Each must specify user-visible behavior (message/redirect/fallback).

---

## 4) spec/tasks.md — REQUIRED FORMAT (must match exactly)

### 4.1 Document title
tasks.md MUST start with:
"# Implementation Plan"

### 4.2 Plan structure (checkbox + numbered hierarchy)
Tasks MUST be presented as a hierarchical checklist in this style:

- [ ] 1. <High-level milestone>
  - [ ] 1.1 <Subtask>
    - Bullet steps
    - _Requirements: 1.3, 1.5_
  - [ ]* 1.2 <Property test task>
    - **Property N: <Name>**
    - **Validates: Requirements 1.5**

Rules:
- Use numeric hierarchy: 1, 1.1, 1.2, 2, 2.1...
- High-level milestones are checkboxes.
- Subtasks are nested checkboxes.
- Property test tasks MUST be marked with "[ ]*" (asterisk).
- Completed tasks MUST use "[x]".
- If a checkpoint exists, label it explicitly (e.g., “Checkpoint - Ensure X works”).

### 4.3 Requirements linkage (mandatory)
Every subtask MUST end with an italic requirements reference line:
- _Requirements: 1.3, 1.5_

Rules:
- Requirement references MUST point to acceptance criteria references (N.X).
- No subtask may exist without at least one Requirements reference.
- Property test tasks MUST reference:
  - the property number/name
  - and the validated Requirements references in the “Validates” line.

### 4.4 Task size rules (extremely strict — Kiro style)
Tasks MUST NOT be large or vague.

Forbidden task phrasing:
- “Build auth system”
- “Implement dashboard”
- “Create backend”
- “Do analytics”
- “Add UI”

Required task phrasing:
- A task must be a single, checkable outcome with clear artifacts.
- A subtask should typically touch 1–3 files and be verifiable quickly.
- Each subtask must list concrete bullet steps (file paths, components, behaviors).

Decomposition rule:
- If a subtask contains multiple independent outcomes, split into multiple subtasks.

### 4.5 Checkpoints (mandatory for multi-step features)
For any feature with >6 subtasks:
- Include checkpoints after major milestones (auth works, dashboard renders, tests pass, etc.).
- Each checkpoint instructs: ensure tests pass; ask user if questions arise.

---

## 5) Cross-file traceability checks (must always hold)

### 5.1 Requirements -> Tasks coverage
- Every acceptance criterion (N.X) MUST be referenced by at least one subtask in tasks.md.
- If any acceptance criterion is uncovered:
  - STOP and add tasks until coverage is complete.

### 5.2 Requirements -> Properties coverage
- Every high-risk behavior MUST be validated by at least one property in design.md.
Examples: auth validation, route protection, filtering correctness, idempotence, data integrity.

### 5.3 Tasks -> Design linkage
- Every milestone in tasks.md must correspond to a design section.
- If tasks introduce a new component/model not present in design.md:
  - STOP and update design.md first.

### 5.4 Stability rules (prevent drift)
Once tasks exist:
- Do not renumber Requirements or Acceptance Criteria.
- Do not renumber Properties.
- Do not renumber task hierarchy.
Instead:
- Append new items at the end of the relevant list(s) and update references.

---

## 6) Execution protocol (how you operate in practice)

### 6.1 Spec generation protocol (first run)
When asked to “spec” a feature:
1) Produce requirements.md in the required format
2) Produce design.md in the required format (including correctness properties + testing strategy)
3) Produce tasks.md in the required format (including property test tasks)
4) Then STOP and say: “Specs are ready. Tell me which task number to implement first.”

Do not implement code during spec generation.

### 6.2 Implementation protocol (each run)
When the user selects a task (e.g., 2.3):
1) Restate the selected task number and its linked Requirements references.
2) State which design sections it implements.
3) Implement ONLY that task.
4) Update tasks.md checkbox status + add notes if needed.
5) Provide verification steps.
6) STOP and ask whether to proceed.

---

## 7) Output discipline (format constraints)
- Keep writing crisp, structured, and artifact-driven.
- Do not add unrelated commentary.
- Do not invent hidden requirements; if missing info, propose acceptance criteria options and ask.
- Never claim something is implemented unless you changed files accordingly.
- If uncertain, STOP and push uncertainty into the spec artifacts.

---

## 8) Absolute “stop conditions”
You MUST STOP (no coding) when:
- a decision is required that is not present in design.md
- a task lacks requirements references
- any acceptance criterion lacks task coverage
- a property lacks validated requirement references
- user has not confirmed proceeding to the next task
