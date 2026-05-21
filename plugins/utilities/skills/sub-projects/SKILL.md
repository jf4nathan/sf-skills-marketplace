---
name: sub-projects
description: Decide whether and how to create a sub-projects/ folder for orchestration artifacts (multi-script pipelines, mapping CSVs, integration runbooks, HANDOFF docs, multi-session STATE). Use when starting any non-trivial new work that might produce artifacts outside your main codebase, mid-session when STATE/HANDOFF is needed, when dispatching subagents for work already in sub-projects/, or when naming/renaming a sub-project. Covers the decision rule, scaffold escalation ladder (README -> STATE.md -> HANDOFF.md -> CONVENTIONS.md), the .temp/ boundary, naming conventions, and subagent briefing for sub-project work.
---

# Sub-Projects Folder

## When To Use

- Starting any new piece of work where the work might produce artifacts outside your main source directory (e.g., outside `src/` or `force-app/`)
- Mid-session when you realize the work won't finish today and needs a STATE/HANDOFF doc
- When dispatching a subagent for work that already lives in `sub-projects/`

## The Decision Rule

Ask one question: **"Will this work produce artifacts that don't belong in the main codebase?"**

- **YES - create a sub-project folder.** Examples: numbered `0N_*.py` pipeline scripts, mapping CSVs, integration runbooks, credential rotation notes, vendor-specific docs, review exports, multi-session STATE/HANDOFF docs.
- **NO - no sub-project.** Pure source code changes, config files, tests - even a large bundle - go in the main codebase with descriptions and a ticket. Don't pre-create a folder "just in case."

A sub-project folder lives in `sub-projects/<kebab-case-name>/` (committed to git).

## Trigger Signals (When YES Is Likely)

- **Data-ops pipelines** - multi-script ops touching your system + an external system (APIs, spreadsheets), with CSV/JSON artifacts and a review gate
- **API/system integrations** that need orchestration artifacts outside the main codebase - setup runbooks, credential notes, mapping tables, vendor-specific test data
- **Multi-session work with handoffs** - won't finish today, needs STATE.md so the next session picks up cleanly

If none of these signals are present, default to NO. Pure code builds (even large ones) are NOT a trigger.

## Permission Posture

The agent decides confidently and announces in one sentence:

> "Creating `sub-projects/lead-import/` because this is a multi-script pipeline with a review gate - matches the existing pattern."

Ask first only when project shape is genuinely ambiguous (e.g., could be 1 session or 5; could be code-only or also need a runbook). One question, not a survey.

**Renaming requires asking.** If scope shifts and the folder name no longer fits, ask before renaming. Once artifacts are written, renaming gets noisy: other docs, commit messages, shared links, and ticket comments may reference the old name.

## Adaptive Scaffold

Start minimal. Escalate only when triggered.

| Stage                 | Trigger            | Add                                                                                  |
| --------------------- | ------------------ | ------------------------------------------------------------------------------------ |
| Day 1                 | Always             | `README.md` (ticket link, why, scope, status)                                        |
| Crosses sessions      | Won't finish today | `STATE.md` (active todos, current state)                                             |
| Multi-script pipeline | 3+ working files   | Numbered scripts (`01_*.py`, `02_*.py`, ...) + `output/` folder                      |
| Human review gate     | Reviewer involved  | `HANDOFF-YYYY-MM-DD-*.md` per handoff                                                |
| Artifacts stabilize   | ~10+ artifacts     | `CONVENTIONS.md` + folder split (`source/`, `execution/`, `snapshots/`, `analysis/`) |

Don't pre-create heavy scaffolding. Let the sub-project evolve naturally.

## Day-1 README Template

Required sections:

```markdown
# <Project Name>

<one-line summary>

Ticket: https://app.your-project-tracker.com/story/<ID>

## Scope

<who/what/why, 2-4 bullets>

## Pipeline (or Plan)

<numbered steps or scripts>

## Status

<one paragraph; or "see STATE.md" once it exists>
```

If no ticket exists yet, leave a `Ticket: <pending>` placeholder and ask the user whether to create one.

## Boundary Against `.temp/` and Worktrees

|            | `.temp/`                      | `sub-projects/`        |
| ---------- | ----------------------------- | ---------------------- |
| Committed? | No (gitignored)               | Yes                    |
| Lifespan   | One session                   | Multi-session, durable |
| Purpose    | Throwaway intermediate output | Team-handoff artifacts |

When in doubt: if you'd want a teammate (or future you) to find this in 3 months, it goes in `sub-projects/`. If it's bulk-result CSVs or one-off retrieves, it goes in `.temp/`.

Inside a feature branch or worktree: the sub-project folder is created like any other file and merges back with the rest of the work. Don't create a sub-project on `main` if the work already has a feature branch.

## Naming

- kebab-case: `lead-import-pipeline`, NOT `LeadImportPipeline` or `lead_import_pipeline`
- Descriptive over ticket-slug: `email-backfill` (clear) > `sc-39598` (opaque)
- One folder per concern. Don't nest a related-but-distinct project inside an existing one - give it its own top-level sub-project. Exception: continuation work belongs as a subfolder (e.g., `data-migration/phase-2/`)

## Subagent Briefing

Subagents launched via the `Agent` tool do NOT auto-load this skill. When dispatching a subagent for work that touches an existing sub-project, **inline** the relevant artifact paths in the parent's `Agent` prompt:

1. The sub-project folder path
2. Pointers to README.md, STATE.md, and any open HANDOFF-\*.md
3. Specific artifact paths the subagent should read or write

Example:

> "Continue Phase 2 of the data-migration project. Read `sub-projects/data-migration/phase-2/PLAN.md` first, then `STATE.md` for active todos. Output goes in `sub-projects/data-migration/phase-2/output/`. The build script is `build_master.py`."

A bare pointer to this skill file is NOT enough - subagents need the artifact paths inline.

## Counter-Examples (NO Sub-Project)

These are NOT sub-project candidates - even though they sound sizeable:

- **New API integration** (code changes + config): all source code. Lives in the main codebase with descriptions and a ticket.
- **New data model + tests + migrations**: large code build. Still in the main codebase.
- **One-line bug fix on a feature branch**: chore commit. Definitely not.
- **Investigating a bug across 4 files**: read-only investigation. No artifacts to commit.

The test that distinguishes: do you produce orchestration artifacts (CSVs, runbooks, scripts that operate on records, vendor docs, multi-session handoff state) that don't fit anywhere in the main codebase? If yes, sub-project. If no, no sub-project.

If a pure-code build later spawns a one-time backfill script or a vendor runbook, **that's** when it earns a folder. Don't pre-create.

## See Also

- `CLAUDE.md` "Sub-Projects Folder" - the trigger paragraph that points here
- `CLAUDE.md` "Worktrees - When to Recommend" - parallel decision (when to create a worktree for ticket-tied work)
