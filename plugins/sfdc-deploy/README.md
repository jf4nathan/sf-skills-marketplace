# sfdc-deploy

Skills for managing Salesforce deployments: pushing metadata through environments, bypassing CI pipelines, git branch hygiene, and isolated worktrees.

## Skills

- **push-through-env** - Push Salesforce metadata through dev -> staging -> production environments
- **bypass-pipeline** - Deploy metadata changes that need to skip the standard CI pipeline
- **commit-and-push** - Stage, commit, and push Salesforce metadata changes with proper branch hygiene
- **propagate-prod-changes** - Sync direct org changes back to lower environments
- **worktree** - Set up an isolated git worktree for working on a feature branch without disturbing the main checkout

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated
- Git installed
- Access to your org's deployment environments

## Installation

Add this plugin to your Claude Code workspace via the sf-skills-marketplace.
