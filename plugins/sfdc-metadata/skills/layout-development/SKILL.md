---
name: layout-development
description: Edit, retrieve, or diagnose Salesforce classic page layouts (.layout-meta.xml). Use when adding/removing/reordering fields on a layout, adding or removing layout sections (sidebar, related list, button row, highlights panel), diagnosing why a field appears on the FlexiPage but not the edit modal, pulling layouts from an org, manual per-env deployment of Layout metadata (excluded from most CI/CD pipelines), deciding whether a managed-package layout should be tracked, or any work involving force-app/main/default/layouts/*.layout-meta.xml files.
---

# Page Layout Development

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated
- Access to the target Salesforce org(s)
- Project using the standard `force-app/main/default/` source structure

## When To Use

- Adding, removing, or reordering fields on a classic page layout
- Adding or removing a layout section (sidebar, related list, button row, highlights panel)
- Diagnosing why a field appears on the FlexiPage but not the edit modal (or vice versa)
- Pulling down a fresh layout from an org to update it locally
- Deciding whether a newly-retrieved managed-package layout should be tracked

## Layouts Are Tracked Metadata, But Manually Deployed

Page layouts live in `force-app/main/default/layouts/` and travel through git like any other tracked metadata - PRs surface diffs for review, history captures what changed, and `git diff` against a fresh org retrieve catches drift. Most CI/CD tools (e.g., Gearset) exclude `Layout` from their auto-deploy filter, so PR merges do NOT auto-deploy layouts to any org. Deploys are manual per-env via `sf project deploy start --metadata Layout --target-org <org>`.

This is intentional. Layouts can produce noisy or risky diffs (related-list config, miniLayout fields, related-list buttons), and the recommended practice is for a human to authorize each environment's deploy rather than letting automation push everything automatically.

## Curation Criteria (What Gets Tracked)

`.forceignore` and `.gitignore` keep managed-package and rarely-edited standard-object layouts out of `force-app/`. The positive rule for "do I track this layout?":

**Track** if the parent object is:

- A custom object (`*__c`), OR
- A standard object your team actively customizes (e.g., Account, Contact, Lead, Opportunity, Campaign, Case, Task, Event, User)

**Exclude** otherwise (managed packages, standard objects your team doesn't customize, deprecated SF features). Add to the `**/layouts/<Prefix>-*` exclusion list in both `.forceignore` and `.gitignore` as new noise surfaces.

When in doubt: if the layout has team-edited sections or custom-field references, track it. If it's still the SF-shipped default, exclude.

## Filename Convention (Spaced)

Layout filenames are `<ObjectApiName>-<Display Name> Layout.layout-meta.xml`. Display names contain spaces. Example: `Lead-Lead Layout.layout-meta.xml`, `Opportunity-Opportunity Layout.layout-meta.xml`.

Always quote the path on the CLI:

```bash
sf project deploy start --source-dir 'force-app/main/default/layouts/Lead-Lead Layout.layout-meta.xml' --target-org YOUR_DEV_ORG --wait 10
```

The space-bearing filename is also why `.forceignore`/`.gitignore` patterns use the prefix-anchored form `**/layouts/<Prefix>-*` rather than full-name globs.

## Three-Layer Field Visibility Cross-Reference

When adding a new controlling value (a new Stage, picklist value, etc.) on a dependent picklist, the classic layout is one of **three layers** that all need updating:

1. Field-metadata controlling-field dependencies
2. FlexiPage component visibility rules (where Dynamic Forms is used)
3. Classic page layout placement

For objects using Dynamic Forms on the FlexiPage, the classic layout backs the edit modal and mobile only - fields still need to live on the layout for those surfaces even when the FlexiPage is the primary record-page renderer.

## XML Quirks

### `<layoutSections>` Ordering

Sections render top-to-bottom in document order. Reordering = move the `<layoutSections>` block in the file. There is no separate `<order>` attribute.

### `<miniLayout>` (Hover Cards)

The `<miniLayout>` element controls hover-card content (mini view shown when you hover over a related-list link or a record reference). Limited to ~5 fields per Salesforce's hover-card rendering. Do NOT confuse with `<summaryLayout>` (highlights panel).

### `<summaryLayout>` (Highlights Panel)

Drives the compact band at the top of the record page. Two formats:

- `<summaryLayoutStyle>Default</summaryLayoutStyle>` - standard horizontal layout
- Highlights-panel field count is governed by the `<summaryLayoutItems>` collection; rendering is right-justified left-to-right.

### `<relatedLists>` (Related Lists)

Each `<relatedLists>` block defines one related list. Required: `<relatedList>` (the parent-relationship name) and the `<fields>` collection. Optional: `<sortField>`, `<sortOrder>`, `<customButtons>`, `<excludeButtons>`.

`<excludeButtons>` lists _standard_ buttons hidden from the related list (e.g., `<excludeButtons>New</excludeButtons>` removes the New button). It does NOT remove custom buttons - those are governed by `<customButtons>` opt-in.

### `<customButtons>` and `<excludeButtons>` Semantics

- `<customButtons>` is opt-in: list every custom button you want shown on the layout's button row.
- `<excludeButtons>` is opt-out: list every standard button you want hidden. Standard buttons not listed remain visible.

### Multi-Record-Type Sections

A field is included on the layout via `<layoutItems>`. To hide a field per record type, use **field-level `<recordTypeVisibility>`** on the field-metadata file, not the layout XML. Layouts do not branch by record type - the per-record-type layout assignment lives in `Profile.layoutAssignments` (org-managed; not tracked here).

### `<showInlineHelpText>` Per Item

Each `<layoutItems>` entry can set `<showInlineHelpText>true</showInlineHelpText>` to render the field's `<inlineHelpText>` next to the label. Default is true. Only set `false` deliberately.

### `<behavior>` Per Item

Each layout item has a `<behavior>` of `Edit`, `Required`, or `Readonly`. `Required` on the layout enforces a non-null check for that profile/layout combination - separate from the field's `<required>true</required>` metadata flag. Use the field flag for org-wide required, layout `Required` for per-context required.

**Layout-`Required` is UI-only.** It enforces only on saves through the Lightning UI. The Salesforce API, Apex DML, the Bulk API, and managed-package integrations bypass it entirely.

Practical implication: layout-`Required` does not protect data quality across all data entry paths - it only blocks human users in the UI. If the goal is genuine "field must be populated" enforcement across all paths, use a validation rule (or `<required>true</required>` at the field-metadata level for hard requirements). Layout-`Required` is appropriate for "nudge the human at create time" only.

When auditing an object's data-quality posture, list the fields with `<behavior>Required</behavior>` separately from validation rules - they enforce different things on different paths.

## Deployment Workflow (Manual Per-Env)

Most CI/CD tools exclude `Layout`, so PR merges do not deploy layouts. Run the deploy explicitly to each org you want updated.

Recommended flow:

1. Edit the layout file in your feature branch
2. Deploy to dev first: `sf project deploy start --source-dir '<file>' --target-org YOUR_DEV_ORG --wait 10`
3. Validate visually in dev
4. Commit and push the branch, open a PR so the diff is reviewable
5. After merge, deploy to each remaining org explicitly:
   ```bash
   sf project deploy start --metadata Layout --target-org YOUR_QA_ORG --wait 30
   sf project deploy start --metadata Layout --target-org YOUR_STAGING_ORG --wait 30
   sf project deploy start --metadata Layout --target-org YOUR_PROD_ORG --wait 30
   ```
   Or scope down to a single layout with `--source-dir '<file>'` to deploy only what changed.

The git PR is the audit trail; the per-env `sf project deploy` calls are the orchestration. Both are required - skipping the PR loses history; skipping any of the deploys leaves that org out of sync.

For prod-first scenarios (admin edited a layout in prod, then backfill git): retrieve from prod with `sf project retrieve start --metadata Layout --target-org YOUR_PROD_ORG`, audit the diff, commit on a chore branch, PR the branch, then deploy down to lower envs to align them.

## Common Deployment Errors

| Error                                                              | Cause                                              | Fix                                                                                             |
| ------------------------------------------------------------------ | -------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `Cannot deploy: layout file path exceeds maximum length` (Windows) | Long display name + deep worktree nesting          | `git config --global core.longpaths true` (one-time)                                            |
| `Field <name> not found on object`                                 | Layout references a field not yet in the org       | Deploy the field first, then the layout                                                         |
| `Component dependency: profile X has assignment to layout Y`       | Profile `layoutAssignments` references this layout | Update the profile assignment in the org before changing layout name                            |
| Retrieve includes a managed-package layout you don't want          | New vendor product or feature added to the org     | Add `**/layouts/<Prefix>-*` to both `.forceignore` and `.gitignore`                             |
