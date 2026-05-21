---
name: sfdc-retrieve
description: Retrieves Salesforce metadata from the connected org using the project's package.xml manifest. Use when the user asks to retrieve, pull, sync, or download metadata from a Salesforce org, or wants to refresh local source from the org.
---

# Salesforce Metadata Retrieval

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated to the target org
- Project using the standard `force-app/main/default/` source structure with a `package.xml` manifest

## Workflow

```text
Retrieve Metadata Progress:
- [ ] 1) Confirm target org and auth status
- [ ] 2) Run metadata retrieve using package.xml
- [ ] 3) Report results and handle errors
```

### Step 1: Confirm target org

Run from the project root:

```bash
sf org display --target-org YOUR_PROD_ORG
```

If the user specifies a different org alias, use that instead. If auth has expired, prompt the user to re-authenticate:

```bash
sf org login web --alias YOUR_PROD_ORG
```

### Step 2: Run metadata retrieve

```bash
sf project retrieve start --manifest package.xml --target-org YOUR_PROD_ORG --wait 30
```

The `package.xml` at the project root defines which metadata types to retrieve. Common types include: ApexClass, ApexTrigger, CustomObject, CustomField, Flow, Layout, Profile, PermissionSet, ValidationRule, Workflow.

Retrieved source lands in `force-app/main/default/` per `sfdx-project.json`.

### Step 3: Report results

After retrieval completes:

- If exit code is 0: Report "Metadata retrieval completed successfully"
- If exit code is non-zero or errors occurred: Report "Metadata retrieval failed" and mention the error
- Do not provide detailed summaries of components, warnings, or counts

## Folder-Based Type Limitation

Dashboard, Document, EmailTemplate, and Report are folder-based types. The wildcard `*` in `package.xml` only retrieves **unfiled/root-level items**, not items inside folders.

If the user needs folder contents, enumerate folders first:

```bash
sf org list metadata --metadata-type DashboardFolder --target-org YOUR_PROD_ORG
sf org list metadata --metadata-type DocumentFolder --target-org YOUR_PROD_ORG
sf org list metadata --metadata-type EmailFolder --target-org YOUR_PROD_ORG
sf org list metadata --metadata-type ReportFolder --target-org YOUR_PROD_ORG
```

Then retrieve specific folders by adding them as members in a separate manifest or via `--metadata`:

```bash
sf project retrieve start --metadata "Report:FolderName" --target-org YOUR_PROD_ORG
```

## Common Errors

| Error                                              | Fix                                                                      |
| -------------------------------------------------- | ------------------------------------------------------------------------ |
| `The org cannot be found`                          | Re-authenticate: `sf org login web --alias YOUR_PROD_ORG`               |
| `CONN_TIMEOUT` or `ETIMEDOUT`                      | Retry with `--wait 60`, or retrieve fewer types at a time                |
| `Entity of type X is not available`                | Remove that type from the retrieve; it may not exist in this org edition |
| `socket hang up`                                   | Network issue; retry the command                                         |
| `insufficient access rights on cross-reference id` | The authenticated user lacks permissions for that metadata type          |

## Selective Retrieval

To retrieve a subset of types instead of the full manifest, use `--metadata`:

```bash
sf project retrieve start --metadata "ApexClass,ApexTrigger,CustomObject" --target-org YOUR_PROD_ORG
```

Or use a purpose-specific manifest from the `manifest/` directory if your project maintains per-scope manifests.
