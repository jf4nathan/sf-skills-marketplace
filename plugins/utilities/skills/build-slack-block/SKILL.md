---
name: build-slack-block
description: Build a Slack Block Kit JSON payload for richer notifications than mrkdwn allows. Use when posting to Slack via webhook, Slack MCP, or an automated flow action and you want headers, field grids, buttons, dividers, or context footers. Skip for paste-into-Slack workflows - those stay mrkdwn.
---

# Build Slack Block Kit

Build well-formed Block Kit JSON for Slack notifications. Lean entry point - the full Block Kit schema lives in `references/`, loaded only when the task needs it.

## Prerequisites

- A Slack incoming webhook URL, OR
- Slack MCP server (`slack_send_message` with `blocks` arg), OR
- An automation platform (e.g., a Flow/workflow tool) that accepts Block Kit JSON strings

## When to use Block Kit JSON vs mrkdwn

| Delivery path | Use |
|---|---|
| Manual paste into Slack compose box | **mrkdwn** (Slack does not parse JSON from paste) |
| Incoming webhook | **Block Kit JSON** |
| Slack MCP `slack_send_message` with `blocks` arg | **Block Kit JSON** |
| Automation platform "Post to Slack" action | **Block Kit JSON** |
| Cron-posted alert | **Block Kit JSON** |

If the task is paste-based, stop - use Slack mrkdwn instead.

## Workflow

1. **Pick a template** from `templates/` if one matches the shape of your message. Fill in values, validate, send. Done.
2. **No matching template?** Draft from scratch using the quick-start below, drawing blocks from the inline cheat sheet.
3. **Need something exotic** (modal, input form, select menu, home tab, rich_text)? Open the relevant file in `references/` only for that.
4. **Validate** in [Block Kit Builder](https://app.slack.com/block-kit-builder) by pasting the full payload before sending.
5. **Send** using one of the paths in "Sending" below.

## Templates

Located in `templates/`. Fill placeholders, then send.

| Template | Use for |
|---|---|
| `status-update.json` | Lightweight status card with context footer |
| `request-approval.json` | Generic approval request with Approve/Reject buttons |
| `release-notes.json` | End-user release notes card |
| `won-opportunity.json` | Deal-won notification (adapt to your CRM/trigger) |
| `audit-alert.json` | Daily audit digest |

## Quick start: minimal notification

Header + two-column fields + action button. Render with [Block Kit Builder](https://app.slack.com/block-kit-builder) to preview.

```json
{
  "blocks": [
    { "type": "header", "text": { "type": "plain_text", "text": "New Won Opportunity" } },
    {
      "type": "section",
      "fields": [
        { "type": "mrkdwn", "text": "*Deal:*\nAcme Corp" },
        { "type": "mrkdwn", "text": "*Amount:*\n$125,000" },
        { "type": "mrkdwn", "text": "*Owner:*\n<@U123ABC>" },
        { "type": "mrkdwn", "text": "*Close Date:*\nApr 18, 2026" }
      ]
    },
    { "type": "divider" },
    {
      "type": "context",
      "elements": [
        { "type": "mrkdwn", "text": "Posted by automation on 2026-04-20" }
      ]
    },
    {
      "type": "actions",
      "elements": [
        {
          "type": "button",
          "text": { "type": "plain_text", "text": "Open Record" },
          "url": "https://your-app.example.com/records/opp-123",
          "style": "primary"
        }
      ]
    }
  ]
}
```

## Inline cheat sheet (covers ~90% of notification shapes)

### `header` - big banner title

```json
{ "type": "header", "text": { "type": "plain_text", "text": "Title here", "emoji": true } }
```
Max 150 chars.

### `section` - main text block

```json
{ "type": "section", "text": { "type": "mrkdwn", "text": "*Bold* and _italic_ body text." } }
```
Text max 3000 chars. `mrkdwn` supports `*bold*`, `_italic_`, `~strike~`, `` `code` ``, `<url|label>`, `<@U123>`, `<#C123>`, `:emoji:`.

### `section` with fields (two-column grid)

```json
{
  "type": "section",
  "fields": [
    { "type": "mrkdwn", "text": "*Label 1:*\nvalue 1" },
    { "type": "mrkdwn", "text": "*Label 2:*\nvalue 2" }
  ]
}
```
Max 10 fields, each 2000 chars. Slack renders them in two columns.

### `context` - small gray footer text

```json
{
  "type": "context",
  "elements": [
    { "type": "mrkdwn", "text": "Posted by <@U123ABC> on Apr 18, 2026" }
  ]
}
```
Max 10 elements. Great for attribution, timestamps, source labels.

### `divider` - horizontal rule

```json
{ "type": "divider" }
```

### `actions` with `button` - primary/danger CTAs

```json
{
  "type": "actions",
  "elements": [
    {
      "type": "button",
      "text": { "type": "plain_text", "text": "Approve" },
      "style": "primary",
      "url": "https://example.com/approve",
      "action_id": "approve_request"
    },
    {
      "type": "button",
      "text": { "type": "plain_text", "text": "Reject" },
      "style": "danger",
      "url": "https://example.com/reject",
      "action_id": "reject_request"
    }
  ]
}
```
Max 25 elements in an actions block. Omit `style` for a neutral gray button. Include `url` for a plain link button (no backend handler needed).

### Text object types at a glance

- `plain_text` - no formatting. Used in headers, button labels, option labels. Supports `emoji: true`.
- `mrkdwn` - Slack markdown. Used in section text/fields, context elements. Supports bold, italic, code, links, mentions.

## Validation checklist

- [ ] Max 50 blocks per message (100 for modals/home tabs)
- [ ] Every `section` has either `text` or `fields` (or both)
- [ ] `header.text` is `plain_text`, max 150 chars
- [ ] `button.text` is `plain_text`, max 75 chars
- [ ] `alt_text` present on every `image` block
- [ ] `action_id` uses `verb_noun` convention (e.g. `approve_request`, `open_record`)
- [ ] No em dashes in any text (use hyphens)
- [ ] Pasted into [Block Kit Builder](https://app.slack.com/block-kit-builder) and renders without errors

## Sending the JSON

### 1. Incoming webhook (simplest for ad-hoc alerts)

Store your webhook URL as `SLACK_WEBHOOK_URL` in your environment or secrets manager. POST the payload:

```bash
curl -X POST -H 'Content-Type: application/json' \
  --data @payload.json \
  "$SLACK_WEBHOOK_URL"
```

Wrap `blocks` in an outer object: `{ "blocks": [ ... ] }`. Webhooks post to the channel the hook was created for.

### 2. Slack MCP (`slack_send_message`)

The Slack MCP exposes `slack_send_message` which accepts a `blocks` parameter. Pass the `blocks` array directly (not wrapped). Use this when the target channel is dynamic or when you want a thread_ts reply.

### 3. Automation platform action

In your workflow tool, the "Post to Slack" action typically accepts Block Kit JSON as a string parameter. Build the JSON as a text variable or pull from a static resource, then pass it in.

## Reference index

Open only the file relevant to the current task:

| File | Contents | Open when |
|---|---|---|
| `references/blocks.md` | All block types with schemas (header, section, actions, input, context, divider, image, markdown, rich_text, video) | Building a block type not in the cheat sheet above |
| `references/elements.md` | All interactive elements (selects, pickers, checkboxes, radios, text inputs, overflow) | Building a modal or interactive form |
| `references/composition.md` | Text objects, confirm dialogs, option, option_group | Adding a confirm dialog or option list |
| `references/surfaces.md` | Messages, Modals, Home tabs deep dive | Building a modal or home tab |
| `references/block-builder-library.md` | `slack-block-builder` JS library (for Node/Bolt apps) | Writing JavaScript that emits Block Kit |
| `references/best-practices.md` | Naming conventions, accessibility, mobile, performance | Reviewing a payload before shipping |

## Rules

- No em dashes in any text field.
- Use hyphens or colons for separators.
- Use backticks for field API names, channel names, or code.
- Always run through Block Kit Builder before sending to a real channel.
- For recurring automated notifications, prefer a named template over drafting from scratch each time.
