---
name: upload-to-gsheet
description: >
  Upload CSV data or in-session data to a Google Sheet. Use when the user says "upload to
  sheets", "put this in a spreadsheet", "export to google sheets", "make a sheet", "create a
  spreadsheet", "convert this to a sheet", "convert this doc/data/content to a sheet", or
  wants any tabular data in a Google Sheet. Also use when another skill needs to deliver
  tabular output as a Google Sheet — invoke this skill instead of writing raw gws CLI calls.
---

# Upload to Google Sheet

Upload CSV file or in-session data to a new or existing Google Sheet. Uses a Python helper
script (`gsheet_upload.py`, included in this skill) that calls the Sheets API directly,
bypassing gws CLI payload limits.

## Prerequisites

- `gws` CLI installed with OAuth configured (`gws auth login`)
- Python 3.9+ with `requests` library (`pip install requests`)
- `GOOGLE_WORKSPACE_CLI_CONFIG_DIR` set to your gws config directory (e.g. `~/.config/gws-work`)
- Helper script `gsheet_upload.py` — located alongside this SKILL.md

## Indirect Invocation

Other skills and commands should invoke this skill via the Skill tool rather than writing
raw `gws` CLI calls. This ensures consistent auth, chunking, formatting, and verification.

When another skill has tabular output to deliver as a sheet:
1. Write the data to a temp CSV at `.temp/<initiative>/output.csv`
2. Invoke this skill with that path as the argument

## Arguments

`$ARGUMENTS` may contain:

- A CSV file path
- An existing Google Sheet URL (to append data to that sheet)
- A sheet/tab name
- If none provided, look for in-session data (query results, generated tables) to upload

---

## Phase 0: Auth Verification

1. Set the config directory. Adjust the path to match your gws installation:

   **macOS / Linux:**

   ```bash
   export GOOGLE_WORKSPACE_CLI_CONFIG_DIR="$HOME/.config/gws-work"
   ```

   **Windows (git-bash / PowerShell):**

   ```bash
   export GOOGLE_WORKSPACE_CLI_CONFIG_DIR="C:\Users\YOUR_USERNAME\.config\gws-work"
   ```

2. Run `gws auth status` and verify:
   - Account is `YOUR_GOOGLE_ACCOUNT`
   - Token is valid
3. If auth fails, run `gws auth login` to re-authenticate

---

## Phase 1: Input Resolution

1. Parse `$ARGUMENTS` for:
   - **CSV file path**: a `.csv` file on disk
   - **Google Sheet URL**: if provided, extract spreadsheet ID via regex `/spreadsheets/d/([a-zA-Z0-9_-]+)/`
   - **Sheet name**: custom tab name (defaults to CSV filename)

2. If no CSV path but in-session data exists (query results, exports, reports):
   - Write the data to a temporary CSV at `.temp/gsheet_upload_<timestamp>.csv`
   - Use proper CSV quoting for values containing commas or newlines

3. Read the CSV and report:
   - File path
   - Row count (data rows, excluding header)
   - Column count
   - First 3 rows as preview

4. Determine destination:
   - If a Google Sheet URL was provided: append mode
   - Otherwise: create new spreadsheet

5. Assess content type — use `--wrap` if any column is likely to contain long text (definitions,
   descriptions, notes, free-form answers). Use `--header-color` only if overriding the default
   (`#D0E0E3`) for a specific reason.

**GATE: Confirm Upload**

Present what will be uploaded, the destination (new sheet or existing), and get user approval before proceeding.

---

## Phase 2: Upload

Invoke the Python helper script (located alongside this SKILL.md):

```bash
python path/to/gsheet_upload.py \
  --csv "<csv_path>" \
  [--spreadsheet-id "<id>"] \
  [--sheet-name "<name>"] \
  [--chunk-size 500] \
  [--wrap] \
  [--header-color "#D0E0E3"] \
  [--config-dir "$GOOGLE_WORKSPACE_CLI_CONFIG_DIR"]
```

Arguments:

- `--csv` (required): Path to the CSV file
- `--spreadsheet-id` (optional): Existing spreadsheet ID for append mode
- `--sheet-name` (optional): Tab name (defaults to CSV filename)
- `--chunk-size` (optional): Rows per API call (default 500, reduce for wide CSVs)
- `--wrap` (optional): Wrap text in all cells — use for long-text columns (descriptions, notes)
- `--header-color` (optional): Header background as hex (default `#D0E0E3`, a light blue-gray)
- `--config-dir` (optional): Path to gws config directory (defaults to `$GOOGLE_WORKSPACE_CLI_CONFIG_DIR`)

The script outputs:

- Progress messages to stderr (visible in real-time)
- Final result as JSON to stdout

---

## Phase 3: Verification & Delivery

1. Parse the JSON output from stdout:

   ```json
   {
     "spreadsheet_id": "...",
     "spreadsheet_url": "...",
     "sheet_name": "...",
     "rows_written": 20203,
     "rows_verified": 20203,
     "columns": 26,
     "verified": true
   }
   ```

2. If `verified` is false or `rows_written` doesn't match expected:
   - Warn the user about the mismatch
   - Suggest re-running with `--spreadsheet-id` to append the remaining rows

3. Open the spreadsheet (platform-specific):

   ```bash
   # macOS
   open "<spreadsheet_url>"
   # Windows
   start "<spreadsheet_url>"
   ```

4. Present to the user:
   - Spreadsheet URL (clickable)
   - Row count and column count
   - Sheet/tab name

---

## Error Recovery

| Error                    | Cause                            | Resolution                                                      |
| ------------------------ | -------------------------------- | --------------------------------------------------------------- |
| `gws auth export` fails  | Keyring locked or config missing | Run `gws auth login` to re-authenticate                         |
| 401 Unauthorized         | Access token expired mid-upload  | Re-run the script (it re-authenticates automatically)           |
| 429 Rate limit           | Too many API requests            | Script handles with exponential backoff; wait 60s if persistent |
| 413 Payload too large    | Chunk too big for API            | Re-run with `--chunk-size 100`                                  |
| Row count mismatch       | Partial upload                   | Re-run with `--spreadsheet-id <id>` to append remaining rows    |
| Grid expansion fails     | No edit permission on sheet      | Ask user to verify edit permissions on the target spreadsheet   |
| `requests` not installed | Missing Python dependency        | Run `pip install requests`                                      |

## Rules

- Never display credentials, tokens, or client secrets in chat output
- Always verify auth before the first upload attempt
- Use `USER_ENTERED` value input option so Sheets interprets numbers and dates
- For very wide CSVs (50+ columns), reduce chunk_size to 200-300
- The script writes progress to stderr - let it stream so the user sees progress
- If the CSV has >50,000 rows, warn the user it may take several minutes
- Use `--wrap` for any sheet with long free-text columns (definitions, notes, descriptions)

## Helper Quirks (gsheet_upload.py)

The Python helper has create-mode vs append-mode asymmetry worth knowing:

- **Create mode** (`--csv` only, no `--spreadsheet-id`): the `--sheet-name` value becomes the
  **spreadsheet title** AND the first tab defaults to "Sheet1". If you want a meaningful
  spreadsheet title and tab name, either rename Sheet1 afterward, or call
  `updateSpreadsheetProperties` to set the title separately.
- **Append mode** (`--spreadsheet-id` + `--sheet-name`): the destination tab must already exist
  (the helper does NOT auto-create it). The helper does NOT write a header row in append mode —
  if the destination tab is empty, you'll get N data rows and no header.

### Multi-tab workflow

For a clean multi-tab spreadsheet with proper titles and headers:

1. Run helper with the first CSV. Capture the resulting spreadsheet ID.
2. Use Sheets API `batchUpdate` to: rename "Sheet1" to the intended first-tab name; `addSheet` for
   additional tabs; (optional) `updateSpreadsheetProperties` to set a meaningful spreadsheet title.
3. For each additional tab, run helper in append mode against `--spreadsheet-id` + `--sheet-name <existing-tab>`.
4. For each appended tab where the helper skipped the header, insert a blank row at row 1 via
   `insertDimension` and write the header values, then optionally bold + freeze row 1.

$ARGUMENTS
