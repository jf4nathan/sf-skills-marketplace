# sf-skills-marketplace

A Claude Code plugin marketplace with Salesforce development skills for GTM systems admins and developers.

## Installation

Add this marketplace to Claude Code:

```
/plugin marketplace add jf4nathan/sf-skills-marketplace
```

Then install individual plugins:

```
/plugin install apex-dev@sf-skills-marketplace
/plugin install sfdc-metadata@sf-skills-marketplace
/plugin install sfdc-testing@sf-skills-marketplace
/plugin install sfdc-deploy@sf-skills-marketplace
/plugin install plan-and-build@sf-skills-marketplace
/plugin install search-sessions@sf-skills-marketplace
/plugin install utilities@sf-skills-marketplace
```

## Plugins

### apex-dev

Apex class generation, test generation, and trigger refactoring for Salesforce developers.

| Skill | Description |
|-------|-------------|
| `generating-apex` | Generate production-quality Apex classes, services, and utilities following Salesforce best practices |
| `generating-apex-test` | Generate Apex test classes with proper assertions, async testing patterns, mocking, and test data factories |
| `generating-apex-test:references:assertion-patterns` | Reference: common assertion patterns for Apex unit tests |
| `generating-apex-test:references:async-testing` | Reference: testing async Apex (future methods, queueable, batch) |
| `generating-apex-test:references:mocking-patterns` | Reference: mocking strategies for Apex test isolation |
| `generating-apex-test:references:test-data-factory` | Reference: test data factory patterns for reusable test setup |
| `trigger-refactor-pipeline` | Refactor legacy triggers to the handler/dispatcher pattern for maintainability |
| `trigger-refactor-pipeline:references:handler_patterns` | Reference: canonical Apex trigger handler patterns |

---

### sfdc-metadata

Build and maintain Salesforce metadata: custom objects, page layouts, reports, flows, Lightning Web Components, and data retrieval.

| Skill | Description |
|-------|-------------|
| `object-development` | Design custom objects: sharing model, name fields, junction objects, reserved words, feature-enable flags |
| `layout-development` | Classic page layout XML patterns, field allowlist, and manual per-environment deploy workflow |
| `report-development` | Report types, scope values, date intervals, history filters, and MDAPI deploy workflow |
| `build-flow` | Full Salesforce Flow XML reference for record-triggered, screen, scheduled, and autolaunched flows |
| `lwc-design-attributes` | LWC design attribute defaults vs. runtime behavior, removal lock, and cross-environment deployment gotchas |
| `sfdc-retrieve` | Retrieve metadata from a Salesforce org for local editing and version control |
| `build-analytics-lwc` | Build LWC-based analytics dashboards that query and display Salesforce data |

---

### sfdc-testing

Test Salesforce deployments: UAT scenario generation, automated QA checklists, and browser-based UI verification.

| Skill | Description |
|-------|-------------|
| `build-sfdc-uat` | Generate a ready-to-execute UAT test scenarios CSV for a given set of Salesforce metadata changes |
| `run-sfdc-qa` | Run a structured QA checklist against a deployed Salesforce change, covering CRUD, FLS, flows, and UI |
| `sfdc-browser-test` | Browser-based UI verification using `agent-browser`: FlexiPage visibility, picklist values, field presence, and record page checks |

---

### sfdc-deploy

Manage Salesforce deployments: metadata promotion through environments, pipeline bypass, git branch hygiene, and isolated worktrees.

| Skill | Description |
|-------|-------------|
| `push-through-env` | Promote Salesforce metadata from dev through staging to production with PR-based review gates |
| `bypass-pipeline` | Deploy metadata changes that need to skip the standard CI pipeline, including per-environment peer branch pattern |
| `commit-and-push` | Stage, commit, and push Salesforce metadata changes with proper branch hygiene and story link conventions |
| `propagate-prod-changes` | Sync direct org edits made in production back down to lower environments |
| `worktree` | Set up an isolated git worktree for feature branch work without disturbing the main checkout |

---

### plan-and-build

End-to-end Salesforce feature development: takes a story description or requirements, plans the implementation, writes the metadata/code, deploys to dev, and validates.

| Skill | Description |
|-------|-------------|
| `plan-and-build` | Plan and implement a Salesforce feature end-to-end — from story or requirements through code, deploy, and validation |

---

### search-sessions

Search past Claude Code sessions to find previous work, decisions, generated code, or conversation context.

| Skill | Description |
|-------|-------------|
| `search-sessions` | Full-text search across Claude Code session JSONL files using Python, with routing by result type and platform detection |

---

### utilities

General-purpose productivity skills: Slack notifications, Google Sheets export, temp file cleanup, session reflection, and sub-project scaffolding.

| Skill | Description |
|-------|-------------|
| `build-slack-block` | Build and send Slack Block Kit messages for structured notifications and summaries |
| `upload-to-gsheet` | Export any tabular data to Google Sheets via the `gws` CLI |
| `organize-temp` | Audit and clean up `.temp/` scratch directories from development sessions |
| `reflection` | Analyze the current session to extract learnings and propose improvements to `CLAUDE.md` guidance |
| `sub-projects` | Scaffold and manage sub-project directories for work that produces artifacts outside the main codebase |

---

## Prerequisites

Most plugins require:

- [Salesforce CLI](https://developer.salesforce.com/tools/salesforcecli) (`sf`) installed and authenticated
- Git

Additional prerequisites:

- **sfdc-testing**: [`agent-browser`](https://github.com/vercel-labs/agent-browser) for browser UI tests (`npm install -g agent-browser`)
- **utilities/upload-to-gsheet**: [`gws`](https://github.com/nicholasgasior/gws) CLI installed and authenticated to Google Workspace

## License

MIT
