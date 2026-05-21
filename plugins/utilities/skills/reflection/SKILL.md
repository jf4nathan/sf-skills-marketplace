---
name: reflection
description: Analyze the current conversation to extract learnings from user corrections, wrong assumptions, new domain knowledge, and proactive context shared during successful work, then propose generalized CLAUDE.md and rule improvements. Use at the end of a working session to capture lessons learned. Use when the user asks to reflect on the conversation, learn from mistakes, or improve agent guidance.
---

# Conversation Reflection

Analyze the current conversation to identify mistakes, corrections, proactive domain knowledge shared during successful work, and new learnings, then produce a structured report with proposed rule and CLAUDE.md improvements.

## When To Use

- End of a working session to capture lessons learned
- After a conversation with multiple corrections or new learnings
- When the user explicitly asks to reflect, summarize mistakes, or improve agent rules

## Workflow

### Step 1: Scan the Conversation

Review the full conversation history and categorize each significant interaction into one of these buckets:

**Bucket A - User Corrections**: Instances where the user explicitly said the agent was wrong, corrected a claim, or provided the right answer after the agent gave a wrong one.

- Look for phrases like: "no, that's wrong", "actually it's...", "that's not how it works", "incorrect", "not quite"

**Bucket B - Wrong Assumptions**: Instances where the agent made assumptions that turned out to be incorrect, even if the user didn't explicitly call them out. This includes:

- Inferring behavior from names instead of checking actual configuration or code
- Assuming how a system works without verifying
- Guessing at field meanings or object relationships
- Stating something confidently that later proved false

**Bucket C - Dig-Deeper Prompts**: Instances where the user asked the agent to verify, look deeper, or not trust surface-level information. These signal areas where the agent's default behavior was insufficient.

- Look for: "can you check the actual code?", "don't assume", "verify that", "are you sure?", "look at the metadata"

**Bucket D - New Domain Knowledge (from mistakes)**: Facts, patterns, or concepts that emerged from correcting mistakes or wrong assumptions. This includes:

- How specific automations or integrations work internally
- Business logic nuances
- Naming convention traps (e.g., field or variable names that don't match their purpose)
- Team-specific conventions or processes

**Bucket E - Proactive Domain Knowledge (from successful work)**: Knowledge the user shared as context during tasks that completed successfully — not triggered by a mistake. Scan for this even when the conversation had zero errors. This includes:

- Operational context the user provided to explain why a change is needed (e.g., "this function fires on every edit and causes timeouts")
- System behavior explained by the user (e.g., "that field is populated by an external sync, not user input")
- Configuration patterns and their effects
- Debugging patterns the user demonstrated (e.g., "check the automation logs first")
- Relationships between config changes and runtime behavior
- Cause-and-effect knowledge from incident context (e.g., "we set X to 2 but it caused Y, so revert to 1")
- Look for: user explaining context before giving instructions, user describing failure symptoms, user sharing why a previous change didn't work

**Bucket F - Observable Dynamics (for `memory/project_team_people.md`)**: Explicit, observable patterns about how specific colleagues work — neutral and factual, never inferred from tone. Scan for:

- Facts the user stated about a colleague's work style
- Recurring behaviors observed across multiple sessions (not one-off events)
- Terminology or naming conventions a specific person uses
- Handoff, review, or response-time patterns the user named explicitly
- Anti-patterns (do NOT capture): value judgments, speculation about intent, or inferences from tone

**Bucket G - Unplaced References (for `memory/project_known_unknowns.md`)**: Phrases or terms the user used in the session that could not be resolved from existing memory. Scan for:

- Proper nouns (names, product nicknames, internal tools) not recognized at the time
- Acronyms the agent could not expand from memory or CLAUDE.md
- Phrases with definite articles implying shared prior context ("the X thing", "that integration")
- "As we discussed" / "last time" / "you know, the one where..." with no matching memory
- For each entry: capture the exact phrase, the surrounding context, whether a clarifying question was asked in-session, and the user's clarification if given.

### Step 2: Summarize Findings

For **Buckets A, B, C, D** (mistake-triggered items), capture:

1. **What happened**: Brief description of the exchange
2. **What was wrong**: The specific incorrect assumption or error
3. **Root cause**: Why the mistake happened (e.g., "inferred from field name", "assumed standard behavior", "didn't check the metadata")

For **Bucket E** (proactive knowledge), capture:

1. **What happened**: Brief description of what the user explained
2. **What was learned**: The specific operational or domain knowledge
3. **Why it's valuable**: How knowing this in advance would improve future behavior (e.g., "would prevent misdiagnosis", "would allow correct config recommendation")

### Step 3: Generalize Into Rule Improvements

Transform the specific learnings into **generalized guidance** that would prevent similar mistakes across future sessions. The guidance should be:

- **General, not specific**: "Check field metadata to verify behavior" rather than "The XYZ field is populated by an external sync"
- **Actionable**: Written as clear instructions the agent can follow
- **Scoped**: Each improvement should target either project-level or user-level rules based on applicability

**Targeting rules:**

- **Project-level** (`CLAUDE.md` or `.claude/rules/*.md`): Improvements specific to this repository, team's data assets, or domain. Use `CLAUDE.md` for general conventions; create/update a rule file for topic-specific guidance.
- **User-level** (global `~/.claude/CLAUDE.md` or IDE AI rules): Improvements that apply to any project (general investigation habits, analysis discipline).

### Step 3b: Draft Memory Updates (Buckets F and G)

Bucket F and G produce memory-file edits, not rule changes. They are specific facts/references about this workspace, not generalized guidance.

- **Bucket F -> `memory/project_team_people.md` (Dynamics section)**: Draft one bullet per person per observation, in neutral declarative voice. Never infer. If no clear observation, skip.
- **Bucket G -> `memory/project_known_unknowns.md` (Log table)**: Draft one row per unplaced reference: date, exact phrase, context, user's clarification (or `{{unresolved}}`), Count=1, status `open`. If the same reference already has a row, increment Count and surface for promotion per that file's review ritual.

Show drafts in the report. Apply on approval only.

### Step 4: Read Current Rule Files

Before proposing changes, read the relevant files to:

1. Check if similar guidance already exists (avoid duplication)
2. Identify the right section to place new content
3. Match the existing writing style and formatting

Read these files:

- `CLAUDE.md` (project conventions)
- Any relevant `.claude/rules/*.md` files
- Note existing user rules (visible in system context) for deduplication

### Step 5: Produce the Report

Output a structured report with the following sections:

---

#### Report Format

````markdown
# Conversation Reflection Report

## Corrections & Mistakes

| #   | What Happened | What Was Wrong | Root Cause |
| --- | ------------- | -------------- | ---------- |
| 1   | ...           | ...            | ...        |

## Key Learnings (from mistakes)

| #   | Learning | Source (Bucket)                                      | Generalized Principle |
| --- | -------- | ---------------------------------------------------- | --------------------- |
| 1   | ...      | Correction / Assumption / Dig-Deeper / New Knowledge | ...                   |

## Proactive Domain Knowledge (from successful work)

| #   | Context Shared by User | What Was Learned | Why It's Valuable |
| --- | ---------------------- | ---------------- | ----------------- |
| 1   | ...                    | ...              | ...               |

## Proposed Rule Improvements

Number proposals `P1`, `P2`, `P3`, ... in the order they appear. Each gets its own subsection. Targets may be:

- Project CLAUDE.md (`./CLAUDE.md`)
- A project rule file (e.g. `.claude/rules/<name>.md`)
- User-level (global `~/.claude/CLAUDE.md` or IDE AI rules) — present the text for the user to paste manually

### [P1] <target file or "User-Level (paste manually)">

**Section**: [which existing section to add to, or new section name]
**Rationale**: [why this helps]

\```
[ready-to-paste content block]
\```

### [P2] <target file or "User-Level (paste manually)">

(repeat the structure above for each proposal)

## TL;DR

**Corrections found (N):**

1. <one-line fragment, less than a full sentence>
2. ...

**Proposals to apply:**

- [P1] <target> - <one-line fragment>
- [P2] <target> - <one-line fragment>
- ...

Counts: N corrections / N learnings / N proactive / N rule changes / N memory.
Reply with IDs to apply (e.g., "all", "P1,P3", "skip P2").

## Proposed Memory Updates

### project_team_people.md - Dynamics (Bucket F)

| #   | Person | Observation | Source quote/context |
| --- | ------ | ----------- | -------------------- |
| 1   | ...    | ...         | ...                  |

### project_known_unknowns.md - Log (Bucket G)

| #   | Reference | Context | Clarification | Count |
| --- | --------- | ------- | ------------- | ----- |
| 1   | ...       | ...     | ...           | 1     |
````

---

### Step 6: Offer to Apply

The TL;DR ends with the prompt for IDs. Wait for the user's reply, then:

1. Parse the IDs (e.g. `P1,P3`, `all`, `skip P2`, or `none`)
2. For each approved item, apply the change using the Edit or Write tool, sourcing the ready-to-paste block from its detailed subsection
3. For user-level proposals (global CLAUDE.md or IDE rules), present the text for the user to paste manually

If the user requests an adjustment (e.g. `P1 but make it shorter`), present the revised block, get a final go/no-go, then apply.

## Guidelines

- **Do not invent learnings**: Only report actual mistakes, corrections, or knowledge explicitly shared by the user. Do not fabricate incidents or infer knowledge the user didn't provide.
- **A clean conversation is not an empty reflection**: If there were no mistakes, the Corrections section will be empty — but still scan for Bucket E (proactive knowledge). A conversation can be mistake-free and still contain valuable domain knowledge worth capturing.
- **Be honest about severity**: Not every correction is a CLAUDE.md-worthy improvement. Minor misunderstandings or typos are not worth codifying. Focus on patterns that would recur.
- **Deduplicate**: If multiple corrections stem from the same root cause, group them under one improvement.
- **Preserve existing content**: When adding to CLAUDE.md or rule files, append or insert — never remove existing guidance unless it directly contradicts a correction.
- **Match formatting**: Follow the existing markdown style of the target file (headers, bullet styles, code blocks).

## Updating This Skill

When running this skill, update this file with errors, edge cases, improved workflows, and any changes to rule conventions, CLAUDE.md structure, or reflection patterns that affect the workflow.
