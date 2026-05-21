---
name: propagate-prod-changes
description: Use when changes were made directly in production Salesforce and need to be propagated to lower environments and committed to git. Trigger when the user says "I made changes in prod", "propagate to lower envs", "sync prod changes", "pull this to dev/staging", or gives partial info like "I added a field and updated the layout". The skill fills gaps by checking the Setup Audit Trail directly.
---

# Propagate Prod-Direct Changes

When changes are made directly in production Salesforce (via UI or CLI), propagate them to lower environments and track them in git. The user may provide full or partial detail; this skill fills gaps by querying the Setup Audit Trail.

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated to your production org
- `git` with access to `origin`
- Lower environment orgs configured (dev, staging, etc.)

## Phase 1: Discovery via Setup Audit Trail

If the user hasn't named every changed component, check the audit trail. Note: `LAST_N_HOURS` is not supported on `SetupAuditTrail` - use an explicit UTC timestamp.

```bash
# Compute timestamp for N hours ago (default: 2 hours)
SINCE=$(date -u -v-2H '+%Y-%m-%dT%H:%M:%SZ')   # macOS
# SINCE=$(date -u -d '2 hours ago' '+%Y-%m-%dT%H:%M:%SZ')  # Linux
# Windows (PowerShell): $SINCE = (Get-Date).AddHours(-2).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')

sf data query \
  --query "SELECT CreatedBy.Name, CreatedDate, Action, Display, Section
           FROM SetupAuditTrail
           WHERE CreatedDate > ${SINCE}
           ORDER BY CreatedDate DESC" \
  --target-org YOUR_PROD_ORG
```

Scan results for entries in sections like `Customize Activities`, `Lightning Pages`, `Custom Fields`, `Validation Rules`, `Flows`, `Permission Sets`. Cross-check against what the user mentioned to catch anything they missed.

Audit trail `Action` to metadata type mapping:

| Action                              | Metadata type            |
| ----------------------------------- | ------------------------ |
| `createdCF`                         | `CustomField`            |
| `activitylayout`                    | `Layout` (Activity/Task) |
| `changedFlexiPage`                  | `FlexiPage`              |
| `created` / `changed` in VR section | `ValidationRule`         |
| `savedFlow` / `activatedFlow`       | `Flow`                   |

## Phase 2: Retrieve from Prod

Retrieve all changed components in one call. Mix metadata types freely:

```bash
sf project retrieve start \
  --metadata "CustomField:Object__c.MyField__c" \
              "Layout:Object__c-Object Layout" \
              "PermissionSet:MyPermSet" \
  --target-org YOUR_PROD_ORG
```

For Activity custom fields: retrieved files land under `objects/Activity/fields/`, not `objects/Task/fields/`, because the MDAPI uses Activity as the canonical object name. This is the correct location.

## Phase 3: Companion Changes

### Field description

If the retrieved field XML lacks `<description>`, add one before deploying. New fields should include a description explaining their purpose.

### Permission set FLS

If the field is new and a permission set should have read access, add FLS entries. For Activity/Task/Event fields, always add all three entries in the same permset deploy to avoid gaps:

```xml
<fieldPermissions>
    <editable>false</editable>
    <field>Activity.MyField__c</field>
    <readable>true</readable>
</fieldPermissions>
<fieldPermissions>
    <editable>false</editable>
    <field>Task.MyField__c</field>
    <readable>true</readable>
</fieldPermissions>
<fieldPermissions>
    <editable>false</editable>
    <field>Event.MyField__c</field>
    <readable>true</readable>
</fieldPermissions>
```

### Project documentation

Update your project's documentation (architecture docs, field inventories, etc.) to document the new field and any architectural decisions.

## Phase 4: Deploy in Order

### Critical sequencing rules

1. **Field before perm set.** Salesforce silently drops FLS entries for fields that don't yet exist in the target org. If the field already exists there, deploy perm set immediately.
2. **Layouts are always manual per-env** - CI/CD tools typically exclude Layout from auto-deploy. Deploy to each org individually using `--source-dir`.
3. **Perm set goes to all orgs including prod** - the field exists in prod but the FLS grant may be missing there too.

### Activity custom field: MDAPI workaround (required)

`--source-dir` on restricted picklist fields on Task/Event fails with "bad value for restricted picklist field". Use an MDAPI temp package:

```bash
mkdir -p .temp/deploy-myfield/objects

# .temp/deploy-myfield/package.xml
cat > .temp/deploy-myfield/package.xml << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<Package xmlns="http://soap.sforce.com/2006/04/metadata">
    <types>
        <members>Activity.MyField__c</members>
        <name>CustomField</name>
    </types>
    <version>64.0</version>
</Package>
EOF

# .temp/deploy-myfield/objects/Activity.object
cat > .temp/deploy-myfield/objects/Activity.object << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<CustomObject xmlns="http://soap.sforce.com/2006/04/metadata">
    <fields>
        <!-- paste full field XML body here (everything inside <CustomField>) -->
    </fields>
</CustomObject>
EOF

sf project deploy start \
  --metadata-dir .temp/deploy-myfield \
  --target-org YOUR_DEV_ORG --wait 10
```

This MDAPI approach works for all Activity custom fields regardless of picklist type.

### Standard field / perm set / layout deploy

```bash
# Non-Activity field
sf project deploy start \
  --source-dir force-app/main/default/objects/MyObject/fields/Field__c.field-meta.xml \
  --target-org YOUR_DEV_ORG --wait 10

# Permission set
sf project deploy start \
  --source-dir force-app/main/default/permissionsets/MyPermSet.permissionset-meta.xml \
  --target-org YOUR_DEV_ORG --wait 10

# Layout (quote the path - often contains spaces)
sf project deploy start \
  --source-dir "force-app/main/default/layouts/Object-Layout Name.layout-meta.xml" \
  --target-org YOUR_DEV_ORG --wait 10
```

### Deploy parallelism

Field deploys to multiple orgs are independent - run them together. Then perm set + layout together:

```bash
# Round 1: field to all lower envs (already in prod, skip)
sf project deploy start --metadata-dir .temp/deploy-field --target-org YOUR_DEV_ORG --wait 10 &
sf project deploy start --metadata-dir .temp/deploy-field --target-org YOUR_STAGING_ORG --wait 10 &
wait

# Round 2: perm set to all orgs + layout to lower envs, all in parallel
sf project deploy start --source-dir ...permset... --target-org YOUR_DEV_ORG --wait 10 &
sf project deploy start --source-dir ...permset... --target-org YOUR_STAGING_ORG --wait 10 &
sf project deploy start --source-dir ...permset... --target-org YOUR_PROD_ORG --wait 10 &
sf project deploy start --source-dir ...layout...  --target-org YOUR_DEV_ORG --wait 10 &
sf project deploy start --source-dir ...layout...  --target-org YOUR_STAGING_ORG --wait 10 &
wait
```

### What goes where

| Component                         | Dev org  | Staging org  | Prod org                             |
| --------------------------------- | -------- | ------------ | ------------------------------------ |
| New custom field                  | Deploy   | Deploy       | Already exists - skip                |
| Perm set FLS update               | Deploy   | Deploy       | Deploy (FLS may be missing in prod)  |
| Layout update                     | Deploy   | Deploy       | Already exists - skip                |
| Field description/metadata update | Deploy   | Deploy       | Deploy                               |

## Phase 5: Commit and Push

This is typically a chore (no story ID) unless it was part of a tracked story. Use a `chore/` branch if no story applies.

If your repo has worktree tooling that handles encryption keys or long paths, use that instead of a bare `git worktree add`.

Stage only the changed files:

```bash
git add force-app/main/default/objects/Activity/fields/MyField__c.field-meta.xml
git add "force-app/main/default/layouts/Object-Layout Name.layout-meta.xml"
git add force-app/main/default/permissionsets/MyPermSet.permissionset-meta.xml
```

After committing, verify the commit message looks correct:

```bash
git log -1 --format='%B'
```

PR targets your lowest environment branch (e.g., `qa`) by default. Include in the PR body which envs were deployed and what was already in prod.

## Common Pitfalls

| Symptom                                    | Cause                                         | Fix                                                                          |
| ------------------------------------------ | --------------------------------------------- | ---------------------------------------------------------------------------- |
| `LAST_N_HOURS` query error                 | Not supported on `SetupAuditTrail`            | Use `CreatedDate > YYYY-MM-DDTHH:MM:SSZ`                                     |
| "bad value for restricted picklist field"  | Deploying Activity field via `--source-dir`   | Use MDAPI temp package                                                       |
| FLS silently not applied                   | Field didn't exist yet when perm set deployed | Deploy field first, then perm set                                            |
| Activity FLS missing on Task/Event records | Only added `Activity.*` or `Task.*` entry     | Add all three: Activity + Task + Event                                       |
| Perm set not deployed to prod              | Assumed prod was already correct              | Perm set always goes to all orgs - FLS may be missing even when field exists |
