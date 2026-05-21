---
name: build-flow
description: Build or materially modify a Salesforce Flow XML file. Use when creating a new flow, adding elements to an existing flow, or restructuring flow logic. Not needed for trivial changes like updating a label or description.
---

# Salesforce Flow Builder

Build or materially modify a Salesforce Flow XML file.

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated
- Access to the target Salesforce org(s)
- Project using the standard `force-app/main/default/` source structure

## Before Writing Any XML

1. **Check your project's flow XML reference**: If your project maintains a flow XML reference guide, read the sections relevant to your flow type. This is the authoritative reference for all flow element types, trigger configurations, connectors, variables, operators, and patterns.

2. **Check existing flows for style**: Browse `force-app/main/default/flows/` and read 1-2 flows of the same type (before-save, after-save, screen, etc.) to match the project's conventions.

3. **Follow project naming conventions**:
   - API name: `Object_TriggerType_ShortDescription` (e.g., `Lead_BeforeSave_Set_Source`)
   - Label: underscores replaced with ` - ` (e.g., `Lead - BeforeSave - Set Source`)
   - Element names: PascalCase with underscores (e.g., `Check_Record_Type`, `Set_Default_Values`)

## Building the Flow

- Use `apiVersion` `62.0` (or match the highest version in existing flows)
- Always include the three `processMetadataValues` blocks: `BuilderType`, `CanvasMode` (`AUTO_LAYOUT_CANVAS`), `OriginBuilderType`
- Include `<environments>Default</environments>`
- Set `<status>Active</status>` - never deploy as Draft
- Include a `<description>` with a one-sentence summary
- Increment `locationY` by ~100-120 for each sequential element

## Key Gotchas

- **Before-save flows**: Cannot use Create/Update/Delete Records, Action Calls, Subflows, or Screens. Update `$Record` fields via assignments directly.
- **`$Record__Prior`**: Only available in after-save update-triggered flows, NOT in before-save flows. Use `filterFormula` with `ISCHANGED()` instead.
- **`assignNullValuesIfNoRecordsFound`**: Set to `true` when you need to null-check a Get Records result afterward.
- **Custom error `fieldSelection`**: Just the field API name as a string (e.g., `StageName`), not a nested object.
- **DML in loops**: Never. Build collections inside loops, perform DML after the loop ends.
- **XML escaping**: `&amp;` `&gt;` `&lt;` `&#39;` `&quot;` in formula expressions.
- **Fault connectors**: Every after-save flow with DML should have `<faultConnector>` on DML/action elements.

## After Building

- Deploy to your dev org first (per your deployment workflow)
- Deploy only the new/modified flow file(s) using `--source-dir`

```bash
sf project deploy start --source-dir force-app/main/default/flows/Your_Flow_Name.flow-meta.xml --target-org YOUR_DEV_ORG --wait 10
```
