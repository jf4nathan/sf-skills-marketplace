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

| Plugin | Skills | Description |
|--------|--------|-------------|
| [apex-dev](plugins/apex-dev) | 8 | Apex generation, test classes, and trigger refactoring |
| [sfdc-metadata](plugins/sfdc-metadata) | 7 | Custom objects, layouts, reports, flows, LWC, and metadata retrieval |
| [sfdc-testing](plugins/sfdc-testing) | 3 | UAT scenario generation, QA checklists, and browser-based UI verification |
| [sfdc-deploy](plugins/sfdc-deploy) | 5 | Environment promotion, pipeline bypass, git branch hygiene, and worktrees |
| [plan-and-build](plugins/plan-and-build) | 1 | End-to-end feature development from story description to deployed metadata |
| [search-sessions](plugins/search-sessions) | 1 | Full-text search across Claude Code session history |
| [utilities](plugins/utilities) | 5 | Slack blocks, Google Sheets export, temp cleanup, session reflection, sub-projects |

## Prerequisites

Most plugins require:

- [Salesforce CLI](https://developer.salesforce.com/tools/salesforcecli) (`sf`) installed and authenticated
- Git

Additional prerequisites per plugin:

- **sfdc-testing**: [`agent-browser`](https://github.com/vercel-labs/agent-browser) for browser UI tests (`npm install -g agent-browser`)
- **utilities/upload-to-gsheet**: [`gws`](https://github.com/nicholasgasior/gws) CLI installed and authenticated

## License

MIT
