---
name: report-development
description: Build, modify, or diagnose Salesforce reports (.report-meta.xml). Use when creating/editing Salesforce reports, picking report types (LeadList, OpportunityHistory, CampaignLead, CampaignWithCampaignMembers), choosing scope/interval enums, working around the .forceignore exclusion via temp MDAPI package, fixing NothingToDeploy errors on a report file, ReportFolder type errors, history-report filter semantics, or any work involving force-app/main/default/reports/*.report-meta.xml files.
---

# Report Development

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated
- Access to the target Salesforce org(s)
- Project using the standard `force-app/main/default/` source structure

## When To Use

- Creating a new report, modifying an existing one, or diagnosing a deploy error on a `.report-meta.xml`
- Understanding why a report deploy returns "NothingToDeploy" with no other context
- Picking the right `scope`, `interval`, or filter values for a report type

## Reports Are Org-Managed (Like List Views)

`.forceignore` typically excludes `**/reports/**` and `.gitignore` excludes the same. This means:

1. Source-format `.report-meta.xml` files in `force-app/main/default/reports/` are NOT tracked in git and will NOT deploy via `--source-dir` or `--metadata`
2. Edits go directly to the org via the temp MDAPI package pattern
3. After making changes in production, ask whether to replicate to lower envs

### Misleading Error: "NothingToDeploy"

`sf project deploy start --source-dir <report-file>` returns:

```
Error (NothingToDeploy): No local changes to deploy.
```

This does NOT mean the file is missing or unchanged - it means `.forceignore` excluded it. Always check `.forceignore` first when this error appears for a file you just wrote.

### Deploy Workflow (Temp MDAPI Package)

```bash
# 1. Create temp MDAPI structure (no -meta.xml suffix in metadata format)
mkdir -p .temp/mdapi-report/reports/<FolderApiName>
cp force-app/main/default/reports/<FolderApiName>/<ReportApiName>.report-meta.xml \
   .temp/mdapi-report/reports/<FolderApiName>/<ReportApiName>.report

# 2. Write package.xml
cat > .temp/mdapi-report/package.xml <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<Package xmlns="http://soap.sforce.com/2006/04/metadata">
    <types>
        <members><FolderApiName>/<ReportApiName></members>
        <name>Report</name>
    </types>
    <version>64.0</version>
</Package>
EOF

# 3. Validate, then deploy
sf project deploy validate --metadata-dir .temp/mdapi-report --target-org YOUR_PROD_ORG --wait 10
sf project deploy start --metadata-dir .temp/mdapi-report --target-org YOUR_PROD_ORG --wait 10
```

## Pre-Build Verification (Always)

Before writing the XML, verify against the org:

1. **Report type API name** - query `/services/data/v64.0/analytics/reportTypes`
2. **Valid scope values** - GET `/services/data/v64.0/analytics/report-types/<TYPE>` and read `reportTypeMetadata.scopeInfo`
3. **Available column API names** - same describe response, under `reportTypeMetadata.categories[*].columns`

The CLI calls require an empty body piped via stdin:

**Windows (PowerShell):** `"{}" | sf api request rest "<URL>" --method GET --target-org <org>`

**macOS:** `echo "{}" | sf api request rest "<URL>" --method GET --target-org <org>`

Without the empty-body pipe, the call hangs on "Input must be provided either through stdin or as a prompt argument when using --print".

## Report Type API Names

| Subject                           | Report Type                   |
| --------------------------------- | ----------------------------- |
| Lead reports                      | `LeadList` (NOT `Lead`)       |
| Lead history reports              | `LeadAuditHistory`            |
| Opportunity reports               | `Opportunity`                 |
| Opportunity history reports       | `OpportunityHistory`          |
| Campaign-influenced opportunities | `OpportunityCampaign`         |
| Campaign members                  | `CampaignWithCampaignMembers` |
| Campaigns with leads              | `CampaignLead`                |

## Scope Values By Report Type

Scope values are report-type-specific. **Do not assume Lead reports use `org` universally** - that's only `LeadList`.

| Report Type          | Valid `<scope>` Values                              |
| -------------------- | --------------------------------------------------- |
| `LeadList`           | `org`, `mine`, `myteam`, `queue`                    |
| `LeadAuditHistory`   | `organization`, `user`, `team`, `useronly`, `queue` |
| `Opportunity`        | `organization`, `mine`, `myteam`                    |
| `OpportunityHistory` | `organization`, `user`, `team`, `useronly`, `queue` |

When in doubt: GET `/services/data/v64.0/analytics/report-types/<TYPE>` and read `reportTypeMetadata.scopeInfo.values`.

## Date Interval (`<interval>`) Enum

The `UserDateInterval` enum is internally inconsistent. Don't pattern-match - check the table:

| Period  | Calendar               | Fiscal                        |
| ------- | ---------------------- | ----------------------------- |
| Year    | `INTERVAL_THISYEAR`    | `INTERVAL_CURFY`              |
| Quarter | `INTERVAL_THISQUARTER` | `INTERVAL_CURFQ`              |
| Month   | `INTERVAL_THISMONTH`   | `INTERVAL_CURFM`              |
| Week    | `INTERVAL_THISWEEK`    | (no fiscal-week abbreviation) |
| Day     | `INTERVAL_TODAY`       | -                             |

`INTERVAL_CURWEEK` and `INTERVAL_CURRENT_WEEK` are NOT valid - both fail validation.

Common past intervals: `INTERVAL_LASTWEEK`, `INTERVAL_LAST7DAYS`, `INTERVAL_LAST30DAYS`, `INTERVAL_LASTMONTH`, `INTERVAL_LASTQUARTER`, `INTERVAL_LASTFY`, `INTERVAL_LASTNDAYS` (with `<endDate>N</endDate>`).

## Field Reference Names

Different report types use different field reference names for the same underlying field. Common pitfalls:

**LeadList:** Owner = `OWNER`. Standard: `FIRST_NAME`, `LAST_NAME`, `COMPANY`, `EMAIL`, `LEAD_SOURCE`, `STATUS`, `CREATED_DATE`, `LAST_ACTIVITY`. Custom: `Lead.Field__c`.

**LeadAuditHistory:** Has two distinct categories:

- History columns: `CREATED` (Edited By), `CREATED_DATE` (Edit Date), `field_key` (Field/Event), `OLDVAL`, `NEWVAL`, `parent_id`
- Lead columns: `LEAD_OWNER`, `FIRST_NAME`, `LAST_NAME`, `COMPANY`, `STATUS`, `LEAD_ID`. Custom Lead fields: `Lead.Field__c`.

**Opportunity:** Owner = `FULL_NAME` (NOT `OWNER`). Standard: `OPPORTUNITY_NAME`, `ACCOUNT_NAME`, `STAGE_NAME`, `CLOSE_DATE`, `LEAD_SOURCE`, `CREATED_DATE`, `LAST_ACTIVITY`, `NEXT_STEP`, `PROBABILITY`, `FORECAST_CATEGORY`. Custom: `Opportunity.Field__c`. Cross-object: `Account.Field__c`.

**CampaignLead:** Lead Status = `LEAD_STATUS` (NOT `STATUS`). Standard Lead columns: `FIRST_NAME`, `LAST_NAME`, `COMPANY`, `EMAIL`, `LEAD_OWNER`, `LEAD_ID`. Custom Lead fields: `Lead.Field__c`.

**CampaignContact:** Account Name = `ACCOUNT.NAME` (literal period, NOT `ACCOUNT_NAME`). Standard Contact columns: `FIRST_NAME`, `LAST_NAME`, `EMAIL`, `TITLE`. Custom Contact fields: `Contact.Field__c`.

**CampaignWithCampaignMembers:** Exposes Campaign + CampaignMember columns ONLY. Lead/Contact custom fields are NOT visible. To filter or display a Lead-only or Contact-only custom field, use `CampaignLead` or `CampaignContact` instead.

Verify field exposure via the report-type describe endpoint - read `reportTypeMetadata.categories[*].columns`:

```bash
echo "{}" | sf api request rest "/services/data/v64.0/analytics/report-types/<TYPE>" --method GET --target-org <org>
```

Or via an existing report's describe: `/services/data/v64.0/analytics/reports/<REPORT_ID>/describe`.

## Field Length Limits

| Field                          | Max length |
| ------------------------------ | ---------- |
| Report `<name>` (display name) | 40 chars   |
| Report `<description>`         | 255 chars  |

Compose XML with these budgets up front - the validate step rejects long values 1:1 (no truncation; deploy fails with `Value too long for field: Name maximum length is:40` or `Description maximum length is:255`).

## Format vs Aggregates: Prefer Summary

Matrix reports require at least one explicit `<aggregates>` element. Without it the deploy fails with:

```
agg: Specify at least one summary field for matrix reports.
```

The default record-count of `Summary` format is implicit; `Matrix` is not. Default to **`Summary` format with two `<groupingsDown>` blocks** for cross-tab views unless stakeholders specifically need the Matrix visual layout. Users can toggle to Matrix in the UI on a deployed report.

## ReportFolder is Not a Valid MDAPI Type (v64.0)

`<types><name>ReportFolder</name></types>` in `package.xml` returns `Unknown type name 'ReportFolder'`. Folders must be created out-of-band before deploying reports into them:

```bash
sf data create record --sobject Folder \
  --values "DeveloperName=My_Folder Name='My Folder' Type=Report AccessType=Public" \
  --target-org <org>
```

After the folder exists, deploy reports normally with `<members>FolderApiName/ReportApiName</members>` under `<name>Report</name>`. The `*.reportFolder-meta.xml` source-format file at `force-app/main/default/reports/<Folder>-meta.xml` is for documentation - it does not deploy via standard MDAPI in v64.0. For multi-env parity, run the `sf data create record` step against each target org.

## History Report Filter Semantics

In history report types (`LeadAuditHistory`, `OpportunityHistory`), the `field_key` filter takes the **history-display label**, not the SObject column value:

| You Want                 | `field_key` Filter Value | Underlying `History.Field` Value |
| ------------------------ | ------------------------ | -------------------------------- |
| Lead Status changes      | `Lead Status`            | `Status`                         |
| Lead Owner reassignments | `Lead Owner`             | `Owner`                          |
| Stage changes            | `Stage`                  | `StageName`                      |

Verify after deploy by running the report once and confirming row count > 0. If the report is empty but you know changes exist, the filter value is wrong.

## Metadata Structure Rules

1. **Never duplicate grouping fields in columns** - if a field is in `<groupingsDown>`, do NOT include it in `<columns>` (deploy fails with "You can't include groupings in the selected columns list")
2. **`<timeFrameFilter>` is optional** - some report types reject it. Remove if deployment fails with "report type does not support time frame filter"
3. **Folder structure**: `reports/<FolderApiName>/<ReportApiName>.report-meta.xml` (source format) or `reports/<FolderApiName>/<ReportApiName>.report` (metadata format). The folder name in the file path must equal `<FolderApiName>` from `package.xml` `<members>`
4. **Folder metadata** (`*.reportFolder-meta.xml`) only needed when creating a new folder - if the folder exists in the org, deploy reports without it
5. When the folder needs creating, include `<folderShares>` with `AllInternalUsers` + `Manage` access for shared folders

## Field History Retention

Standard field history retention is 18 months. Older history rows do not appear in history reports unless Field Audit Trail (FAT) is enabled. Flag this caveat to stakeholders if they ask for >18-month windows.

## Common Deploy Errors

| Error                                                                                   | Cause                                                                   | Fix                                                                                  |
| --------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `NothingToDeploy: No local changes to deploy`                                           | `.forceignore` excludes the file                                        | Use `--metadata-dir` with temp MDAPI package                                         |
| `Error parsing file: 'INTERVAL_X' is not a valid value for the enum 'UserDateInterval'` | Made-up interval name                                                   | Check the Date Interval table above                                                  |
| `scope: value "X" is not one of the picklist choices`                                   | Wrong scope for this report type                                        | Read `reportTypeMetadata.scopeInfo` from describe                                    |
| `invalid report type`                                                                   | Wrong report type API name                                              | Query `/services/data/v64.0/analytics/reportTypes`                                   |
| `Invalid value specified: FIELD_NAME`                                                   | Field reference name differs from this report type                      | Run report describe to get valid columns                                             |
| `You can't include groupings in the selected columns list`                              | Grouping field also listed in `<columns>`                               | Remove the grouping field from `<columns>`                                           |
| Report deploys but returns 0 rows                                                       | Filter value uses wrong format (e.g. API name instead of history label) | Run the deployed report and inspect filter values; check label vs API name semantics |

## Deployment Verification

After deploying, validate live data:

```bash
# Get report ID
sf data query --query "SELECT Id, DeveloperName, FolderName FROM Report WHERE DeveloperName = '<ApiName>'" --target-org <org>

# Run report (verifies filters return rows)
"{}" | sf api request rest "/services/data/v64.0/analytics/reports/<REPORT_ID>?includeDetails=false" --method GET --target-org <org>
```

If `factMap.T!T.aggregates[0].value > 0`, the report is returning data. If 0 with no other context, suspect a filter value mismatch.
