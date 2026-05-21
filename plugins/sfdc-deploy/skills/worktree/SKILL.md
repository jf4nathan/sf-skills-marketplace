---
name: worktree
description: Set up an isolated git worktree for working on a feature branch without disturbing the main checkout. Use when starting work on a new story/issue, when the main checkout has unrelated uncommitted changes, or when parallel work is in flight.
---

# worktree

Set up an isolated git worktree linked to a branch or story/issue, so you can work in isolation without affecting the main checkout.

## Prerequisites

- `git` installed
- Access to your repository

## Input

The user provides a branch name, story/issue ID, or a description to use as the branch slug. Examples:

- `feature/my-new-thing`
- `sc-38203` (story ID - generates a branch name from the story title)
- Just a description: "add contact dedup field" (generates a `chore/add-contact-dedup-field` branch)

If your team uses a project management tool with MCP integration, you can look up the story title to auto-generate a branch name. Otherwise, ask the user for the branch name or derive one from the description.

## Branch Naming

**Story branches:** `sc-<id>-<slugified-title>` or `feature/<slug>` (adapt to your team's convention)

**Chore/housekeeping branches:** `chore/<slug>`

Slugify rules:

- Lowercase
- Replace spaces and special characters with hyphens
- Remove consecutive hyphens
- Truncate to ~60 chars max (cut at a word boundary)
- Strip trailing hyphens

Examples:

- Story 38203 "Notification: Deal Moved to Won" -> `sc-38203-notification-deal-moved-to-won`
- Description "Add dedup validation" -> `chore/add-dedup-validation`

**Branch name length:** Keep the full branch name (including prefix) under ~60 characters to avoid filesystem issues on some platforms.

## Workflow

### Step 1: Pre-flight Checks (run in parallel)

```bash
git fetch origin
git worktree list
git status --porcelain
```

Also verify `.worktrees/` directory exists and is in `.gitignore`.

**Dirty tree warning:** If `git status --porcelain` returns output, warn the user they have uncommitted changes in the current checkout before proceeding. Don't block - just inform.

If a worktree already exists for this branch, tell the user and offer to open it instead of creating a new one.

If `.worktrees/` doesn't exist, create it:

```bash
mkdir -p .worktrees
echo ".worktrees/" >> .gitignore
git add .gitignore
git commit -m "chore: add .worktrees to .gitignore"
```

### Step 2: One-Time Machine Setup

#### Windows only

Git on Windows has a 260-character path limit by default. Enable long path support before creating worktrees:

```bash
git config --global core.longpaths true
```

This is a one-time setting per machine. You can skip it on macOS/Linux.

#### If your repo uses git-crypt

If your repo encrypts files with git-crypt, a bare `git worktree add` will fail with `Unable to open key file`. You must stage the git-crypt key in the worktree's gitdir before checkout. See the "git-crypt repos" section below.

### Step 3: Create the Worktree

**Use absolute paths throughout.** The shell's working directory can drift across tool calls; relative paths may create nested worktrees in the wrong location.

First, check whether the branch already exists on remote:

```bash
REPO="$(git rev-parse --show-toplevel)"
SLUG="<branch-name>"    # e.g. sc-38203-notification-deal-moved-to-won
WT="$REPO/.worktrees/$SLUG"

git -C "$REPO" ls-remote --heads origin "$SLUG"
```

Then create the worktree:

```bash
# If branch exists on remote:
git -C "$REPO" worktree add "$WT" "$SLUG"

# If branch does NOT exist (create from origin/qa or origin/main - your team's convention):
git -C "$REPO" worktree add -b "$SLUG" "$WT" origin/qa
```

#### git-crypt repos

If your repo uses git-crypt, use `--no-checkout`, stage the key, then checkout:

```bash
git -C "$REPO" worktree add --no-checkout "$WT" -b "$SLUG" origin/qa

# Get the actual gitdir path (avoids manual construction)
WORKTREE_GITDIR=$(git -C "$WT" rev-parse --git-dir)
mkdir -p "$WORKTREE_GITDIR/git-crypt/keys"
cp "$REPO/.git/git-crypt/keys/default" \
   "$WORKTREE_GITDIR/git-crypt/keys/default"

# Now checkout will succeed
git -C "$WT" checkout HEAD -- .
```

#### Install project dependencies

If your repo has a `package.json`, run `npm install` in the fresh worktree before using any locally-pinned tools. Fresh worktrees lack `node_modules`, and `npx` will silently fall back to upstream packages if you skip this:

```bash
cd "$WT" && npm install --silent
```

### Step 4: (Optional) Update Story State

If your team uses a project management tool with an MCP integration, offer to transition the story to "In Progress" and assign it to the current user. This keeps the sprint board in sync.

Skip silently if:

- The branch is `chore/<slug>` (no story tied)
- The story is already in a started state
- No project management integration is configured

### Step 5: Report

Tell the user:

- Branch name
- Worktree path: `.worktrees/<slug>`
- Branched from: `origin/qa` (or whichever base branch was used)
- Any story state change (if applicable)

Optionally open the worktree in your editor:

```bash
code "$WT"   # VS Code
# or: open "$WT"  # macOS Finder
```

## Cleanup

When the user is done with a worktree (PR merged, work complete):

```bash
REPO="$(git rev-parse --show-toplevel)"
SLUG="<branch-name>"
WT="$REPO/.worktrees/$SLUG"

git -C "$REPO" worktree remove --force "$WT"
git -C "$REPO" branch -D "$SLUG"
git -C "$REPO" remote prune origin
```

The git registration is independent of the directory on disk. If `worktree remove` errors with permission denied, it usually still unregisters. Verify with `git worktree list`, then force-delete the directory:

### macOS / Linux

```bash
rm -rf "$WT"
```

### Windows

File locks (VS Code, file watchers, lingering shells) often block git-bash deletes. PowerShell handles locks better:

```powershell
Remove-Item -Recurse -Force "C:\path\to\repo\.worktrees\<slug>"
git worktree prune
```

## Chore Branches

For housekeeping work with no story ID, use `chore/<slug>`. These follow the same worktree creation procedure. After the PR merges, clean up with the same steps above.

## Troubleshooting

| Symptom                                          | Cause                                               | Fix                                                                                   |
| ------------------------------------------------ | --------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `Unable to open key file`                        | git-crypt key not staged before checkout            | Use `--no-checkout`, copy key to worktree gitdir, then `checkout HEAD -- .`           |
| Worktree path is nested (`.worktrees/X/.worktrees/X`) | CWD was inside a worktree when running `worktree add` | Always use absolute paths with `git -C "$REPO" worktree add "$REPO/.worktrees/..."` |
| `git worktree remove` fails on Windows           | File locks from VS Code, watchers, prior shells     | Use `Remove-Item -Recurse -Force` in PowerShell, then `git worktree prune`            |
| `npx` tool errors after worktree creation        | Missing `node_modules` in fresh worktree            | Run `npm install` in the worktree before using any `npx`-resolved tools               |
| Branch name too long on Windows                  | Path exceeds 260 chars even with longpaths enabled  | Shorten the slug; keep full branch name under ~60 chars                               |
