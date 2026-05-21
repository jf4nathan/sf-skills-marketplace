---
name: run-sfdc-qa
description: Run tests against Salesforce to verify field visibility, layout sections, edit access, validation rules, and UI behavior across different user profiles. Use when validating deployed changes from a user's perspective.
---

# Run Salesforce QA

Run tests against Salesforce to verify field visibility, layout sections, edit access, validation rules, and UI behavior across different user profiles. Use when validating deployed changes from a user's perspective.

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated to your org
- `agent-browser` installed globally (`npm install -g agent-browser`) for browser-based tests
- Target org alias or username configured

CLI: `agent-browser` (https://github.com/vercel-labs/agent-browser) for browser-only tests.

On first use, or when any agent-browser flag is unclear, run `agent-browser skills get core --full` to refresh the authoritative reference. See `/sfdc-browser-test` for the full browser pattern library.

## Core Principle: CLI First, Browser Only When Needed

**Use the CLI (`sf` commands / SOQL) for everything that does NOT require a specific user's UI perspective.** The browser is slower than SOQL. Only use agent-browser when you must see or interact as a specific non-admin user.

### Use CLI for:

- Verifying permission set existence, labels, descriptions (`SELECT Id, Name, Label FROM PermissionSet`)
- Verifying permission set assignments (`SELECT Assignee.Name FROM PermissionSetAssignment WHERE ...`)
- Verifying field-level security (`SELECT Field, PermissionsRead, PermissionsEdit FROM FieldPermissions WHERE ParentId = '...'`)
- Testing validation rules as the connected admin user (`sf data update record`)
- Checking field values on records (`SELECT Field FROM Object WHERE Id = '...'`)
- Assigning/unassigning permission sets (`sf data create record --sobject PermissionSetAssignment`)
- Deploying metadata to sandbox before testing (`sf project deploy start --source-dir ...`)

### Use Browser (agent-browser) for:

- Testing as a specific non-admin user via Login As (validation rules, field visibility, edit access)
- Verifying page layout sections and field arrangement
- Checking UI-specific behavior (error messages on save, button visibility, inline edit)
- Screenshots as evidence

## Inputs

Gather from `$ARGUMENTS` or conversation context:

| Input                     | Required | Example                                                          |
| ------------------------- | -------- | ---------------------------------------------------------------- |
| What to verify            | Yes      | Field visibility, layout section, edit access, button presence   |
| Users/profiles to test as | Yes      | "Sales rep", "Read-only user", "Integration user"               |
| Records to navigate to    | Yes      | Record IDs, object types, or SOQL criteria to find them          |
| Target org                | No       | Default: your dev/sandbox org                                    |

If the conversation already contains a plan or UAT scenarios (from `/build-sfdc-uat`), extract inputs from those. Do not re-ask for information already established.

## URL Patterns

| Field               | Pattern                                                                 |
| ------------------- | ----------------------------------------------------------------------- |
| Setup Users URL     | `https://{domain}/lightning/setup/ManageUsers/page?address=%2F{userId}` |
| Record URL pattern  | `https://{domain}/lightning/r/{ObjectName}/{recordId}/view`             |

Replace `{domain}` with your org's domain (e.g. `mycompany.my.salesforce.com` or `mycompany--sandbox.sandbox.my.salesforce.com`).

## Critical Rules

### Deploy metadata to sandbox before testing

Sandboxes may not have the latest metadata. Always deploy the relevant metadata (validation rules, permission sets, custom permissions, fields) to the sandbox before running tests:

```bash
sf project deploy start --source-dir path/to/file1.xml --source-dir path/to/file2.xml --target-org YOUR_DEV_ORG --wait 10 --json
```

Use multiple `--source-dir` flags (one per file). Do NOT use comma-separated paths or `--source-path` (not a valid flag).

### Record ownership matters for Login As tests

When testing as a non-admin user, that user must have access to the test record (ownership or sharing). If you get "you don't have the necessary privileges to edit this record", it's a sharing issue, not a validation rule issue. Query for records owned by the test user:

```sql
SELECT Id, Name FROM Opportunity WHERE OwnerId = '{userId}' AND StageName = 'Closed Won' LIMIT 3
```

### Always verify Login As succeeded

After clicking Login, you MUST screenshot and confirm the **"Logged in as {Name}"** banner is visible at the top of the page. Never assume Login As worked. `agent-browser wait --text "Logged in as"` is the simplest gate.

### Required fields block validation rule testing in UI

Client-side required field validation fires BEFORE server-side validation rules. If the edit form has blank required picklists, you must fill them before the validation rule can fire. In sandbox this is safe. In production, stop and ask the user.

### Wait for pages to load

Salesforce Lightning pages load asynchronously. Prefer `agent-browser wait --load networkidle` or `wait --text "<expected text>"` over fixed-duration sleeps.

## Workflow

### 1. Determine test scope

Parse the conversation for:

- **What was deployed/built** - fields, layouts, permission sets, validation rules, flows
- **Which profiles/users need verification** - extract names or profile names
- **Which records to visit** - specific IDs or criteria to find them

Classify each test as CLI-testable or browser-required.

### 2. Deploy metadata to sandbox (if testing in sandbox)

Deploy all relevant metadata before running tests:

```bash
sf project deploy start --source-dir path/to/file1.xml --source-dir path/to/file2.xml --target-org YOUR_DEV_ORG --wait 10 --json
```

### 3. Look up user IDs and record IDs via SOQL

Run all lookup queries in parallel:

```bash
sf data query --query "SELECT Id, Name, Profile.Name FROM User WHERE Name LIKE '%Smith%' AND IsActive = true" --target-org YOUR_DEV_ORG --json
```

**Handle apostrophes in names:** Use `LIKE '%partial%'` instead of exact match.

**For Login As tests, find records owned by the test user** to avoid sharing errors.

### 4. Run CLI-based tests first

Run all tests that don't require Login As:

- Permission set verification (SOQL)
- Field permission verification (SOQL on FieldPermissions)
- Permission set assignment verification (SOQL on PermissionSetAssignment)
- Admin-level validation rule testing (`sf data update record`)
- Assign/unassign permission sets for test users (`sf data create record --sobject PermissionSetAssignment`)

### 5. Authenticate via frontdoor.jsp (for browser tests only)

```bash
sf org display --target-org YOUR_DEV_ORG --verbose --json
```

Extract `accessToken` and `instanceUrl`, then:

```bash
agent-browser open "${INSTANCE_URL}/secur/frontdoor.jsp?sid=${ACCESS_TOKEN}"
agent-browser wait --url "**/lightning/**"
```

**Never** navigate to the standard login URL. Always use frontdoor.jsp.

### 6. For each test user: Login As

**Step 6a:** Navigate to Setup user detail:

```bash
agent-browser open "https://{domain}/lightning/setup/ManageUsers/page?address=%2F{userId}"
agent-browser wait --text "User Detail"
```

**Step 6b:** Click "User Detail" to get to the classic view, then the classic Login button inside the iframe. `snapshot -i` inlines iframe content so the Login button is addressable by ref or semantic text:

```bash
agent-browser find text "User Detail" click
agent-browser wait --load networkidle
agent-browser snapshot -i                # iframe content now inlined
agent-browser find text "Login" click    # classic-view Login button
```

If `find text "Login"` matches something else first, grab the specific ref from the snapshot output and use `click @eNN`.

**Step 6c:** Wait for the Login As banner to appear, then verify:

```bash
agent-browser wait --text "Logged in as" --timeout 10000
agent-browser screenshot login-as.png
```

**Step 6d:** Run browser tests for this user (navigate to records, edit, save, screenshot).

### 7. Re-authenticate between users

Navigate back to frontdoor URL to restore admin context before the next Login As.

### 8. Clean up

- Revert any sandbox data changes via `sf data update record`
- Remove test permission set assignments via `sf data delete record`
- `agent-browser close` when finished

### 9. Summarize results

Present results in a table with PASS/FAIL/SKIPPED.

## Pattern Library (agent-browser)

### Click button by text (Edit, Save, Cancel, Delete)

```bash
agent-browser find text "Save" click
# Or for disambiguation when the text appears multiple times:
agent-browser find role button click --name "Save"
```

No more shadow-DOM-walker IIFEs — `find role/text/label` pierces Lightning shadow DOM natively.

### Lightning Picklist Interaction (for edit forms)

```bash
# Open picklist by label (Required fields prefix label with '*')
agent-browser find label "*Stage" click
agent-browser wait --load networkidle

# Select by text
agent-browser find text "Closed Won" click
```

For disambiguation (e.g. the text appears elsewhere on the page), snapshot first and click by ref:

```bash
agent-browser snapshot | grep -E "Closed Won"   # find the right ref
agent-browser click @eNN
```

**Important notes on picklists:**

- Required field labels are prefixed with `*` (e.g. `*Type`, `*Stage`, `*Closed Reason`)
- After changing Stage, a "Continue with save?" dialog may appear. Handle it with `agent-browser find text "Continue" click`.

### Dismiss Modals

```bash
agent-browser find text "Dismiss" click
# or
agent-browser find role button click --name "Close"
# or
agent-browser press Escape
```

### Scroll to Layout Section

```bash
agent-browser find text "Section Name" hover
agent-browser scrollintoview @eNN    # if needed, from a ref
```

### List All Visible Fields

```bash
cat <<'EOF' | agent-browser eval --stdin
Array.from(document.querySelectorAll('span.test-id__field-label'))
  .map(f => f.textContent.trim()).filter(Boolean).join('\n')
EOF
```

### Check specific field visibility and editability

```bash
cat <<'EOF' | agent-browser eval --stdin
const fieldLabel = 'Stage';
const labels = document.querySelectorAll('span.test-id__field-label');
for (const label of labels) {
  if (label.textContent.trim() === fieldLabel) {
    const container = label.closest('records-record-layout-item') || label.closest('.slds-form-element');
    const hasEditBtn = container && !!container.querySelector('button.inline-edit-trigger, button[title="Edit ' + fieldLabel + '"]');
    JSON.stringify({ field: fieldLabel, visible: true, editable: hasEditBtn });
  }
}
JSON.stringify({ field: fieldLabel, visible: false, editable: false });
EOF
```

`agent-browser eval --stdin` accepts bare return-value expressions. No IIFE wrapping required.

### Verify "Logged in as" banner

```bash
agent-browser wait --text "Logged in as" --timeout 10000
# Or extract the name:
cat <<'EOF' | agent-browser eval --stdin
const m = document.body.innerText.match(/Logged in as ([^\n(]+)/);
m ? 'Logged in as: ' + m[1].trim() : 'NOT logged in as another user';
EOF
```

## Production Testing Guidelines

When testing in production (not sandbox):

1. **Read-only tests preferred.** Verify field visibility, layout, permissions via screenshots and SOQL. Avoid saving records.
2. **If you must save:** Use a throwaway field (e.g. Description), save, verify, then immediately revert.
3. **Required field blocks:** If clicking Save triggers a required field error instead of your validation rule, do NOT try to fill the required field and retry in production. Stop and tell the user what happened.
4. **API-based VR testing:** For validation rule tests, prefer `sf data update record` via CLI when testing as the connected admin user. This is faster and avoids UI complications. Only use the browser when you need to test as a specific non-admin user.
5. **Stage changes are risky.** Never change an Opportunity's Stage in production as a test.

## Sandbox Testing Guidelines

In sandbox, you have more freedom:

1. **Fill required fields** to get past client-side validation and trigger server-side validation rules.
2. **Create temporary permission set assignments** for test users, then clean up after testing.
3. **Revert data changes** via `sf data update record` after testing (e.g., set Stage back to original value).
4. **Deploy metadata first** if the sandbox doesn't have the latest changes.

## Error Handling

| Error                                        | Cause                                        | Resolution                                                          |
| -------------------------------------------- | -------------------------------------------- | ------------------------------------------------------------------- |
| `NamedOrgNotFoundError` for alias            | Alias not resolving                          | Use full username (e.g. `username@mycompany.com.sandbox`)           |
| Frontdoor shows login page                   | Token expired                                | Re-run `sf org display` for fresh token                             |
| `wait --url` times out after frontdoor.jsp   | Token rejected or MFA/IP restriction         | Check token freshness; screenshot to see the page                   |
| `ref not found` or stale-ref error           | DOM changed since snapshot                   | Re-snapshot and use the new ref                                     |
| `find text "X" click` hits the wrong element | Multiple matches                             | Snapshot, click `@eNN` by the specific ref                          |
| Dropdown options empty                       | Dropdown not open yet                        | `wait --load networkidle`, then re-snapshot                         |
| Login button not found inside iframe         | `snapshot -i` not used, or iframe not loaded | Use `snapshot -i`; wait for iframe: `agent-browser wait "force-aloha-page"` |
| "Continue with save?" dialog                 | Stage change hid field sections              | `agent-browser find text "Continue" click`                          |
| "you don't have the necessary privileges"    | Sharing/OWD restriction                      | Find a record owned by the test user                                |
| Required field blocks save                   | Field required on layout                     | In sandbox: fill via picklist pattern. In prod: stop and ask user   |
| `--source-path` not recognized               | Wrong deploy flag                            | Use `--source-dir` (one flag per file)                              |

## Tips

- **CLI first.** Every SOQL query or API update you do via CLI is a browser interaction you don't need.
- **Run SOQL lookups in parallel.** Launch all user/record queries at once to save time.
- **Always verify Login As with the banner.** Never assume it worked.
- **Re-authenticate between users.** Always return to admin via frontdoor.jsp before the next Login As.
- **Field labels may differ from API names.** `My_Custom_Field__c` may display as "My Custom Field".
- **Prefer `wait --text` / `wait --url` / `wait --load networkidle`** over fixed-duration waits. Lightning is async.
- **Append `--json` to sf commands** when you need to parse results.
- **For complex JS**, use `agent-browser eval --stdin` with a heredoc. Avoid inline quoting.

## $ARGUMENTS
