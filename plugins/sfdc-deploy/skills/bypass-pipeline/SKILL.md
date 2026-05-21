# Bypass Pipeline

Push changes directly to qa, staging, and main via three simultaneous PRs - bypassing the sequential CI/CD pipeline.

## When to Use

- Changes are **not** Salesforce metadata (docs, skills, commands, .gitignore, configs)
- You want all three environment branches updated at once, not sequentially
- User explicitly requests bypassing the pipeline for any change type (including metadata)

## When NOT to Use

- Salesforce metadata changes where the user has **not** explicitly asked to bypass the pipeline - use `/push-through-env` instead
- If the user says "bypass pipeline" or "push to all branches" for metadata, that's explicit enough - proceed

## Prerequisites

- `gh` CLI authenticated
- `git` with access to `origin`
- Changes exist locally (staged, unstaged, or already committed on a branch)

---

## Workflow

### Step 1: Identify Changed Files

```bash
git status --short
git diff --name-only HEAD
```

If Salesforce metadata is detected and the user did **not** explicitly request a bypass, STOP and suggest `/push-through-env`. If the user explicitly asked, proceed.

### Step 1.5: Pre-flight - Cross-Env Sync Check

Before branching from main, check whether main is ahead of qa or staging. If it is, your PRs to those envs will back-flow main's extra commits as a side effect of how GitHub computes diffs against the lower-env base.

```bash
git fetch origin main qa staging
AHEAD_QA=$(git log origin/qa..origin/main --oneline)
AHEAD_STAGING=$(git log origin/staging..origin/main --oneline)
```

If either variable is non-empty, **do not block** - just notify the user before proceeding so they're aware of what's about to flow:

> **Heads up:** main is ahead of qa/staging. Your PRs to those envs will back-flow these commits in addition to your chore changes:
>
> - qa is missing N commits: `<abbrev SHA> <subject>` ...
> - staging is missing M commits: `<abbrev SHA> <subject>` ...
>
> These are typically changes that already merged to main via the regular pipeline and would have back-flowed eventually. Proceed unless any look surprising or unrelated.

Capture this info so it can be surfaced again in the Completion Report (Step 8).

### Step 2: Set Up Branch from Main

Decide whether to work in-place on the current tree or in an isolated worktree before creating the chore branch. Detect state with these checks:

```bash
CURRENT_BRANCH=$(git branch --show-current)   # empty string in detached-HEAD state
IN_WORKTREE=false; [[ "$PWD" == *".worktrees/"* ]] && IN_WORKTREE=true
git fetch -q origin main

# Files touched by commits ahead of origin/main on the current branch.
# Used to test programmatically whether the branch is "related" to the bypass payload.
AHEAD_FILES=$(git log origin/main..HEAD --name-only --format= 2>/dev/null | sort -u | grep -v '^$' || true)
# PAYLOAD_FILES = the file list identified in Step 1.
# Compute the set difference: any AHEAD_FILES entry NOT in PAYLOAD_FILES means
# the branch carries unrelated work and we should worktree.
UNRELATED=$(comm -23 <(printf '%s\n' "$AHEAD_FILES") <(printf '%s\n' "$PAYLOAD_FILES" | sort -u))
```

**`CURRENT_BRANCH = main` always uses Path A. No exceptions.** Do not evaluate Path B conditions when on main - the main checkout must never receive a chore commit directly.

**Use a worktree (Path A)** when any of:

- `CURRENT_BRANCH = main` - **hard requirement**, overrides all Path B conditions
- `CURRENT_BRANCH` is empty (detached HEAD) - treat as unrelated; we'd strand the detached state otherwise
- `UNRELATED` is non-empty - branch has commits touching files outside the bypass payload (story/feature branch with in-progress work)

**Work in-place (Path B)** when `CURRENT_BRANCH != main` AND any one of:

- `IN_WORKTREE = true` - already isolated; don't recurse
- `CURRENT_BRANCH` is a `chore/<*>` branch AND `UNRELATED` is empty AND dirty working tree touches only payload files (or is clean) - branch carries only this payload, committed or not

Branch naming: `chore/<descriptive-name>` in both paths (no story ID unless the user specifies one and the bypass directly advances it).

> **Overhead note:** Path A adds time for `npm install` (required so project-pinned tools resolve via the worktree's own node_modules). The overhead is worth the isolation. If you're tempted to skip it for a five-line tweak, consider whether you should be running `/bypass-pipeline` at all.

#### Path A: Ephemeral Worktree from Main

**Stash the original tree's dirty state (only if dirty)**, tracking the stash ref by name so concurrent or pre-existing stashes can't collide:

```bash
STASH_REF=""
if ! git diff --quiet || ! git diff --cached --quiet || [ -n "$(git ls-files --others --exclude-standard)" ]; then
  STASH_LABEL="bypass-pipeline-temp-$$"
  git stash push -u -m "$STASH_LABEL"
  STASH_REF=$(git stash list | grep -m1 "$STASH_LABEL" | cut -d: -f1)
fi
```

Persist `REPO` and `STASH_REF` (and `WT`, `NAME` below) - Step 7 reuses them. Capture them once; do not recompute.

**Create the worktree:**

```bash
REPO="$(git rev-parse --show-toplevel)"
NAME="<descriptive-name>"           # e.g. docs-update, config-tweak
WT="$REPO/.worktrees/$NAME"
BRANCH="chore/$NAME"

git -C "$REPO" worktree add --no-checkout "$WT" -b "$BRANCH" origin/main
git -C "$WT" checkout HEAD -- .
cd "$WT" && npm install --silent   # if your project has package.json
```

**Bring the bypass payload into the worktree - pick ONE based on where the payload currently lives:**

| Payload location                              | Command                                                     |
| --------------------------------------------- | ----------------------------------------------------------- |
| Committed on the original branch              | `git -C "$WT" cherry-pick <commit-sha>`                     |
| Uncommitted in the original tree (we stashed) | `git -C "$WT" stash apply "$STASH_REF"`                     |
| Specific files on another branch              | `git -C "$WT" checkout <source-branch> -- path/to/file ...` |

`stash apply` (not `pop`) keeps the stash entry intact - Step 7 will pop it back onto the original tree to restore the user's pre-bypass dirty state.

Proceed with Step 3 onward **inside `$WT`**. The original working tree is untouched until Step 7 cleanup.

If your repo uses git-crypt or similar encryption, you will need to stage any encryption keys in the worktree's gitdir before checkout. See the `/worktree` skill for the key-staging pattern.

#### Path B: In-Place from Current Branch

```bash
git stash push -m "bypass-pipeline-temp"  # if dirty working tree
git checkout main && git pull origin main
git checkout -b chore/<descriptive-name>
git stash pop  # if stashed
```

If changes were on a different branch, cherry-pick or checkout the specific files:

```bash
git checkout <source-branch> -- path/to/file1 path/to/file2
```

### Step 3: Commit

Stage only the relevant files (never `git add .`):

```bash
git add <file1> <file2> ...
git commit -m "$(cat <<'EOF'
chore: brief description of changes
EOF
)"
```

Follow repo commit conventions: no Co-Authored-By. Only include a story link if the work directly advances a tracked story.

### Step 4: Push and Create 3 PRs

```bash
git push -u origin <branch-name>
```

Create all three PRs. Use the same title and body for each:

```bash
gh pr create --base qa --head <branch> --title "<title>" --body "$(cat <<'EOF'
## Summary
- bullet points

## Test plan
- [ ] Verify changes render/work correctly
EOF
)"

gh pr create --base staging --head <branch> --title "<title>" --body "<same>"
gh pr create --base main --head <branch> --title "<title>" --body "<same>"
```

**Note:** Your CI/CD tool may auto-close these and create pipeline PRs. That's expected.

### Step 5: Find the Actual PRs

After ~15 seconds, check which PRs are open:

```bash
gh pr list --state open --search "<branch-name>" --json number,title,baseRefName,headRefName
```

Use whatever PRs exist (original or CI/CD-converted).

### Step 6: Check CI and Merge

For each PR, verify checks pass:

```bash
gh pr checks <PR_NUMBER>
```

If all checks pass (or no checks are registered after 30s), merge:

```bash
gh pr merge <PR_NUMBER> --merge --delete-branch=false
```

For the last PR (typically main):

```bash
gh pr merge <PR_NUMBER> --merge
```

Merge all three.

### Step 7: Cleanup

**If Step 2 used Path A (worktree),** return to the main checkout BEFORE any further git commands:

```bash
cd "$REPO"     # $REPO was captured in Step 2 Path A
```

Standard cleanup (both paths):

```bash
git checkout main && git pull origin main
git branch -d <branch-name>
git push origin --delete <branch-name> 2>/dev/null || true
git remote prune origin
```

Remote branch may already be deleted by GitHub - that's fine.

**Path A teardown** - remove the worktree, then restore the user's pre-bypass dirty state:

```bash
git worktree remove --force "$REPO/.worktrees/$NAME"
if [ -n "$STASH_REF" ]; then
  git stash pop "$STASH_REF"
fi
```

On Windows, `git worktree remove` may error with permission denied due to file locks (VS Code, watchers). Confirm with `git worktree list`, then force-delete the directory via PowerShell:

```powershell
Remove-Item -Recurse -Force "C:\path\to\repo\.worktrees\<name>"
git worktree prune
```

**Path B only** - restore the original branch if the user was on one:

```bash
git checkout <original-branch>
```

### Step 8: Completion Report

> **Bypass pipeline complete**
>
> | Env     | PR  |
> | ------- | --- |
> | qa      | #N  |
> | staging | #N  |
> | main    | #N  |
>
> **Files:** `file1`, `file2` (N total)
> **Back-flowed from main into qa/staging:** N commits (or `none`) - list any abbrev SHAs and subjects captured in Step 1.5
> Cleaned up branch `<branch-name>`.

---

## Error Recovery

| Error                               | Fix                                                                                     |
| ----------------------------------- | --------------------------------------------------------------------------------------- |
| Original PRs auto-closed by CI/CD   | Expected - find the pipeline PRs via `gh pr list`                                       |
| Merge conflict on one target        | That target branch has diverged - may need to rebase or create a target-specific branch |
| CI check fails                      | Check the CI/CD error; for docs-only changes this is rare                               |
| Remote branch already deleted       | Expected if GitHub auto-deleted after last merge                                        |

## Per-env peer branches

Use when Step 1.5's divergent-SHA detector returns non-empty for both lower envs.

Create one branch per target env, each rooted at that env's current tip, with the same payload applied on each.

### If your changes are already committed on a working branch

```bash
SHA=<commit-sha-or-range>
for ENV in qa staging main; do
  SUFFIX=""; [ "$ENV" != "main" ] && SUFFIX="--$ENV"
  git checkout -b "chore/<descriptive-name>$SUFFIX" "origin/$ENV"
  git cherry-pick "$SHA"
  git push -u origin HEAD
done
```

### If your changes are untracked new files

```bash
# 1. Stage payload contents
mkdir -p /tmp/bypass-payload
cp path/to/new-file.md /tmp/bypass-payload/

# 2. Move untracked copy out of workdir so checkouts succeed
mv path/to/new-file.md /tmp/bypass-payload/_workdir-copy.md

# 3. Create per-env branches, apply payload, push
for ENV in main qa staging; do
  SUFFIX=""; [ "$ENV" != "main" ] && SUFFIX="--$ENV"
  git checkout -b "chore/<descriptive-name>$SUFFIX" "origin/$ENV"
  mkdir -p path/to/
  cp /tmp/bypass-payload/new-file.md path/to/new-file.md
  git add path/to/new-file.md
  git commit -m "chore: <message>" -q
  git push -u origin HEAD
done
```

### If your changes are modified tracked files (working tree only - not yet committed)

`git checkout <branch> -- files` reads committed content and will silently source the **old** version. Use named stash instead:

```bash
# 1. Stash the payload by name (specific files only)
STASH_LABEL="bypass-payload-$$"
git stash push -m "$STASH_LABEL" path/to/file1 path/to/file2 ...
STASH_REF=$(git stash list | grep -m1 "$STASH_LABEL" | cut -d: -f1)

# 2. Create per-env branches, apply stash, commit, push
for ENV in main qa staging; do
  SUFFIX=""; [ "$ENV" != "main" ] && SUFFIX="--$ENV"
  git checkout -b "chore/<slug>$SUFFIX" "origin/$ENV" -q
  git stash apply "$STASH_REF" -q
  git add path/to/file1 path/to/file2 ...
  git commit -m "chore: <message>" -q
  git push -u origin HEAD -q
  git checkout <original-branch> -q
done

# 3. Drop the stash (payload now committed on all env branches)
git stash drop "$STASH_REF"
```

Use `stash apply` (not `pop`) so the stash entry survives all three iterations. Drop it manually after the loop.

### After all three branches are pushed

Open one PR per env (same title and body for each, base = the matching env), then proceed with Step 5 (find replacement PRs) and Step 6 (merge). In Step 7, delete all three local + remote chore branches.

## This Skill Does Not Deploy to Salesforce Orgs

`/bypass-pipeline` merges git branches (qa, staging, main). It does **not** deploy to any Salesforce org. Your CI/CD pipeline's auto-deploy from `main` to prod is not guaranteed to fire or may lag.

After running bypass-pipeline for Salesforce metadata, always explicitly deploy to your production org if prod coverage is needed:

```bash
sf project deploy start --source-dir <file> --target-org YOUR_PROD_ORG --wait 10
```

Confirm the deploy job ID before telling the user the change is live in prod.

## Updating This Skill

When running this skill, update this file with new edge cases, timing observations, or workflow improvements.
