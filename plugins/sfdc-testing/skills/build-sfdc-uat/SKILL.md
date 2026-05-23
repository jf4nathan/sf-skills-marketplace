---
name: build-sfdc-uat
description: Generate Salesforce UAT test scenario CSV files. Use when the user asks to build UAT scripts, test scenarios, QA test plans, or acceptance test cases for a Salesforce ticket or set of changes.
---

# Salesforce UAT Test Scenario Generator

Generate a ready-to-execute UAT test scenarios CSV for Salesforce changes. Output follows a strict format so testers can work through it row by row.

> **Reference:** See [reference.csv](reference.csv) for a generic example covering common test patterns (happy path, edge case, regression, UI, error handling, bulk).

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated to your org
- A QA sandbox URL for your target org

## Inputs — Gather Before Generating

Before writing any test scenarios, collect:

1. **Ticket ID or change description** — What was built? (e.g. "SFDC-1017: Lead SLA enforcement")
2. **QA sandbox URL** — Base URL for test links (e.g. `https://mycompany--qa.sandbox.my.salesforce.com`)
3. **Affected objects/fields** — Which objects and fields are new or changed
4. **Automation involved** — Flows, triggers, batch jobs, scheduled classes
5. **Test record IDs** — Specific records to use in QA (ask user if not obvious)

If the user provides a ticket ID, fetch details from your project management tool and extract the above from the ticket + codebase research.

If any critical input is missing (especially QA sandbox URL or what changed), **ask before generating**.

---

## Workflow

### 1. Understand the Changes

Read the ticket, scan the branch diff or changed files, and identify:
- New/modified fields, objects, custom metadata
- New/modified automation (flows, triggers, Apex classes, batch jobs)
- New/modified page layouts, picklist values, validation rules
- Email templates, notifications, or integrations touched

### 2. Identify Relevant Test Categories

Infer which categories apply — don't force categories that aren't relevant:

| Category | When to include | Example |
|----------|----------------|---------|
| Happy path | Always — core functionality works | Field mapping produces correct value |
| Edge cases | When inputs can be blank, null, unmapped, or unexpected | Blank Industry does not trigger flow |
| Regression | When changes touch shared automation or objects | Existing field mapping still works after new mapping added |
| UI/Layout | When fields added to page layouts or picklists changed | New field visible on record page |
| Error handling | When automation sends notifications or has failure paths | Unmapped value sends admin notification email |
| Bulk/volume | Only when automation processes batches or scheduled jobs | Batch processes 500 records without governor limits |

### 3. Generate the CSV

Write the CSV following the format rules below. Save to:

```
.docs/qa/drafts/sfdc-{ticket-lowercase}-uat-scenarios.csv
```

Example: `.docs/qa/drafts/sfdc-1017-uat-scenarios.csv`

Create `.docs/qa/drafts/` if it doesn't exist.

### 4. Present to User

After generating, tell the user:
> "UAT scenarios saved to `.docs/qa/drafts/sfdc-XXXX-uat-scenarios.csv`. Review and let me know if any scenarios need adjusting."

---

## CSV Format Rules

### Columns

```
Test Number,Test Description,Test Steps,Expected Outcome,Status
```

- **Test Number**: Sequential integer starting at 1
- **Test Description**: Short declarative sentence describing the scenario
- **Test Steps**: Numbered steps (1. 2. 3. ...) separated by newlines within the CSV field
- **Expected Outcome**: Precise, verifiable result with exact field values or states
- **Status**: Always leave blank (tester fills this in)

### CSV Quoting

- Wrap any field containing commas, newlines, or double quotes in double quotes
- Escape literal double quotes by doubling them: `""value""` inside a quoted field
- Test Steps always contain newlines, so they are always quoted

### Style Guide

**Test Description:**
- Declarative: "Update Status to X updates Category field"
- Include the trigger action and expected effect in the sentence
- For negative tests: "Account with blank Status does not trigger automation"
- For regression: append "(regression)" to the description

**Test Steps:**
- Step 1 is always navigation: "Navigate to test Account: {URL}" or "Open any test Account (e.g. {URL})"
- Use specific record URLs when a test needs a record in a known state
- Use generic URLs with "(e.g. ...)" when any record works
- Include setup/precondition verification as early steps: "Confirm Industry is X and Field is blank"
- End with a verification step: "Verify the X field" or "Check email for notification"
- Keep steps atomic — one action per step

**Expected Outcome:**
- State the exact field value: `Category updates to "Active Customer" after save`
- For negative tests: state what does NOT happen: "No email notification is sent."
- For multi-part outcomes, use periods to separate: "Both fields are visible. Field A is read-only. Field B is editable."

---

## Test Pattern Library

### Happy Path — Field Mapping

```
N,"Update {Field} to ""{Value}"" updates {Target Field}","1. Navigate to test {Object}: {URL}
2. Confirm {Field} is ""{PriorValue}"" and {Target Field} is blank
3. Change {Field} to ""{Value}""
4. Save the record
5. Verify the {Target Field} field","{Target Field} updates to ""{ExpectedValue}"" after save",
```

### Edge Case — Blank/Null Input

```
N,{Object} with blank {Field} does not trigger {automation},"1. Open any test {Object} (e.g. {URL})
2. Clear the {Field} field (set to blank)
3. Save the record","{Target Field} remains unchanged. No {side effect} occurs.",
```

### Edge Case — Unmapped/Default Value

```
N,Unmapped {Field} defaults {Target Field} to {Default},"1. Open a test {Object} (or create one)
2. Set {Field} to an unmapped value (e.g. ""{ExampleValue}"")
3. Save the record
4. Refresh and verify {Target Field}","{Object} saves successfully. {Target Field} is set to ""{Default}"". {Fallback behavior description}.",
```

### Error Handling — Notification

```
N,{Object} with {condition} triggers {Recipient} notification,"1. Open any test {Object} (e.g. {URL})
2. Change {Field} to a value {condition description} (e.g. ""{ExampleValue}"")
3. Save the record
4. Check email for {Recipient} notification","Email sent to {Recipient} with subject ""{Subject}"" containing {key details}",
```

### Regression

```
N,{Existing feature} still works (regression),"1. {Steps to exercise existing feature}
2. Verify {existing expected behavior}","{Existing feature description}. {New feature} does not interfere.",
```

### UI/Layout — Field Visibility

```
N,{Object} page layout displays new fields,"1. Open a test {Object} (e.g. {URL})
2. Look for ""{Field 1}"" field ({behavior})
3. Look for ""{Field 2}"" field ({behavior})","Both fields are visible on the {Object} record page. ""{Field 1}"" is {read-only/editable}. ""{Field 2}"" is {read-only/editable}.",
```

### Bulk/Batch

```
N,{Batch class} processes records without errors,"1. Ensure at least {N} records match batch criteria in QA
2. Execute the batch: Developer Console > Execute Anonymous > {code snippet}
3. Monitor batch job in Setup > Apex Jobs
4. Verify processed records","All matching records processed. {Expected field updates}. No governor limit errors in Apex Jobs.",
```

---

## Ordering Tests

1. Happy path scenarios first (most common user journeys)
2. Edge cases and error handling next
3. UI/layout verification
4. Regression tests last

Within happy path, order by frequency or importance of the scenario.
