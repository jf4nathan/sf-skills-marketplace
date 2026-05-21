---
name: object-development
description: Create or modify Salesforce custom objects (.object-meta.xml). Use when defining a new custom object, adjusting sharingModel (especially after adding a Master-Detail field), picking the nameField type (AutoNumber vs Text with displayFormat), naming junction objects, deciding feature-enable flags (enableSearch / enableReports / enableActivities / enableHistory), or diagnosing the 'Cannot set sharingModel to ReadWrite on a CustomObject with a MasterDetail relationship field' deploy error.
---

# Custom Object Development

## Prerequisites

- Salesforce CLI (`sf`) installed and authenticated
- Access to the target Salesforce org(s)
- Project using the standard `force-app/main/default/` source structure

## When To Use

- Creating a new custom object (file at `force-app/main/default/objects/<Object>__c/<Object>__c.object-meta.xml`)
- Modifying an existing custom object's metadata (label, sharingModel, nameField, feature enables)
- Diagnosing object-level deploy errors

## Description

New custom objects must include a `<description>`. Material changes to an existing object (renaming label, changing sharingModel, adding/removing major features) should include a note describing the change.

## Sharing Model Rule (CRITICAL)

This is the most common custom object deploy error.

| Object has Master-Detail child relationship? | `<sharingModel>` value           |
| -------------------------------------------- | -------------------------------- |
| No                                           | `ReadWrite`                      |
| Yes                                          | `ControlledByParent` (mandatory) |

When ADDING a Master-Detail field to an existing object: that object's `<sharingModel>` must also be updated to `ControlledByParent` in the same deploy. Otherwise: `Cannot set sharingModel to ReadWrite on a CustomObject with a MasterDetail relationship field`.

## Required Elements

| Element              | Notes                                                       |
| -------------------- | ----------------------------------------------------------- |
| `<label>`            | Singular UI name                                            |
| `<pluralLabel>`      | Plural UI name                                              |
| `<sharingModel>`     | See rule above                                              |
| `<deploymentStatus>` | Always `Deployed`                                           |
| `<nameField>`        | Primary record identifier (requires `<label>` and `<type>`) |
| `<visibility>`       | Always `Public`                                             |
| `<description>`      | Mandatory for new objects                                   |

## fullName Comes From Filename

The API name is derived from the filename, not from a `<fullName>` tag. Do NOT include `<fullName>` at the root of `.object-meta.xml`.

```
force-app/main/default/objects/Vehicle__c/Vehicle__c.object-meta.xml  <- filename = API name
```

## Name Field Decision

| Use case                                          | Type         | Required attributes                                           |
| ------------------------------------------------- | ------------ | ------------------------------------------------------------- |
| Human-named entities (Projects, Teams, Locations) | `Text`       | None                                                          |
| Transactions, logs, IDs (Invoices, Tickets)       | `AutoNumber` | `<displayFormat>` (e.g., `INV-{0000}`) and `<startingNumber>` |

```xml
<nameField>
  <label>Invoice Number</label>
  <type>AutoNumber</type>
  <displayFormat>INV-{0000}</displayFormat>
  <startingNumber>1</startingNumber>
</nameField>
```

## Junction Object Naming

Many-to-many junctions: combine the two parent entity names.

Examples: `Position_Candidate__c` (links Position and Candidate), `Job_Application__c` (links Job and Application).

## Feature Enablement (Clean XML)

To keep XML lean, only set `<enable*>` tags when deviating from the platform default of `false`.

| Object type                                     | Set to `true`                                                                | Omit                 |
| ----------------------------------------------- | ---------------------------------------------------------------------------- | -------------------- |
| User-facing (apps, trackers, business entities) | `<enableSearch>`, `<enableReports>`, `<enableActivities>`, `<enableHistory>` | -                    |
| System-facing (junctions, background logs)      | -                                                                            | All `<enable*>` tags |

## Reserved Words

Never use these as API names for objects or fields:

- SOQL/SQL: `Select`, `From`, `Where`, `Limit`, `Order`, `Group`
- System: `User`, `External`, `View`, `Type`
- Temporal: `Date`, `Number`

If the entity is conceptually one of these, prefix with context: `Status_Order__c`, `Lead_Type__c`.

## Relationship Limits

- Max 2 Master-Detail relationships per object - use Lookup for the 3rd+
- Max 15 Lookup relationships per object

## Validation Rules Inside Object Directories

Validation rule `<fullName>` does NOT end in `__c` (different from custom fields). See your project's validation rule guidelines for full rules.

| Metadata type   | Naming pattern                   |
| --------------- | -------------------------------- |
| Custom Field    | `Field_Name__c`                  |
| Custom Object   | `Object__c` (in filename)        |
| Validation Rule | `Require_Start_Date` (no suffix) |
