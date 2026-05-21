---
name: build-analytics-lwc
description: Scaffold a new parameterized analytics dashboard LWC. Use when the user asks to build a new dashboard, build a metrics LWC, replicate a dashboard pattern for a different domain, or "make a campaign-attendance dashboard for event Y." Covers the three-layer Apex backing, the FlexiPage AppPage + Tab + PermSet wiring, and the Chart.js / FLS gotchas.
---

# Build Analytics LWC

Scaffold a parameterized analytics dashboard: Chart.js LWC on top of a three-layer Apex backing, with FlexiPage + Tab + PermSet wiring.

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated
- Access to the target Salesforce org(s)
- Project using the standard `force-app/main/default/` source structure
- Chart.js static resource already deployed to your org (v3.9.1 recommended - see gotchas)

## Trigger Conditions

Activate on any of: "build a new dashboard", "build an analytics LWC", "build a metrics LWC", "replicate the dashboard pattern for X", "make a campaign-attendance dashboard for event Y", "stand up a pipeline dashboard", or any request for a Chart.js-on-Apex parameterized dashboard.

## Required Inputs (Gather Before Scaffolding)

- **Parent record / scope query.** What is the root parameter (Campaign Id, Account Id, Date range)? How does the Selector discover the full scope (hierarchy, name-filter siblings, related roster)?
- **Design attributes.** Which inputs become `@api` properties on the LWC and `<componentInstanceProperties>` on the FlexiPage? Goal targets, display name, name filter, etc.
- **Chart types needed.** Bar / donut / line / matrix table. Drives the canvas count and the click-through plan.
- **Target users.** Drives `tabSettings` visibility and `applicationVisibilities` on the permset (default: `standard__LightningSales` + `standard__LightningSalesConsole`).
- **Goal targets.** Per-instance only - default values are display-only and override via Lightning App Builder.

## File Checklist (Deploy Order)

| #   | File                                                                 | Purpose                                                                                                                             |
| --- | -------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| 1   | `classes/<X>Selector.cls` + test                                     | All SOQL, no business logic                                                                                                         |
| 2   | `classes/<X>Service.cls` + test                                      | DTOs, dedup, aggregation                                                                                                            |
| 3   | `classes/<X>MetricsController.cls` + test                            | One `@AuraEnabled(cacheable=true)` method                                                                                           |
| 4   | `lwc/<x>Dashboard/{js,html,css,js-meta.xml}`                         | Bundle. Targets BOTH `lightning__AppPage` AND `lightning__RecordPage`                                                               |
| 5   | `staticresources/chartjs.*`                                          | Reuse the existing Chart.js zip - do NOT redeploy unless upgrading                                                                  |
| 6   | `flexipages/<X>_Dashboard.flexipage-meta.xml`                        | AppPage with seeded design-attribute values                                                                                         |
| 7   | `tabs/<X>_Dashboard.tab-meta.xml`                                    | Custom tab. Pick an SLDS motif (`Custom36: Goals` for KPI; `Custom23: Money` for revenue; `Custom19: Day` for events)               |
| 8   | `permissionsets/<X>_Dashboard_Access.permissionset-meta.xml`         | Apex class access (Controller only - Service / Selector are not `@AuraEnabled`), tab visibility, app visibilities. NO field perms   |
| 9   | PATCH your shared field-access permission set                        | Add any new FLS reads the Selector requires. Two-tier model: never put FLS on the dashboard-specific permset                        |

## Procedural Recipe

1. **Selector**. `with sharing`, no DML, methods take `Set<Id>` and return `List<SObject>` or `AggregateResult`. Bulk-safe by construction. Use `AggregateResult` with `GROUP BY` for rollups instead of in-Apex counting.

2. **Service**. Two nested DTOs - `<X>Inputs` (raw fetched data) and `<X>Metrics` (LWC contract). Every nested field on the Metrics DTO is `@AuraEnabled`. Split `fetchAll` (queries) from `buildMetrics` (pure aggregation). Dedup identities by lowercase-trimmed email (Contact wins over Lead post-conversion). Strip `Email` from any record before it reaches the Controller - the DTO carries aggregate counts plus a small name allowlist, never row-level identities (PHI/PII discipline).

3. **Controller**. Thin `@AuraEnabled(cacheable=true)` method that orchestrates `Service.fetchAll` + `Service.buildMetrics`. No logic of its own. `cacheable=true` enables `@wire` + `refreshApex`. The Controller is the only Apex class granted via the permset.

4. **LWC bundle** (4 files). The `js-meta.xml` MUST declare both `lightning__AppPage` and `lightning__RecordPage` so the same component works standalone (App Launcher tab) or on a parent record page (auto-resolves via `@api recordId`). Resolve the parent id through `effectiveParentId` getter: `recordId || parentId`. Load Chart.js once via `loadScript(this, chartjs + '/chart.min.js')` in `renderedCallback`. Use `@wire(getMetrics, {...})` and store `wiredResult` for `refreshApex` on the manual Refresh button.

5. **Static resource**. Reuse the existing Chart.js static resource - do NOT re-zip or redeploy unless intentionally upgrading the version. See Chart.js gotcha below.

6. **FlexiPage**. `<type>AppPage</type>`, `flexipage:defaultAppHomeTemplate`, ONE `componentInstance` referencing `c:<x>Dashboard`. Seed every design attribute inline via `<componentInstanceProperties>` for the specific instance (parent id, display name, goal targets, etc.). Future instances override via Lightning App Builder rather than redeploying the FlexiPage.

7. **Tab**. Custom tab pointing at the FlexiPage. Pick a motif by category. Match label and API name conventions across artifacts.

8. **PermSet**. Include only: `<applicationVisibilities>` for `standard__LightningSales` and `standard__LightningSalesConsole`, `<classAccesses>` for the Controller, `<tabSettings>` for the dashboard tab. NO `<fieldPermissions>`, NO `<objectPermissions>`.

9. **Shared field-access permset patch**. Any new field the Selector reads needs a `<fieldPermissions>` entry in your shared read-access permission set. Keep the two-tier model - dashboard-specific permset stays clean.

## Deploy Order

1. New custom fields first (if any) - FLS for non-existent fields is silently dropped.
2. Everything else in one transaction: Apex classes, LWC bundle, FlexiPage, Tab, both permsets.
3. Run `--tests RunSpecifiedTests` with the three new test classes.
4. Deploy to dev org first, then promote through environments.

## Verification

```bash
# Confirm artifacts exist post-deploy
sf data query --query "SELECT Id FROM ApexClass WHERE Name = '<X>MetricsController'" --target-org YOUR_PROD_ORG
sf data query --query "SELECT Id FROM PermissionSet WHERE Name = '<X>_Dashboard_Access'" --target-org YOUR_PROD_ORG
sf data query --query "SELECT Id FROM CustomTab WHERE Name = '<X>_Dashboard'" --target-org YOUR_PROD_ORG

# Assign to yourself
sf org assign permset --name <X>_Dashboard_Access --target-org YOUR_PROD_ORG

# Open the dashboard
sf org open --path lightning/n/<X>_Dashboard --target-org YOUR_PROD_ORG
```

Smoke-test in your production or representative staging org - dev orgs often have no data for the domain you're visualizing.

## Gotchas

- **Chart.js v3.9.1 only.** v4.x has Lightning Locker / LWS issues. Reuse the existing `chartjs` static resource; do not re-zip.
- **Chart.js `onClick` does not fire on axis-label clicks** - only on chart elements (bars, points). For label-area click-through, attach a manual `addEventListener('click', ...)` to the canvas DOM element after Chart creation, and compute the hit area against `chart.scales.<axis>.right`. Pair with a `mousemove` listener that flips the cursor to `pointer` only inside the click region.
- **LWS strips object content from `console.log`.** Object literals show as `{}`. For diagnostic output use string concatenation: `console.log("[X] x=" + x + " yRight=" + r)`.
- **First-alphabetical record != parent record.** Collections ordered by Name put the alphabetically-first sibling at index 0, not the parent. Resolve by id match: `records.find(r => r.id === parentId)`, with first-in-scope as fallback.
- **LWC bundle cache is sticky.** After deploying a new LWC version, append `?_t=<timestamp>` to the URL or close the dashboard tab and reopen via App Launcher to force a fresh bundle fetch. A hard refresh alone is sometimes not enough.
- **No em dashes in user-facing dashboard text.** Use hyphens or colons.
- **PHI/PII discipline.** Service strips `Email` before the DTO leaves Apex. Aggregates and small name allowlists only. Tooltips and table cells must never expose row-level identities.
- **Open hyperlinks in new tabs** by convention: `target="_blank" rel="noopener noreferrer"`. Use plain `<a href="/{recordId}">` for native click-through inside this LWC family - NOT `lightning/navigation`.
- **Title attribute on hyperlinks** for any name that could truncate - shows the full name on hover.

## Templates

### LWC `js-meta.xml`

```xml
<?xml version="1.0" encoding="UTF-8" ?>
<LightningComponentBundle xmlns="http://soap.sforce.com/2006/04/metadata">
    <apiVersion>62.0</apiVersion>
    <isExposed>true</isExposed>
    <masterLabel><X> Dashboard</masterLabel>
    <targets>
        <target>lightning__AppPage</target>
        <target>lightning__HomePage</target>
        <target>lightning__RecordPage</target>
    </targets>
    <targetConfigs>
        <targetConfig targets="lightning__AppPage,lightning__HomePage">
            <property name="parent<X>Id" type="String" label="Parent <X> Id" />
            <!-- additional properties -->
        </targetConfig>
        <targetConfig targets="lightning__RecordPage">
            <objects><object><ParentObject></object></objects>
            <!-- same properties WITHOUT parent<X>Id; recordId auto-binds -->
        </targetConfig>
    </targetConfigs>
</LightningComponentBundle>
```

### LWC `.js` shape

```javascript
import { LightningElement, api, wire } from "lwc";
import { loadScript } from "lightning/platformResourceLoader";
import { refreshApex } from "@salesforce/apex";
import chartjs from "@salesforce/resourceUrl/chartjs";
import getMetrics from "@salesforce/apex/<X>MetricsController.get<X>Metrics";

export default class <X>Dashboard extends LightningElement {
  @api recordId;
  @api parent<X>Id;
  // additional @api design attributes

  chartJsLoaded = false;
  chartInstances = {};
  wiredResult;
  metrics;
  error;
  // canvas-listener handles for cleanup
  labelClickHandler; labelMoveHandler; labelCanvas;

  @wire(getMetrics, { parentId: "$effectiveParentId" /* etc */ })
  wired(result) {
    this.wiredResult = result;
    if (result.data) this.metrics = result.data;
    if (result.error) this.error = result.error.body?.message;
  }

  renderedCallback() {
    if (this.chartJsLoaded) return;
    loadScript(this, chartjs + "/chart.min.js")
      .then(() => { this.chartJsLoaded = true; this.renderCharts(); })
      .catch((e) => { this.error = "Chart.js load failed: " + e.message; });
  }

  disconnectedCallback() {
    this.labelCanvas?.removeEventListener("click", this.labelClickHandler);
    this.labelCanvas?.removeEventListener("mousemove", this.labelMoveHandler);
  }

  handleRefresh() { refreshApex(this.wiredResult); }

  // axis-label click (Chart.js onClick does not fire here)
  labelHit(event, chart) { return event.offsetX < chart.scales.y.right; }

  get effectiveParentId() { return this.recordId || this.parent<X>Id; }
  get hasData() { return !!this.metrics; }
  // additional getters: headerTitle, kpiTiles, goalCards, tableRows, etc.
}
```

### LWC `.html` shape

```html
<template>
  <div class="wrap">
    <header><h1>{headerTitle}</h1></header>

    <template lwc:if="{error}">
      <div class="error-card">{error}</div>
    </template>

    <template lwc:if="{hasData}">
      <section class="kpi">
        <template for:each="{kpiTiles}" for:item="t">
          <div key="{t.key}">{t.value}</div>
        </template>
      </section>

      <div class="chart-wrap">
        <canvas data-id="<chartName>"></canvas>
      </div>

      <table>
        <tbody>
          <template for:each="{tableRows}" for:item="r">
            <tr key="{r.id}">
              <td>
                <a
                  href="{r.url}"
                  target="_blank"
                  rel="noopener noreferrer"
                  title="{r.fullName}"
                >
                  {r.name}
                </a>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </template>
  </div>
</template>
```

### LWC `.css` shape

```css
:host {
  --primary: #002b5c;
  --primary-2: #0f4c81;
  --accent: #00a878;
  --highlight: #f2994a;
  --bg: #f7f9fb;
  --card: #ffffff;
  --text: #1a2b3c;
  --muted: #6b7785;
  --border: #e2e8f0;
  display: block;
  background: var(--bg);
  color: var(--text);
}
.wrap {
  max-width: 1280px;
  margin: 0 auto;
  padding: 24px;
}
.wrap a {
  color: inherit;
  text-decoration: none;
}
.wrap a:hover {
  text-decoration: underline;
}
```

### Apex Selector skeleton

```apex
public with sharing class <X>Selector {
  public List<SObject> findScope(Id parentId, String filter) { /* SOQL */ }
  public List<AggregateResult> getCountsByGroup(Set<Id> ids) { /* SOQL */ }
  public Set<Id> getRelatedIds(Set<Id> ids) { /* SOQL */ }
  // Set<Id> in, List<SObject> or AggregateResult out. Bulk-safe. No DML.
}
```

### Apex Service skeleton

```apex
public with sharing class <X>Service {
  public class <X>Inputs { /* raw fetched lists */ }

  public class <X>Metrics {
    @AuraEnabled public Datetime generatedAt;
    @AuraEnabled public Integer totalCount;
    @AuraEnabled public List<RowDTO> rows;
    // every nested field @AuraEnabled
  }

  public static <X>Inputs fetchAll(Id parentId, /* params */) { /* selector calls */ }
  public static <X>Metrics buildMetrics(<X>Inputs inp) {
    // dedup, aggregate, strip Email, build DTO
  }

  @TestVisible private static Map<String, Object> dedupByEmail(...) { }
  @TestVisible private static Boolean classify(...) { }
}
```

### Apex Controller skeleton

```apex
public with sharing class <X>MetricsController {
  @AuraEnabled(cacheable=true)
  public static <X>Service.<X>Metrics get<X>Metrics(Id parentId /* params */) {
    <X>Service.<X>Inputs inp = <X>Service.fetchAll(parentId /* ... */);
    return <X>Service.buildMetrics(inp);
  }
}
```

### FlexiPage AppPage skeleton

```xml
<?xml version="1.0" encoding="UTF-8" ?>
<FlexiPage xmlns="http://soap.sforce.com/2006/04/metadata">
    <description><X> Dashboard - parameterized analytics.</description>
    <flexiPageRegions>
        <itemInstances>
            <componentInstance>
                <componentInstanceProperties>
                    <name>parent<X>Id</name>
                    <value><seeded-id></value>
                </componentInstanceProperties>
                <!-- one componentInstanceProperties block per design attribute -->
                <componentName>c:<x>Dashboard</componentName>
                <identifier><x>Dashboard_main</identifier>
            </componentInstance>
        </itemInstances>
        <name>main</name>
        <type>Region</type>
    </flexiPageRegions>
    <masterLabel><X> Dashboard</masterLabel>
    <template>
        <name>flexipage:defaultAppHomeTemplate</name>
    </template>
    <type>AppPage</type>
</FlexiPage>
```

### Tab skeleton

```xml
<?xml version="1.0" encoding="UTF-8" ?>
<CustomTab xmlns="http://soap.sforce.com/2006/04/metadata">
    <description><X> Dashboard tab.</description>
    <flexiPage><X>_Dashboard</flexiPage>
    <label><X> Dashboard</label>
    <motif>Custom36: Goals</motif>
</CustomTab>
```

### PermSet skeleton

```xml
<?xml version="1.0" encoding="UTF-8" ?>
<PermissionSet xmlns="http://soap.sforce.com/2006/04/metadata">
    <description>Grants access to the <X> Dashboard tab and Apex controller. Field reads inherited from your shared field-access permission set.</description>
    <hasActivationRequired>false</hasActivationRequired>
    <label><X> Dashboard Access</label>
    <applicationVisibilities>
        <application>standard__LightningSales</application>
        <visible>true</visible>
    </applicationVisibilities>
    <applicationVisibilities>
        <application>standard__LightningSalesConsole</application>
        <visible>true</visible>
    </applicationVisibilities>
    <classAccesses>
        <apexClass><X>MetricsController</apexClass>
        <enabled>true</enabled>
    </classAccesses>
    <tabSettings>
        <tab><X>_Dashboard</tab>
        <visibility>Visible</visibility>
    </tabSettings>
</PermissionSet>
```

## Out Of Scope

This skill is a recipe, not a generator. It provides structural shape and deploy-order guidance. For Apex class authoring use your Apex generation skill; for tests use your Apex test generation skill.
