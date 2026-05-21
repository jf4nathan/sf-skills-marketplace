---
name: commit-and-push
description: Commit files modified in the current session and push to remote. Uses conversation context to stage only relevant files.
---

# commit-and-push

Commit files modified in the current conversation and push to remote. Context-aware: only stages files that were actually discussed or modified during the session.

## Prerequisites

- `git` with access to `origin`
- Changes exist locally

## Workflow

### Step 1: Gather Context (parallel)

Run all of these in parallel - they are independent:

- `git status` - see all untracked, modified, and staged files
- `git diff` (staged + unstaged) - review what actually changed
- `git log --oneline -5` - match recent commit message style
- `git branch --show-current` - confirm current branch

### Step 2: Pre-flight Checks

Before proceeding, verify:

- **Not on main/master**: if so, warn the user and ask if they want to create a branch first
- **Changes exist**: if nothing to commit, tell the user and stop
- **Not detached HEAD**: if so, warn and ask the user how to proceed

### Step 2b: Story State Check (story branches only)

If the current branch matches a story branch pattern (e.g., `sc-<id>-<slug>` or `feature/<id>-<slug>`), and your team uses a project management tool, you may want to check the story state and nudge it to "In Progress" if it's still in "Backlog" or "To Do". This keeps your sprint board in sync with active work.

**Skip silently** if any of:

- Branch is not a story branch (e.g., `chore/<slug>`, `main`, `qa`)
- Project management integration is not configured
- Story fetch fails - degrade silently, don't block the commit

If your team uses Shortcut (Linear, Jira, etc.) and has an MCP integration, you can check the story state here and offer to transition it before committing.

### Step 3: Filter to Session-Relevant Files

Cross-reference changed files against conversation context:

- Files explicitly created, edited, or written during this session
- Files discussed as needing changes

**Do NOT blindly stage everything.** Exclude files not part of the current conversation. If unsure about a file, ask.

### Step 4: Draft Commit Message

Based on the diff content and recent git log style:

- Type prefix: `chore:`, `feat:`, `fix:`, `refactor:`, `docs:`, etc.
- Concise subject line (under 72 chars)
- Optional body for non-trivial changes
- **No `Co-Authored-By` lines** (unless your team's conventions require them)
- **No em dashes** - use hyphens or colons
- If tied to a story, include the story link on its own line at the end
- If your team uses a project management tool, include the story link at the end of the commit body

### Step 5: Confirm with User

Present a single compact block:

```
Branch: feature/xyz -> origin/feature/xyz
Files:  (3 files)
  M  force-app/main/default/objects/Lead/fields/MyField.field-meta.xml
  A  force-app/main/default/objects/Lead/fields/NewField.field-meta.xml
  M  force-app/main/default/layouts/Lead-Lead Layout.layout-meta.xml

Message:
  feat: add NewField and update Lead layout

  Add NewField to Lead object with FLS on relevant permission sets.
  Update Lead layout to include the new field.

  https://your-project-management-tool/story/12345
```

Wait for explicit approval. Adjust if the user requests changes.

### Step 6: Commit and Push

1. `git add` specific files (never `-A` or `.`)
2. Commit with the approved message (use HEREDOC for multi-line)
3. `git push` (add `-u` if branch doesn't track a remote yet)
4. Report: commit hash, branch, and push status

### Step 7: Branch Cleanup (if on a feature branch)

After a successful push, if the work is on a feature branch and the PR has been merged/closed:

1. Switch back to `main` and pull latest
2. Delete the local feature branch: `git branch -d <branch>`
3. Delete the remote feature branch: `git push origin --delete <branch>`
4. Run `git remote prune origin` to clean stale refs

Skip this step if still on `main` or if the branch has an open PR.

## Rules

| Rule              | Detail                                                              |
| ----------------- | ------------------------------------------------------------------- |
| No blind staging  | Never `git add -A` or `git add .` - always stage specific files     |
| No Co-Authored-By | Per repo conventions (unless your team requires it)                 |
| No em dashes      | Use hyphens or colons instead                                       |
| Ask when unclear  | If file relevance or story link is uncertain, ask before proceeding |
| No force push     | Never use `--force` unless the user explicitly requests it          |
| No amending       | Always create new commits, never amend                              |
| Parallel init     | Always run Step 1 commands in parallel                              |
| Branch safety     | Warn before committing directly to main/master                      |
