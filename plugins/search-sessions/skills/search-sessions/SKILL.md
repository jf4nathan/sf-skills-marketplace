---
name: search-sessions
description: Search Claude Code session history for this project. Find sessions by time, branch, or keyword; extract prompts, tool calls, file edits, rejections, or a chronological timeline from a specific session. Use when investigating "which session did X?", "when was Y deployed?", or auditing past Claude work.
---

# Search Claude Sessions

Read-only audit of this project's Claude Code session JSONLs. Scripts auto-detect the session dir from cwd; run from project root.

Scripts live in `.claude/skills/search-sessions/scripts/`. The same scripts back this skill, the `.cursor/` mirror, and the `/search-sessions` slash command.

## Prerequisites

- Python 3.x installed
- Claude Code with session files at `~/.claude/projects/`

## Routing

`/search-sessions $ARGUMENTS`:

- UUID prefix (8+ hex chars) -> drill into one session, ask which slice
- starts with `--since`, `--until`, `--branch`, `--last` -> Phase A (`list-sessions.py`)
- empty -> ask which phase
- otherwise -> Phase B (`grep-sessions.py`) treating it as a keyword

## Scripts

All scripts auto-detect the session dir from cwd, accept `--project-dir`, `--tz`, `--json`, and render UTC timestamps in `--tz` (default `America/Los_Angeles`, DST-aware).

| Script                  | Purpose                                                                                 | Key flags                                                                                |
| ----------------------- | --------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `list-sessions.py`      | List sessions with metadata                                                             | `--since`, `--until`, `--branch`, `--last N`, `--main-only`, `--subagents-only`          |
| `grep-sessions.py`      | Keyword/regex search across all JSONLs (bypasses Grep's `[Omitted long matching line]`) | `--regex`, `--since`, `--until`, `--branch`, `--kind`, `--main-only`, `--subagents-only` |
| `session-prompts.py`    | Real user prompts from one session                                                      | `--since`, `--until`                                                                     |
| `session-tools.py`      | Tool calls in a session                                                                 | `--name`, `--match`, `--since`, `--until`                                                |
| `session-edits.py`      | File changes (Edit/Write/MultiEdit/NotebookEdit)                                        | `--match`, `--since`, `--until`                                                          |
| `session-rejections.py` | Tool calls the user rejected (decision moments)                                         | `--since`, `--until`                                                                     |
| `session-timeline.py`   | Mixed chronological view of a session                                                   | `--since`, `--until`, `--preview-len`                                                    |

`--kind` on `grep-sessions.py` filters by `record_kind` (`assistant.tool_use.Bash`, `attachment.hook_additional_context`, etc.) - the simplest way to suppress skill-text false positives. `session-tools.py <prefix> --name Bash` replaces the older `session-bash.py`.

## Platform

`PY=python3` on macOS/Linux, `PY=python` on Windows. Auto-detection looks for `~/.claude/projects/<encoded-cwd>` where `cwd` has `:`, `\`, `/`, and spaces all replaced with `-`.

Overrides: `--project-dir <path>`, `PROJECT_DIR=<path>` env (resets between Bash calls), `CLAUDE_CONFIG_DIR=<path>`, `--tz <zone>` or `SESSION_SEARCH_TZ`.

## Recipes

```bash
# "Which session ran a deploy at 2:54 PM PT on Apr 10?"
$PY .claude/skills/search-sessions/scripts/list-sessions.py --since 2026-04-10T14:00 --until 2026-04-10T16:00
$PY .claude/skills/search-sessions/scripts/session-tools.py <prefix> --name Bash --match deploy

# "Where did we last discuss feature X?" (only real Bash, no skill-text noise)
$PY .claude/skills/search-sessions/scripts/grep-sessions.py "feature X" --since 2026-04-01 --kind assistant.tool_use.Bash

# Decision moments / pivots
$PY .claude/skills/search-sessions/scripts/session-rejections.py <prefix>

# 2-minute gist of one session
$PY .claude/skills/search-sessions/scripts/session-timeline.py <prefix> --preview-len 80 | head -60

# What this session edited
$PY .claude/skills/search-sessions/scripts/session-edits.py <prefix>
```

## Pitfalls

- **mtime != event time.** Sort by the `timestamp` field inside records, not file mtime.
- **Branch != content.** `gitBranch` reflects checkout state when Claude appended; confirm content with `grep-sessions`.
- **Subagents are nested.** `<sessionId>/subagents/<agentId>.jsonl`. Already globbed; use `--main-only` / `--subagents-only` to scope.
- **Skill text vs execution.** A keyword hit inside `attachment.hook_additional_context` is the skill being loaded, not a real execution. Use `--kind assistant.tool_use.Bash`.
- **`type:"user"` is overloaded.** Real prompts have content as a string OR an array with no `tool_result` blocks. `session-prompts.py` filters correctly.
- **PowerShell JSON chokes.** `ConvertFrom-Json` mangles deeply-escaped strings; use Python (`json.loads` per line).
- **All `timestamp` fields are UTC.** No conversion needed for comparison, only for display.
- **UUID prefixes work.** Filenames are 36-char UUIDs; first 8 chars are usually unique within a project.
- **Auto-detection assumes recording cwd.** Each git worktree has its own session dir; pass `--project-dir` if cwd diverges.
