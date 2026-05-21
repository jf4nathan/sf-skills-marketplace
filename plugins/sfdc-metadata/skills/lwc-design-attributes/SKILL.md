---
name: lwc-design-attributes
description: Work with Lightning Web Component design attributes (<property> entries in *.js-meta.xml) and their FlexiPage bindings. Use when adding/removing/changing LWC design attributes, investigating why a FlexiPage-bound value isn't reaching the LWC at runtime (the 'defaults seed App Builder, not runtime' trap), unwinding a deprecated property the FlexiPage still references, hitting the 'You can't remove the property tag' deploy error, or deploying LWC + FlexiPage changes across environments with env-specific record Ids (Report Id, Folder Id, Campaign Id).
---

# LWC Design Attribute Lifecycle

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated
- Access to the target Salesforce org(s)
- Project using the standard `force-app/main/default/` source structure

## When To Use

- Adding, removing, or changing `<property>` entries in `*.js-meta.xml`
- Investigating why a value bound on a FlexiPage isn't reaching the LWC
- Cleaning up a deprecated property after a refactor
- Deploying an LWC + FlexiPage change across multiple environments

## Defaults Only Seed App Builder, NOT Runtime

The `default="..."` attribute on a `<property>` in `*.js-meta.xml` is consumed by Lightning App Builder when the property is **first added** to a placement. At runtime, missing entries on a FlexiPage pass `undefined` to the `@api` field. The LWC's @api default in JS (e.g. `@api goalTotal = 350;`) does NOT fire either - the FlexiPage's empty/missing entry overrides it.

**Consequence:** when adding a new design attribute that an active FlexiPage placement already exists for, you MUST also stamp the value into the relevant `*.flexipage-meta.xml` file under `<componentInstanceProperties>`. Otherwise the attribute is `undefined` at runtime and any conditional rendering keyed off it (e.g. `lwc:if={url}`) silently collapses.

## Properties Cannot Be Removed Once Bound

Salesforce blocks deploying an LWC bundle that drops a `<property>` if any active FlexiPage references it. The error is:

```
You can't remove the property tag named '<name>' specified in targetConfig <target>. The component is in use on a Lightning page.
```

To unwind a property cleanly:

1. Edit each FlexiPage that binds the property to remove the `<componentInstanceProperties>` entry, then deploy the FlexiPage(s).
2. Then deploy the LWC bundle without the `<property>`.

If unwinding isn't worth it (one-event slot, low-cost no-op), keep the property in the meta with a `(deprecated)` label and updated description, and remove the JS getter / HTML link that consumed it. The `@api` field can stay or go - the LWC will just ignore the inbound value.

## Cross-Env Id Stamping for Record-Reference Design Attributes

When a design attribute holds a Salesforce record Id (Report Id, Folder Id, Campaign Id, etc.), the value is **env-specific**. Propagating a FlexiPage with production Ids to lower envs leaves broken pointers.

For multi-env deploys:

1. Deploy the underlying records to each env (or confirm they exist).
2. Capture each env's Ids via SOQL.
3. Build a per-env FlexiPage XML with the env's Ids substituted in.
4. Deploy each per-env FlexiPage via temp MDAPI (since `--source-dir` only deploys files inside `force-app/`).

Pattern:

```bash
# Stage per-env FlexiPage in a temp MDAPI package
mkdir -p .temp/mdapi-flexipage-<env>/flexipages
cp <generated-per-env>.flexipage-meta.xml \
   .temp/mdapi-flexipage-<env>/flexipages/<Name>.flexipage
cat > .temp/mdapi-flexipage-<env>/package.xml <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<Package xmlns="http://soap.sforce.com/2006/04/metadata">
    <types>
        <members><Name></members>
        <name>FlexiPage</name>
    </types>
    <version>64.0</version>
</Package>
EOF
sf project deploy start --metadata-dir .temp/mdapi-flexipage-<env> --target-org <env>
```

Always deploy the LWC bundle to the target env BEFORE the FlexiPage that references new properties on it - otherwise the FlexiPage deploy fails with `Invalid property [<name>] in component [c:<lwc>]`.
