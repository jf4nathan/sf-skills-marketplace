---
name: sfdc-browser-test
description: Run browser-based UI tests against Salesforce using agent-browser. Use when you need to visually verify page layouts, picklist values, field visibility, button presence, or UI behavior that cannot be confirmed via CLI/SOQL alone.
---

# Salesforce Browser Test

Run browser-based UI tests against Salesforce using agent-browser. Use when you need to visually verify page layouts, picklist values, field visibility, button presence, or UI behavior that cannot be confirmed via CLI/SOQL alone.

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated to your org
- `agent-browser` installed globally: `npm install -g agent-browser`
- Verify install: `agent-browser --version`

CLI: `agent-browser` (https://github.com/vercel-labs/agent-browser) - native Rust CLI with accessibility-tree snapshots and semantic locators.

On first use, or when any command flag is unclear, run `agent-browser skills get core --full` to refresh the authoritative reference.

## Binary Location

`agent-browser` resolves via PATH as `agent-browser` on both macOS and Windows after global npm install.

| Platform | Install command              | Verify          |
| -------- | ---------------------------- | --------------- |
| macOS    | `npm install -g agent-browser` | `agent-browser --version` |
| Windows  | `npm install -g agent-browser` | `agent-browser --version` |

On Windows, the `.cmd` shim resolves automatically from Bash and PowerShell. Only needed explicitly when calling from Python `subprocess` (use `shell=True`).

## When to Use This Skill

Use this skill (not `/run-sfdc-qa`) when the test requires **seeing the UI as a user would** — for example:

- Verifying a picklist value appears in a dropdown on a record page
- Checking that a field is visible in the correct layout section
- Confirming button presence or absence
- Validating page layout section order and field arrangement
- Checking Lightning FlexiPage component visibility
- Taking screenshots as evidence of UI state

## Inputs

Gather from `$ARGUMENTS` or conversation context:

| Input                    | Required | Default                                        |
| ------------------------ | -------- | ---------------------------------------------- |
| What to verify in the UI | Yes      | -                                              |
| Target org               | No       | Your dev/sandbox org (use prod only if asked)  |
| User to test as          | No       | Connected admin user (no Login As needed)      |
| Record to navigate to    | No       | Will create or query for a suitable record     |

## URL Patterns

| Pattern             | Format                                                      |
| ------------------- | ----------------------------------------------------------- |
| Record URL          | `https://{domain}/lightning/r/{ObjectName}/{recordId}/view` |
| New record form     | `https://{domain}/lightning/o/{ObjectName}/new`             |
| List view           | `https://{domain}/lightning/o/{ObjectName}/list`            |

Replace `{domain}` with your org's domain (e.g. `mycompany.my.salesforce.com` for production, `mycompany--sandbox.sandbox.my.salesforce.com` for sandbox).

## Core Interaction Loop

1. `agent-browser snapshot` returns an accessibility tree with `[ref=eNN]` handles for every clickable/fillable element — including Lightning shadow DOM.
2. Act by ref: `agent-browser click @e7`, `agent-browser fill @e12 "value"`, `agent-browser get text @e3`.
3. Or act semantically without snapshotting first: `agent-browser find role button click --name "Save"`, `agent-browser find label "Stage" click`, `agent-browser find text "Dismiss" click`.
4. Re-snapshot after any action that changes the page — refs are only valid for the snapshot they came from.

This replaces the old pattern of hand-rolling shadow-DOM-walker IIFEs via `puppeteer_evaluate`. Most old IIFEs are now a single `find` or `snapshot`+`click @ref`.

## Workflow

### 1. Authenticate via frontdoor.jsp

Always authenticate using frontdoor.jsp. Never navigate to a login page.

```bash
sf org display --target-org YOUR_DEV_ORG --json
```

Extract `accessToken` and `instanceUrl`, then:

```bash
agent-browser open "${INSTANCE_URL}/secur/frontdoor.jsp?sid=${ACCESS_TOKEN}"
agent-browser wait --url "**/lightning/**"
```

The `wait --url` is the auth confirmation — frontdoor redirects you into `lightning.force.com` on success. If it times out, the token is expired.

### 2. Navigate to the target page

Depending on what you're testing:

**Existing record:** `https://{domain}/lightning/r/{Object}/{recordId}/view`
**New record form:** `https://{domain}/lightning/o/{Object}/new`
**List view:** `https://{domain}/lightning/o/{Object}/list`

```bash
agent-browser open "<url>"
agent-browser wait --load networkidle
```

If you need a record ID, query via CLI:

```bash
sf data query --query "SELECT Id, Name FROM {Object} LIMIT 1" --target-org YOUR_DEV_ORG --json
```

### 3. Perform the UI verification

```bash
agent-browser snapshot                    # read the page
agent-browser click @e7                   # act by ref
agent-browser screenshot evidence.png     # screenshot as evidence
agent-browser screenshot --annotate       # annotated (numbered) screenshot
```

Screenshot after each significant action. Screenshots land in the current directory unless you pass a path.

### 4. Login As (only if testing as a non-admin user)

**Step 4a:** Look up the user ID:

```bash
sf data query --query "SELECT Id, Name FROM User WHERE Name LIKE '%LastName%' AND IsActive = true" --target-org YOUR_DEV_ORG --json
```

**Step 4b:** Navigate to the user's Setup page:

```bash
agent-browser open "https://{domain}/lightning/setup/ManageUsers/page?address=%2F{userId}"
agent-browser wait --text "User Detail"
```

**Step 4c:** Click "User Detail" to get to the classic view:

```bash
agent-browser find text "User Detail" click
agent-browser wait --load networkidle
```

**Step 4d:** Snapshot with iframes expanded, then click the classic Login button. agent-browser auto-inlines iframe contents — the `Login` input inside `force-aloha-page > iframe` is addressable by ref:

```bash
agent-browser snapshot -i                 # iframe content inlined
agent-browser find text "Login" click     # matches the classic-view Login button inside the iframe
```

If `find text "Login"` matches something else on the page first, grab the ref from the snapshot and use `click @eNN`.

**Step 4e:** After Login fires, the page navigates to the org root. Wait for redirect, screenshot, verify banner:

```bash
agent-browser wait --text "Logged in as"
agent-browser screenshot login-as-banner.png
```

**Step 4f:** To return to admin context, re-authenticate via frontdoor.jsp (Step 1).

### 5. Clean up and summarize

Delete any test records created. Present results in a table with PASS/FAIL and screenshots.

```bash
agent-browser close
```

## Pattern Library

### Verify Picklist Values in a Dropdown

```bash
agent-browser find label "Stage" click        # or "*Stage" for required fields
agent-browser wait --load networkidle
agent-browser snapshot                        # dropdown now in tree - all options show as refs
agent-browser screenshot picklist-open.png    # evidence
```

Read the snapshot output to list the option values. To dismiss the dropdown without selecting, click a neutral heading or press Escape: `agent-browser press Escape`.

### Select a Picklist Value

After opening via `find label`:

```bash
agent-browser find text "Option Value" click
```

Or snapshot first, then click the option's ref.

### List All Visible Fields on a Record Page

```bash
agent-browser snapshot | grep -E "^\s+- StaticText"
```

Or, for label-only output:

```bash
cat <<'EOF' | agent-browser eval --stdin
Array.from(document.querySelectorAll('span.test-id__field-label'))
  .map(f => f.textContent.trim()).filter(Boolean).join('\n')
EOF
```

### Check Specific Field Visibility and Editability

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

### List Layout Sections

```bash
cat <<'EOF' | agent-browser eval --stdin
Array.from(document.querySelectorAll('span.test-id__section-header-title'))
  .map(s => s.textContent.trim()).filter(Boolean).join('\n')
EOF
```

### Scroll to a Layout Section

```bash
agent-browser find text "Section Name" hover
agent-browser scrollintoview @eNN   # if hover doesn't bring it into view
```

Or use `scrollintoview` against a ref from a snapshot.

### Click a Button by Text

```bash
agent-browser find text "Save" click
# or for disambiguation:
agent-browser find role button click --name "Save"
```

### Dismiss Modals

```bash
agent-browser find text "Dismiss" click
# or
agent-browser find role button click --name "Close"
# or
agent-browser press Escape
```

### Verify "Logged in as" Banner

```bash
agent-browser wait --text "Logged in as" --timeout 10000
# Or extract the name:
cat <<'EOF' | agent-browser eval --stdin
const m = document.body.innerText.match(/Logged in as ([^\n(]+)/);
m ? 'Logged in as: ' + m[1].trim() : 'NOT logged in as another user';
EOF
```

## Critical Rules

- **Snapshot before acting** when the target isn't obvious. Refs are faster and more reliable than selectors.
- **Prefer `wait --text`, `wait --url`, `wait --load networkidle`** over fixed-duration `wait <ms>`. Bare millisecond waits are a last resort.
- **Re-snapshot after any navigation or major DOM change.** Refs expire with the snapshot that produced them.
- **Always screenshot** after navigation and after each interaction. Screenshots are your evidence.
- **Required picklist labels are prefixed with `*`** (e.g. `*Status`, `*Stage`). Non-required fields have no prefix.
- **Re-authenticate via frontdoor.jsp** when switching between users or returning to admin.
- **Sandbox is safe for writes.** Create test records, fill fields, change stages freely. Clean up after.
- **Production is read-only.** Only screenshot and inspect. Never save records in prod without explicit user approval.
- **For complex JS**, use `agent-browser eval --stdin` with a heredoc. Avoid inline quoting — it breaks on nested escapes.
- **Iframes are first-class.** `snapshot -i` inlines iframe contents. `frame @ref` scopes to an iframe for deep nesting.

## Error Handling

| Error                                             | Cause                                           | Fix                                                                        |
| ------------------------------------------------- | ----------------------------------------------- | -------------------------------------------------------------------------- |
| Frontdoor shows login page                        | Token expired                                   | Re-run `sf org display` for fresh token                                    |
| `wait --url` times out after frontdoor.jsp        | Token rejected or MFA/IP restriction            | Check token freshness; screenshot to see what the browser is showing       |
| `ref not found` or stale-ref error                | DOM changed since snapshot                      | Re-run `agent-browser snapshot` and use the new ref                        |
| `find text "X" click` hits the wrong element      | Multiple matches on the page                    | Snapshot, grab the specific ref, click `@eNN`                              |
| Dropdown options empty                            | Dropdown not open yet                           | `wait --load networkidle` or wait on the first option ref                  |
| "Continue with save?" dialog                      | Stage change hid sections                       | `agent-browser find text "Continue" click`                                 |
| Login As Login button not found after snapshot -i | Classic iframe not loaded yet                   | Wait on the iframe: `agent-browser wait "force-aloha-page"`                |
| Screenshots fail with "path not found"            | Target directory doesn't exist                  | Create the directory before calling screenshot (e.g. `mkdir -p .temp/screenshots`) |

## Platform Notes

### macOS

`agent-browser` resolves from PATH. No special setup beyond `npm install -g agent-browser`.

### Windows

`agent-browser` resolves via PATH using the `.cmd` shim in Bash and PowerShell. Works bare as `agent-browser`.

When calling from Python `subprocess` on Windows, add `shell=True`:

```python
subprocess.run(['agent-browser', 'snapshot'], shell=True, capture_output=True)
```

## $ARGUMENTS
