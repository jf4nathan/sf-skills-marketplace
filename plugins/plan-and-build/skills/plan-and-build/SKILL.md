---
name: plan-and-build
description: Plan and build a Salesforce solution end-to-end - from a story or description through codebase research, solution design, implementation, code review, deploy, and UAT. Use when the user wants to go from a story or feature request all the way to deployed code in one workflow. Combines planning rigor with agent-powered implementation.
---

# Plan & Build Salesforce Solutions

End-to-end workflow: story/ticket intake, SF metadata research, solution design, implementation, code review, deploy to dev org, and UAT generation.

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated to your dev org
- Git with an active branch for this feature
- A story or requirements description to build from
- Project documentation available (object model, integration notes, etc.)

## Philosophy

Stories are often written by business users who don't know the technical landscape. Treat story content as directional, not authoritative:

- **Trust but verify**: The story describes intent, but the codebase is the source of truth
- **Do your homework**: Before asking questions, exhaust what you can learn from code
- **Fill gaps proactively**: If you can figure it out from the codebase, don't ask
- **Question assumptions**: Business users may reference things that don't exist or use wrong terminology

## References

- `references/examples.md` - Solution templates (if it exists, read it; otherwise use the template structure in Phase 4)
- `references/learnings.md` - Accumulated org knowledge (if it exists, read first; append new discoveries after)

## CLI Usage

**Planning phases (1-4):** Read-only `sf` commands only: `sf org list`, `sf data query` (SELECT only), `sf config get`, `sf org display`, `sf sobject describe`, `sf project retrieve start`.

**Build phases (5-7b):** Full `sf` commands allowed, including `sf project deploy start`. Always deploy only changed files.

---

## Phase 1: Input, Branch, & Metadata Sync

### 1a. Determine Input

The user provides either:

- **A story ID** (e.g., `sc-12345`, `PROJ-42`, or a plain integer) - fetch from your project management tool in 1b
- **A description** - use directly, skip 1b

### 1b. Fetch Story Details (only if story ID provided)

Fetch the story from your project management tool (Shortcut, Linear, Jira, etc.). Extract: name, description, type, labels, epic/milestone, tasks, comments, related stories.

If the story belongs to an epic or parent, fetch that too for broader context.

**External docs:** Scan description and comments for URLs to Google Docs, Confluence, Notion. If found, list them and ask the user to paste key content. Do NOT proceed to research until you have this context.

### 1c. Pull Source Thread (when story has a linked discussion)

Stories created from Slack or other messaging tools often carry follow-up clarification in the thread - field placement, required-ness, scope qualifiers, additional stakeholders, screenshots or mockups - that never makes it into the story body. Pulling it here eliminates a round of Phase 3 clarifying questions.

**Skip if:**

- Story description has no source thread link
- Only a description was provided (no story ID)
- The messaging tool is not available in the running session
- Thread is private and the running identity returns an access error (log and move on; do not prompt the user)

**Workflow:**

1. Extract the channel/room and thread identifier from the story description
2. Read the thread using your available messaging tool MCP
3. Extract anything that would otherwise become a Phase 3 question - field placement, required-ness, scope qualifiers, "actually let's do X" reversals, additional approvers, linked screenshots or mockups
4. Cite the thread in the plan's Context section so reviewers can trace back
5. If the thread materially contradicts the story body, the thread wins - flag the precedence in the plan's Context section so the reconciled scope is visible

### 1d. Branch Decision

Decide whether the work should happen in an isolated feature branch before retrieving metadata or writing any files. Ask with a default; don't re-prompt this decision later in the skill.

**Auto-skip (no question) if any of:**

- Only a description was provided (no story ID) - proceed on current branch
- Already on a story-specific feature branch
- The story is clearly a single-line tweak, a chore, or a live data op

**Otherwise**, evaluate the branch triggers against the story:

- Story-tied (yes - we have a story ID)
- Likely to touch >1 file or take >1 commit (default yes for plan-and-build scope)
- Current checkout has uncommitted unrelated changes (`git status --porcelain`)
- Parallel work in flight (open PR awaiting review, another active branch)

Present the decision with "create feature branch" as the recommended option:

```
Question: "Set up an isolated feature branch for this story?"
Options (single-select):
1. Yes, create feature branch (Recommended)
2. No, stay on current branch - for small or chore-scoped changes
3. Already on a feature branch for this story - proceed here
```

If the user creates a new branch, update your story/ticket to In Progress in your project management tool before continuing.

### 1e. Retrieve Latest Metadata

```bash
sf org display --target-org YOUR_PROD_ORG
sf project retrieve start --manifest package.xml --target-org YOUR_PROD_ORG --wait 30
```

Replace `YOUR_PROD_ORG` with your production org alias. If retrieval fails, report the error and ask how to proceed.

### 1f. Meeting Notes Context Lookup

Decisions often happen on recorded calls and never make it into the story text. Before moving to codebase exploration, check for meeting recap emails or notes that may contain relevant requirements or rationale.

**Skip this sub-step if:**

- Only a description was provided (no story ID)
- The story is clearly trivial (typo fix, single-field rename, obvious one-liner)
- The story description is already highly detailed and self-contained
- No meeting recording tool (Fathom, Gong, Otter, etc.) is configured

**Workflow:**

1. Derive 1-3 keywords from the story: story name, stakeholder names, object/feature nouns. Skip generic SF terms ("Lead", "Opportunity") unless paired with a modifier (e.g., "Lead merge", "Opportunity stage").

2. Search your email or meeting tool for recaps matching these keywords (max 2-3 searches). Use phrase-matching where available.

3. Zero hits: silently skip and proceed to Phase 2. Do not prompt the user.

4. Hits found: present candidates to the user as a numbered list:

   ```
   Found N potentially relevant meeting recaps. Pull full summaries?
   1. <Meeting Title> - <Date> - <link>
   2. ...
   0. None / skip
   ```

5. For chosen meetings, fetch the summary via your meeting tool's API. Append returned content to the planning context.

6. Log sources in the plan's Context section so reviewers can trace back: `Meeting recap: <Title> (<Date>)`.

---

## Phase 2: Codebase Exploration

**Before asking any clarifying questions**, investigate the codebase using parallel agents.

### 2a. Load Existing Knowledge

If `references/learnings.md` exists, read it first. Skip investigating things already documented there.

### 2b. Query Project Documentation

Before starting, search your project documentation for relevant context on the key concepts from this story. This includes:

- Object model documentation (field categories, relationships, automation chains)
- Integration documentation (which fields are owned by external systems, sync behavior)
- Architecture decisions (execution paths, design patterns in use)

Use documentation findings to:

- Skip redundant codebase searches (if docs already cover the field list, permissions model, or automation chain)
- Focus code explorer agents on gaps or areas not yet documented
- Identify related objects/automations the story didn't mention

### 2c. Extract Keywords

From the story/description and documentation findings: object names, field names, automation names, integration names, business terms.

### 2d. Launch Code Explorer Agents

Launch 2-3 code-explorer agents in parallel. Give each agent a different focus area with SF-specific search targets:

**Agent 1 - Object & Field Analysis:**

> "Investigate the Salesforce metadata for [keywords]. Trace object definitions, field metadata, validation rules, and record types in `force-app/main/default/objects/`. Check field dependencies, picklist values, and existing calculated fields. Return the 5-10 most important files."

**Agent 2 - Automation & Flow Analysis:**

> "Map existing automations related to [keywords]. Check flows in `force-app/main/default/flows/`, triggers in `triggers/`, and Apex classes in `classes/`. Trace execution paths and identify what fires on record create/update. Return the 5-10 most important files."

**Agent 3 (if needed) - Permissions & Layout Analysis:**

> "Analyze permission sets in `force-app/main/default/permissionsets/`, page layouts in `layouts/`, and FlexiPages in `flexipages/`. Map who can see/edit what. Return the 5-10 most important files."

After agents return, **read all key files they identified** to build deep understanding.

### 2e. Query Production Data

Query production for example records using `--target-org YOUR_PROD_ORG --json`. Count records, sample data, hunt for edge cases with null values or unexpected field combinations.

### 2f. Compile Findings

Confirmed facts, discovered context, contradictions with story, remaining unknowns, data insights.

### 2g. Update Learnings

If `references/learnings.md` exists, append new discoveries. If it doesn't exist, create it.

---

## Phase 3: Clarifying Questions

### 3a. Identify Gaps

Check for missing context that cannot be answered from code:

- Business intent: why this matters, what success looks like
- Edge case behavior: what should happen in ambiguous scenarios
- Design choices: when there are multiple valid technical approaches

Do NOT ask about things you can find in the codebase.

### 3b. Present Findings and Ask

Present research findings first, then ask remaining questions. Make options concrete based on your research. Include trade-offs in option labels. Add an "Other" escape hatch.

**Stop** if critical decisions remain. Wait for answers. If research answered everything, proceed directly to solution design.

---

## Phase 4: Solution Design & Plan Doc

### 4a. Design the Solution

**Scale the plan to complexity:**

- **Simple** (single field, minor validation rule): Problem + Approach + Components + Implementation (2-3 steps)
- **Medium** (new flow, multiple fields): Full template below
- **Complex** (multi-object automation, integrations): Full template + additional sections

**Core sections:**

1. **Problem** - One sentence
2. **Approach** - 2-3 sentences on what we're building and why
3. **Components** - Table or list of what's created/modified. For new fields, include label, API name, type, help text, and FLS tier.
4. **Implementation** - Numbered steps, practical
5. **Risks** - Real risks, not filler
6. **UAT / Acceptance Criteria** - High-level testing approach and pass/fail criteria. Include a visibility/behavior matrix where applicable. Cover: expected behavior by scenario, validation rule enforcement, regression checks, and edge cases.
7. **Open Questions** - What still needs stakeholder input

Optional: **Data** section for backfill needs, volume concerns, production query anomalies.

Follow your project's field development conventions (labels, help text, FLS tiers, history tracking) when specifying new fields.

### 4b. Write the Plan

If a story ID was provided, check `.docs/plans/drafts/` for existing plans for this story. If found, ask if the user wants to revise or start fresh.

Save to `.docs/plans/drafts/` (create if needed):

- With story ID: `<story-id>-<slug>-<6-char-guid>.md`
- Without: `<slug>-<6-char-guid>.md`

Prefix the filename with the creation date: `YYYY-MM-DD-<story-id>-<slug>-<6-char-guid>.md`.

### 4c. Review

> "Here's the draft plan. Review it and let me know if anything needs adjusting before we proceed to implementation."

---

## GATE 1: Plan Approval

**Stop here.** Do not proceed to implementation until the user explicitly approves the plan. This gate is mandatory.

---

## Phase 5: Architecture Blueprint

After plan approval, translate the solution design into a concrete implementation blueprint.

Launch 2-3 code-architect agents in parallel. Each gets the approved plan plus codebase context from Phase 2, but with a different focus:

**Agent 1 - Minimal changes:** Smallest change set, maximum reuse of existing patterns
**Agent 2 - Clean architecture:** Best maintainability, elegant abstractions
**Agent 3 - Pragmatic balance:** Speed + quality tradeoff

Each agent should produce:

- Specific files to create/modify with detailed change descriptions
- Build sequence (what order to implement)
- Data flow from entry points through transformations
- Error handling and edge case considerations

Review all approaches, form your recommendation, and present to the user with trade-offs. **Ask which approach they prefer** before implementing.

---

## Phase 6: Implementation

**DO NOT START WITHOUT USER APPROVAL of the architecture approach.**

**Branch check**: Before writing any files, confirm a feature branch is active for this story. If the task is story-tied and no feature branch was set up in Phase 1d, pause and create one now. Do not write implementation files on the main branch.

1. Read all relevant files identified in previous phases
2. Create a checklist from the chosen architecture's build sequence
3. Implement following the chosen architecture and codebase conventions
4. Update progress as you go
5. Follow your project's conventions (metadata descriptions, flow naming, field help text, etc.)

Follow your project's field development conventions for any new fields:

- Labels: title case, plain English
- API names: follow existing suffix patterns in your org
- Help text: written for the end user, not the developer
- Field-Level Security: grant access explicitly in permission sets; do not rely on profiles alone
- History tracking: enable for fields where audit trail is needed

For flows: follow your org's flow naming conventions, use fault paths, avoid hardcoded IDs.

For Apex: follow your project's trigger handler pattern, write test classes with realistic data, aim for >90% coverage.

---

## Phase 7: Quality Review

Launch 3 code-reviewer agents in parallel:

**Agent 1 - Simplicity/DRY/Elegance:** Check for duplication, unnecessary complexity, readability
**Agent 2 - Bugs/Functional Correctness:** Logic errors, null handling, race conditions, security
**Agent 3 - Project Conventions:** Naming conventions, metadata descriptions, permission sets, help text

Consolidate findings and present highest-severity issues with recommendations. **Ask the user** what to fix now vs. fix later vs. skip.

---

## GATE 2: Deploy Approval

**Stop here.** Ask the user before deploying. Do not auto-deploy. Present a summary of changed files and confirm the target org (your dev org alias, e.g. `YOUR_DEV_ORG`).

---

## Phase 7b: Deploy & UAT

### 7b-1. Deploy to Dev Org

Deploy only changed files to your dev org. Use `--source-dir` for each changed file to avoid deploying unrelated metadata:

```bash
sf project deploy start \
  --source-dir <changed-file-1> \
  --source-dir <changed-file-2> \
  --target-org YOUR_DEV_ORG \
  --wait 10
```

Replace `YOUR_DEV_ORG` with your dev org alias.

After a successful deploy, validate in the dev org before promoting to higher environments. Your CI/CD tool (e.g., Gearset) typically handles promotion from dev through QA/staging to production.

### 7b-2. Offer UAT

After successful deploy, offer to generate executable UAT test scenarios:

> "Deployed to dev. Want me to generate UAT test scenarios against the dev org?"

Do **not** auto-generate UAT scenarios - wait for the user to ask.

---

## Phase 8: Wrap-up

### 8a. Summary

Summarize:

- What was built
- Key decisions made
- Files modified
- Architecture approach chosen and why

### 8b. Offer to Post to Your Project Management Tool (only if story ID provided)

**Important:** Never post to your project management tool without explicit user approval.

Ask if the user wants to post a summary comment on the story. If approved, **condense** before posting:

- Keep: Problem, Approach, Components table, UAT/Acceptance Criteria, Risks
- Drop: XML/code snippets, exact line numbers, step-by-step implementation details, file paths
- Simplify: Collapse implementation steps into brief summaries

If using Shortcut: use `stories-create-comment` with the condensed content. Before posting, scan the condensed content for `#NNN` patterns - `#NNN` is reserved for Shortcut story cross-references only. Rewrite any GitHub PR/issue references to use a full URL or prose without `#` (`PR 331`, not `PR #331`).

### 8c. Reflection & Knowledge Updates

Review what was learned during the build and suggest specific updates to:

- **Learnings** (`references/learnings.md`) - SF-specific discoveries (field behaviors, flow quirks, API gotchas, data patterns)
- **Project documentation** - architecture decisions, integration notes, object model changes
- **Skills** - if a repeatable pattern emerged that could improve this or other project skills

Present each suggestion concretely (what to write, where to write it) and **ask before writing anything**.

---

## Handling Corrections

Throughout any phase:

1. Acknowledge - don't argue, just fix it
2. Log it in `references/learnings.md` (create if needed) under "Corrections"
3. Be specific about what was wrong and what's actually true
