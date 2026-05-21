---
name: push-through-env
description: Push committed or uncommitted changes from a local feature branch through qa -> staging -> main, creating clean PRs at each stage. Use when promoting Salesforce metadata changes through environments via a CI/CD pipeline.
---

# Push Through Environments

Push committed (or uncommitted) changes from a local feature branch through **qa -> staging -> main**, creating clean PRs at each stage. Handles CI/CD auto-generated pipeline PRs by closing bloated ones and replacing them with clean single-change PRs.

## Prerequisites

- `gh` CLI authenticated
- `git` with access to `origin`
- Changes exist locally (committed or uncommitted)

## Progress Reporting

When executing the workflow, **output a timestamp** at the start or completion of each major step so the user can track progress. Format: `[YYYY-MM-DD HH:MM TZ]`.

Compute local time. The command is OS-specific - detect with `uname -s` and use the matching variant.

**macOS:**

```bash
date '+%Y-%m-%d %H:%M %Z'
```

**Windows (git-bash):** `TZ=` overrides are unreliable in git-bash on Windows. Use PowerShell:

```bash
powershell.exe -NoProfile -Command "[System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow, 'YOUR_TIMEZONE').ToString('yyyy-MM-dd HH:mm') + ' TZ'"
```

Recompute the timestamp immediately before each user-facing update. Do not anchor on an earlier reading.

Emit timestamps for: Phase 0 complete, Phase 0.5 complete, Phase 2 confirmation, Phase 2.5 commit, Phase 3 stash, each Environment Promotion Loop start, Step 4 push, Step 5 PR created, Step 7 merged, Phase 6 completion.

---

## Workflow

### Phase 0: Gather Context

Determine these values - infer or ask:

| Value               | Source                                                                              |
| ------------------- | ----------------------------------------------------------------------------------- |
| **Ticket ID**       | Parse from branch name (e.g., `feat/sc-38877-desc` yields `sc-38877`)              |
| **Story URL**       | Your project management tool's story URL for this ticket                            |
| **Files to push**   | User specifies, or diff against target                                              |
| **PR title**        | `feat: brief description` (match branch prefix: feat/fix/chore)                     |
| **PR body**         | Summary bullets + story link                                                        |
| **Starting branch** | `git branch --show-current`                                                         |

```bash
git branch --show-current
git fetch origin qa staging main
```

### Phase 0.5: Detect Starting Environment

Check whether the ticket files already match `origin/qa`. If they do, treat the change as **already promoted to qa** and start the promotion loop at `staging` instead.

```bash
git diff --name-only origin/qa -- <ticket-files>
```

If all ticket files produce no diff against `origin/qa`, set `<start-target>` to `staging`. Otherwise start at `qa`.

### Phase 1: Identify Files

Find ticket-specific files:

```bash
MERGE_BASE=$(git merge-base HEAD origin/qa)
git diff --name-only $MERGE_BASE HEAD
```

If too many files, fall back to commit-based:

```bash
git log --oneline --all --grep="<ticket-id>"
git diff --name-only <commit-before>...<last-commit>
```

Prefer the **current effective diff** over historical branch contents. Only carry forward files that still differ from the target branch for this ticket.

**Filter rules:**

- Only Salesforce metadata (`.xml`, `.cls`, `.js`, `.trigger`, `.cmp`, `.page`, `.flow-meta.xml`) and docs
- Include skills/command files if modified
- Skip temp files, CSVs, scripts, database files, `.gitignore`, `package.json`, `package-lock.json`, profiles changed by your CI/CD tool

### Phase 2: Confirm with User

Present the file list **once**:

> **Files for \<ticket-id\>:**
>
> - `path/to/file1.xml`
> - `path/to/file2.xml`
>
> These will be pushed through **\<start-target\> -> ...**.
>
> Proceed?

If Phase 0.5 determined the change is already in qa, show `staging -> main`. Otherwise show `qa -> staging -> main`.

**STOP and wait.** Do not continue until confirmed. This is the only confirmation step.

### Phase 2.5: Commit Uncommitted Ticket Files

If any ticket files have uncommitted changes on the feature branch, **commit them now** before stashing or switching branches:

```bash
git add <ticket-files>
git commit -m "$(cat <<'EOF'
feat: brief description

https://your-project-management-tool/story/XXXXX
EOF
)"
```

Follow repo conventions: no Co-Authored-By, include story link on its own line at the end if applicable.

### Phase 3: Stash and Save State

Record the user's current branch and stash dirty files (non-ticket files):

```bash
ORIGINAL_BRANCH=$(git branch --show-current)
git stash push -m "push-through-temp"
```

If stash fails (clean tree), note that no pop is needed later.

**Important:** Do not try to stash specific files by path if any are untracked - `git stash push -m "msg" -- <paths>` fails on untracked files. Use a blanket `git stash push` instead.

### Phase 4: Push Feature Branch and Create PR to qa

```bash
git push -u origin $ORIGINAL_BRANCH
```

Check for existing PR first:

```bash
gh pr list --head "$ORIGINAL_BRANCH" --base qa --state open --json number,title
```

If no existing PR, create one:

```bash
gh pr create --base qa --head "$ORIGINAL_BRANCH" --title "feat: brief description" --body "$(cat <<'EOF'
## Summary
- bullet points

https://your-project-management-tool/story/XXXXX
EOF
)"
```

Record the PR number.

### Phase 4.5: Wait for CI/CD Auto-Conversion (if applicable)

If your CI/CD tool (e.g., Gearset) auto-converts PRs to pipeline PRs, poll the original PR:

```bash
gh pr view <PR_NUMBER> --json state --jq '.state'
```

Polling cadence: immediately, then 8s, 15s, then every 15s up to 2 minutes.

When closed, extract the new PR number from comments:

```bash
gh pr view <PR_NUMBER> --json comments --jq '.comments[] | select(.body | test("automatically closed and converted")) | .body'
```

Parse the new PR number: `grep -oP '/pull/\K\d+'`

If the PR is NOT auto-closed after 5 minutes and stays open, continue using the original PR.

---

## Phase 5: Environment Promotion Loop

For each `$TARGET` in order, starting from `<start-target>`:

- `qa`, `staging`, `main` when starting fresh
- `staging`, `main` when the change is already in qa

### Step 1: Find the pipeline PR for this target

For the **first** target (qa): use the PR number from Phase 4.5.

For **subsequent** targets (staging, main): search after the previous merge:

```bash
gh pr list --state open --base "$TARGET" --json number,headRefName \
  --jq "[.[] | select(.headRefName | test(\"pipeline.*$TICKET.*_-_$TARGET\"))]"
```

Polling cadence: 20s after previous merge, then 40s, 60s, then every 60s up to 10 minutes.

If no pipeline PR appears after 10 minutes, alert the user and stop.

### Step 2: Check Cleanliness

Fetch the pipeline branch and diff against target:

```bash
git fetch origin "$PIPELINE_BRANCH"
git diff --name-only "origin/$TARGET" "origin/$PIPELINE_BRANCH"
```

- If the diff shows **only ticket files** -> merge directly (go to Step 4)
- If the diff shows **extra files** (bloated) -> close and create clean PR (Step 3)

### Step 3: Handle Bloated PR (close, create clean)

Close the bloated PR:

```bash
gh pr close <PIPELINE_PR_NUMBER>
```

Create a clean branch from target with only ticket files:

```bash
git fetch origin $TARGET
git checkout -b "<ticket-id>-$TARGET-clean" "origin/$TARGET"
```

**Preferred method - patch-based apply (safest):**

If the ticket has a known clean commit, extract its patches:

```bash
git diff <commit>^..<commit> -- <ticket-files> | git apply --check
git diff <commit>^..<commit> -- <ticket-files> | git apply
```

This applies **only the ticket's actual changes** to the target's existing file content, avoiding contamination from other in-flight changes.

**Fallback - file checkout from source ref:**

Only use when patches don't apply cleanly:

```bash
git checkout <source-ref> -- path/to/file1 path/to/file2
```

Source ref progression:

- For qa: the original feature branch
- For staging: `origin/qa` (after qa merge)
- For main: `origin/staging` (after staging merge)

**When using file checkout, you MUST run the contamination check in Step 3.5.**

**Important:** Only `git add` the specific ticket files. Never use `git add .`.

### Step 3.5: Shared File Contamination Check (MANDATORY when using file checkout)

**This step is not optional.** Every file checked out from a source ref MUST be verified before committing.

For **every ticket file**, inspect the full diff content (not just `--stat`):

```bash
git diff "origin/$TARGET" -- path/to/file
```

**Verification procedure:**

1. Count the number of diff hunks - if more hunks than expected, investigate each one
2. Read every `+` line - every single addition must be directly related to this ticket
3. Check for additions referencing field names, picklist values, or metadata components that are NOT part of this ticket
4. If the file has multiple picklist sections (common in record types), verify EACH section's additions

**What to look for:**

- The diff should contain only hunks related to the current ticket
- If the diff includes unrelated additions (new picklist values, new field assignments, new formula references, structural changes from other tickets), the file is **contaminated**
- Record type files are especially dangerous: they contain picklist value assignments for many fields, and another ticket may have added values to a different picklist section in the same file

**If contaminated:** Do NOT use the source-ref version. Instead:

1. Restore the target's version: `git checkout "origin/$TARGET" -- path/to/file`
2. Apply only this ticket's specific change using the patch method from Step 3, or by editing the target's version directly
3. Verify the diff again - it should now be minimal and scoped to this ticket only

**Why this matters:** Files like flows and record types accumulate changes from multiple tickets as they move through environments. Copying an entire file from an earlier environment will fail validation because the target org may lack dependent metadata from other in-flight tickets.

### Step 3.75: Verify Diff is Clean

```bash
git status --short
git diff --stat "origin/$TARGET"
```

The output must show **only** the ticket files. If any non-ticket file appears, stop and investigate before committing.

### Step 3.8: Commit, Push, and Create Clean PR

```bash
git add <ticket-files>
git commit -m "$(cat <<'EOF'
feat: brief description

https://your-project-management-tool/story/XXXXX
EOF
)"
git push -u origin "<ticket-id>-$TARGET-clean"
```

Create the clean PR:

```bash
gh pr create --base "$TARGET" --head "<ticket-id>-$TARGET-clean" \
  --title "feat: brief description" --body "$(cat <<'EOF'
## Summary
- Clean PR for <ticket-id> (replaces bloated pipeline PR)

https://your-project-management-tool/story/XXXXX
EOF
)"
```

**Note:** Your CI/CD tool may auto-close this clean PR too and create another pipeline PR. Handle the same way as Phase 4.5.

### Step 4: Wait for Merge Readiness and Merge

Poll merge status using the GitHub API:

```bash
gh api "repos/YOUR_ORG/YOUR_REPO/pulls/$PR_NUMBER" \
  --jq '{mergeable, mergeable_state}'
```

Wait for `mergeable: true` AND `mergeable_state: "clean"`.

Also check status checks:

```bash
gh pr view "$PR_NUMBER" --json statusCheckRollup \
  --jq '.statusCheckRollup[] | {context: .context, state: .state}'
```

**Fast-path merge:** If `mergeable_state` is already `clean` AND no status checks are registered after 15s, merge immediately.

Polling cadence (when checks exist):

- Every 15s for the first minute
- Then every 30s up to 5 minutes total

If `mergeable_state` is `unknown`, GitHub hasn't computed it yet - wait 10s and re-query.

Once ready, merge:

```bash
gh pr merge "$PR_NUMBER" --merge --delete-branch
```

If merge fails with a transient error, retry after 30s.

### Step 5: Continue to Next Target

After merging, loop back to Step 1 for the next target.

---

## Phase 5.75: Back-Propagation

After merging into main, your CI/CD tool may automatically create sync PRs that propagate main changes back to lower environments. These are typically repo-wide, not ticket-specific. **Do not attempt to merge these manually** - let your CI/CD tool manage their lifecycle.

## Phase 5.9: Manual Deploys (Org-Managed Metadata)

Some metadata types are excluded from the standard CI pipeline and require manual deployment per environment. Common examples:

- **Page layouts** - tracked in git but often filtered out of CI auto-deploy
- **List views** - typically not tracked in git at all
- **Reports and dashboards** - often excluded via `.forceignore`

After the pipeline push is complete, check if the ticket includes any such metadata. If yes, deploy to each org individually:

```bash
sf project deploy start --source-dir 'force-app/main/default/layouts/Object-Layout Name.layout-meta.xml' --target-org YOUR_DEV_ORG --wait 10
sf project deploy start --source-dir 'force-app/main/default/layouts/Object-Layout Name.layout-meta.xml' --target-org YOUR_QA_ORG --wait 10
sf project deploy start --source-dir 'force-app/main/default/layouts/Object-Layout Name.layout-meta.xml' --target-org YOUR_STAGING_ORG --wait 10
sf project deploy start --source-dir 'force-app/main/default/layouts/Object-Layout Name.layout-meta.xml' --target-org YOUR_PROD_ORG --wait 10
```

## Phase 6: Cleanup

Delete intermediate clean branches (if created):

```bash
git push origin --delete "<ticket-id>-qa-clean" 2>/dev/null || true
git push origin --delete "<ticket-id>-staging-clean" 2>/dev/null || true
git push origin --delete "<ticket-id>-main-clean" 2>/dev/null || true
git branch -D "<ticket-id>-qa-clean" 2>/dev/null || true
git branch -D "<ticket-id>-staging-clean" 2>/dev/null || true
git branch -D "<ticket-id>-main-clean" 2>/dev/null || true
```

Delete each branch individually so one failure doesn't block the rest.

Restore user's original state:

```bash
git checkout "$ORIGINAL_BRANCH"
git stash pop 2>/dev/null || true
```

### Phase 6.5: Post-Push Validation

After cleanup, verify that each merged PR contains **exactly** the intended ticket files.

For each merged PR:

```bash
gh pr view "$PR_NUMBER" --json files --jq '[.files[].path] | sort'
```

**Check:**

1. **Nothing extra:** Every file in the PR diff must be in the ticket file list
2. **Nothing missing:** Every ticket file must appear in the PR diff
3. **Consistent across environments:** The same set of files should appear in all three PRs

### Phase 7: Completion Report

After cleanup, output a brief summary:

> **\<ticket-id\> - Push complete**
>
> | Env     | Status       |
> | ------- | ------------ |
> | qa      | Merged PR #N |
> | staging | Merged PR #N |
> | main    | Merged PR #N |
>
> **Validation:**
>
> - qa PR #N: OK (X files)
> - staging PR #N: OK (X files)
> - main PR #N: OK (X files)
>
> **Files:** `file1.xml`, `file2.xml` (N total)
>
> Branches deleted. Restored to `$originalBranch`.

---

## Conflict Handling

When creating clean branches, `git checkout <ref> -- <file>` should not produce conflicts since you're building from a fresh target branch.

If conflicts occur on **non-ticket files**: accept the target branch version (`git checkout --theirs`).

If conflicts occur on **ticket-related files**: **STOP and ask the user** how to resolve.

---

## Timing Reference

| Event                                | Typical wait                      |
| ------------------------------------ | --------------------------------- |
| CI/CD auto-conversion                | 10-60 seconds                     |
| CI status check (qa)                 | 1-5 minutes                       |
| CI status check (staging/main)       | Often none                        |
| Pipeline PR for next env             | 30-60 seconds after merge         |
| Back-propagation sync PRs (if any)   | minutes-to-hours after main merge |
| Total qa through main                | 5-15 minutes                      |

## Error Recovery

| Error                                             | Fix                                                                                                  |
| ------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| PR auto-closed by CI/CD tool                      | Expected - find the converted PR in comments                                                         |
| `gh pr merge` fails "not mergeable"               | Poll `mergeable_state` via API until `clean`, then retry                                             |
| `mergeable_state` = `unknown`                     | GitHub hasn't computed yet - wait 10s, re-query                                                      |
| CI status check `PENDING`                         | Wait 1-5 minutes                                                                                     |
| CI status check `FAILURE`                         | Alert user with check URL from `targetUrl`                                                           |
| Pipeline PR never appears (10 min)                | Alert user - may need manual CI/CD trigger                                                           |
| Remote branch delete says ref does not exist      | Expected - CI/CD tool may have already deleted it. Continue.                                         |
| Stash blocked by untracked files                  | Use blanket `git stash push`, not path-specific                                                      |
| Checkout blocked by untracked files               | Move them temporarily                                                                                |
| Pipeline fails with metadata validation error     | Shared file contamination - restore target version, apply only this ticket's change via patch, retry |
| Uncommitted changes not available on clean branch | Commit ticket files to feature branch first (Phase 2.5)                                             |

## Updating This Skill

When running this skill, update this file with errors, edge cases, improved workflows, and timing observations.
