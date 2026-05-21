#!/usr/bin/env python3
"""
Upload CSV data to Google Sheets via direct API calls.

Uses gws CLI for auth token extraction, then calls the Sheets API
directly with requests - bypassing all CLI arg/payload limits.

Usage:
  python gsheet_upload.py --csv data.csv
  python gsheet_upload.py --csv data.csv --spreadsheet-id ABC123
  python gsheet_upload.py --csv data.csv --sheet-name "My Tab"
  python gsheet_upload.py --csv data.csv --config-dir /path/to/gws-config

Prerequisites:
  - gws CLI installed and authenticated (gws auth login)
  - Python 3.9+ with requests library (pip install requests)
  - Set GOOGLE_WORKSPACE_CLI_CONFIG_DIR to your gws config directory
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import time

import requests

API_BASE = "https://sheets.googleapis.com/v4/spreadsheets"
TOKEN_URL = "https://oauth2.googleapis.com/token"
DEFAULT_CONFIG_DIR = os.environ.get("GOOGLE_WORKSPACE_CLI_CONFIG_DIR", os.path.expanduser("~/.config/gws-work"))
DEFAULT_CHUNK_SIZE = 500
MAX_PAYLOAD_BYTES = 1_500_000  # 1.5MB safety margin (API limit is 10MB)
DEFAULT_HEADER_COLOR = (0.816, 0.878, 0.890)  # #D0E0E3 — light blue-gray, black text readable


def _hex_to_rgb(hex_color: str) -> tuple:
    """Convert '#RRGGBB' to (r, g, b) floats in [0, 1]."""
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def log(msg: str):
    """Print progress to stderr so stdout stays clean for JSON output."""
    print(msg, file=sys.stderr, flush=True)


def col_letter(index: int) -> str:
    """Convert 0-based column index to spreadsheet letter (0=A, 25=Z, 26=AA)."""
    result = ""
    while True:
        result = chr(ord("A") + index % 26) + result
        index = index // 26 - 1
        if index < 0:
            break
    return result


def _get_bash_path() -> str:
    """Return the path to bash for running gws CLI."""
    if sys.platform == "win32":
        # Git for Windows bash
        git_bash = r"C:\Program Files\Git\usr\bin\bash.exe"
        if os.path.exists(git_bash):
            return git_bash
    return "/bin/bash"


def get_access_token(config_dir: str) -> str:
    """Extract OAuth credentials from gws and exchange for an access token."""
    env = os.environ.copy()
    env["GOOGLE_WORKSPACE_CLI_CONFIG_DIR"] = config_dir

    bash = _get_bash_path()
    result = subprocess.run(
        [bash, "-c", "gws auth export --unmasked 2>/dev/null"],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"gws auth export failed (exit {result.returncode}). "
            "Run 'gws auth login' to re-authenticate."
        )

    # Filter keyring noise lines
    lines = [
        l for l in result.stdout.splitlines() if not l.startswith("Using keyring")
    ]
    try:
        creds = json.loads("\n".join(lines))
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse gws auth export output: {e}")

    for key in ("client_id", "client_secret", "refresh_token"):
        if key not in creds:
            raise RuntimeError(f"Missing '{key}' in gws auth export output")

    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
            "refresh_token": creds["refresh_token"],
            "grant_type": "refresh_token",
        },
    )

    if resp.status_code != 200:
        raise RuntimeError(
            f"Token exchange failed ({resp.status_code}): {resp.text}. "
            "The refresh token may be revoked - run 'gws auth login'."
        )

    token = resp.json().get("access_token")
    if not token:
        raise RuntimeError("Token exchange returned no access_token")

    return token


def _headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def _api_call(method: str, url: str, token: str, json_body=None, max_retries=5):
    """Make an API call with exponential backoff on 429 errors."""
    delay = 5
    for attempt in range(max_retries + 1):
        if method == "GET":
            resp = requests.get(url, headers=_headers(token))
        elif method == "POST":
            resp = requests.post(url, headers=_headers(token), json=json_body)
        elif method == "PUT":
            resp = requests.put(url, headers=_headers(token), json=json_body)
        else:
            raise ValueError(f"Unsupported method: {method}")

        if resp.status_code == 429:
            if attempt == max_retries:
                raise RuntimeError(
                    f"Rate limited after {max_retries} retries. "
                    "Wait 60 seconds and try again."
                )
            log(f"  Rate limited, waiting {delay}s (attempt {attempt + 1}/{max_retries})...")
            time.sleep(delay)
            delay = min(delay * 2, 120)
            continue

        if resp.status_code >= 400:
            raise RuntimeError(
                f"API error {resp.status_code}: {resp.text[:500]}"
            )

        return resp.json() if resp.text else {}

    return {}


def create_spreadsheet(token: str, title: str) -> tuple:
    """Create a new spreadsheet. Returns (spreadsheet_id, sheet_id, sheet_title)."""
    body = {"properties": {"title": title}}
    data = _api_call("POST", API_BASE, token, body)
    spreadsheet_id = data["spreadsheetId"]
    sheet = data["sheets"][0]
    sheet_id = sheet["properties"]["sheetId"]
    sheet_title = sheet["properties"]["title"]
    return spreadsheet_id, sheet_id, sheet_title


def get_sheet_info(token: str, spreadsheet_id: str, sheet_name: str = None):
    """Get sheet properties. Returns (sheet_id, sheet_title, row_count, col_count)."""
    url = f"{API_BASE}/{spreadsheet_id}?fields=sheets.properties"
    data = _api_call("GET", url, token)

    for sheet in data.get("sheets", []):
        props = sheet["properties"]
        if sheet_name is None or props["title"] == sheet_name:
            grid = props.get("gridProperties", {})
            return (
                props["sheetId"],
                props["title"],
                grid.get("rowCount", 1000),
                grid.get("columnCount", 26),
            )

    raise RuntimeError(
        f"Sheet '{sheet_name}' not found in spreadsheet {spreadsheet_id}"
    )


def ensure_grid_size(
    token: str, spreadsheet_id: str, sheet_id: int, rows_needed: int, cols_needed: int,
    current_rows: int, current_cols: int,
):
    """Expand the grid if needed."""
    updates = {}
    if rows_needed > current_rows:
        updates["rowCount"] = rows_needed + 100  # small buffer
    if cols_needed > current_cols:
        updates["columnCount"] = cols_needed

    if not updates:
        return

    log(f"  Expanding grid to {updates.get('rowCount', current_rows)} rows, "
        f"{updates.get('columnCount', current_cols)} cols...")

    body = {
        "requests": [
            {
                "updateSheetProperties": {
                    "properties": {
                        "sheetId": sheet_id,
                        "gridProperties": updates,
                    },
                    "fields": "gridProperties(" + ",".join(updates.keys()) + ")",
                }
            }
        ]
    }
    _api_call("POST", f"{API_BASE}/{spreadsheet_id}:batchUpdate", token, body)


def upload_chunks(
    token: str,
    spreadsheet_id: str,
    sheet_name: str,
    header: list,
    rows: list,
    append_mode: bool = False,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> int:
    """Upload data in chunks. Returns total rows written (excluding header)."""
    total_rows = len(rows)

    if not append_mode:
        # New sheet: write header + first chunk together
        end_col = col_letter(len(header) - 1)
        first_chunk = rows[:chunk_size]
        values = [header] + first_chunk
        range_str = f"'{sheet_name}'!A1:{end_col}{len(values)}"

        payload = {
            "range": range_str,
            "majorDimension": "ROWS",
            "values": values,
        }

        # Check payload size
        payload_json = json.dumps(payload)
        if len(payload_json) > MAX_PAYLOAD_BYTES and chunk_size > 50:
            log(f"  Payload too large ({len(payload_json)} bytes), reducing chunk size...")
            return upload_chunks(
                token, spreadsheet_id, sheet_name, header, rows,
                append_mode, chunk_size // 2,
            )

        log(f"  Chunk 1: header + rows 1-{len(first_chunk)} ({len(payload_json)} bytes)")
        url = (
            f"{API_BASE}/{spreadsheet_id}/values/{range_str}"
            f"?valueInputOption=USER_ENTERED"
        )
        _api_call("PUT", url, token, payload)
        written = len(first_chunk)
    else:
        written = 0

    # Remaining chunks
    start = written
    chunk_num = 2 if not append_mode else 1
    total_chunks = (total_rows - start + chunk_size - 1) // chunk_size + (0 if append_mode else 1)

    while start < total_rows:
        end = min(start + chunk_size, total_rows)
        chunk_rows = rows[start:end]

        if append_mode:
            # Append mode: use values.append to find next empty row
            range_str = f"'{sheet_name}'!A1"
            url = (
                f"{API_BASE}/{spreadsheet_id}/values/{range_str}:append"
                f"?valueInputOption=USER_ENTERED"
                f"&insertDataOption=INSERT_ROWS"
            )
            payload = {
                "majorDimension": "ROWS",
                "values": chunk_rows,
            }
            method = "POST"
        else:
            # New sheet: use values.update with explicit range
            end_col = col_letter(len(header) - 1)
            row_start = start + 2  # +1 for header, +1 for 1-based
            row_end = row_start + len(chunk_rows) - 1
            range_str = f"'{sheet_name}'!A{row_start}:{end_col}{row_end}"
            url = (
                f"{API_BASE}/{spreadsheet_id}/values/{range_str}"
                f"?valueInputOption=USER_ENTERED"
            )
            payload = {
                "range": range_str,
                "majorDimension": "ROWS",
                "values": chunk_rows,
            }
            method = "PUT"

        payload_json = json.dumps(payload)
        if len(payload_json) > MAX_PAYLOAD_BYTES and chunk_size > 50:
            log(f"  Payload too large ({len(payload_json)} bytes), reducing chunk size...")
            remaining = upload_chunks(
                token, spreadsheet_id, sheet_name, header, rows[start:],
                append_mode=True,
                chunk_size=chunk_size // 2,
            )
            return written + remaining

        log(f"  Chunk {chunk_num}/{total_chunks}: rows {start + 1}-{end} ({len(payload_json)} bytes)")
        _api_call(method, url, token, payload)

        written += len(chunk_rows)
        start = end
        chunk_num += 1

    return written


def format_header(
    token: str,
    spreadsheet_id: str,
    sheet_id: int,
    col_count: int,
    header_color: tuple = None,
    wrap: bool = False,
):
    """Freeze header row, bold it with background color, and auto-resize columns."""
    if header_color is None:
        header_color = DEFAULT_HEADER_COLOR

    reqs = [
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {"frozenRowCount": 1},
                },
                "fields": "gridProperties.frozenRowCount",
            }
        },
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                },
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {
                            "red": header_color[0],
                            "green": header_color[1],
                            "blue": header_color[2],
                        },
                        "textFormat": {
                            "bold": True,
                            "foregroundColor": {"red": 0.0, "green": 0.0, "blue": 0.0},
                        },
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat)",
            }
        },
        {
            "autoResizeDimensions": {
                "dimensions": {
                    "sheetId": sheet_id,
                    "dimension": "COLUMNS",
                    "startIndex": 0,
                    "endIndex": col_count,
                }
            }
        },
    ]

    if wrap:
        reqs.append({
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1000,
                },
                "cell": {
                    "userEnteredFormat": {"wrapStrategy": "WRAP"},
                },
                "fields": "userEnteredFormat.wrapStrategy",
            }
        })

    _api_call("POST", f"{API_BASE}/{spreadsheet_id}:batchUpdate", token, {"requests": reqs})


def verify_upload(
    token: str, spreadsheet_id: str, sheet_name: str, expected_rows: int
) -> tuple:
    """Verify row count matches expected. Returns (success, actual_count)."""
    url = (
        f"{API_BASE}/{spreadsheet_id}/values/'{sheet_name}'!A:A"
        f"?majorDimension=ROWS"
    )
    data = _api_call("GET", url, token)
    values = data.get("values", [])
    # Subtract 1 for header row
    actual = len(values) - 1 if values else 0
    return actual >= expected_rows, actual


def read_csv(path: str) -> tuple:
    """Read a CSV file. Returns (header, rows)."""
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [row for row in reader]

    # Pad short rows to match header length
    col_count = len(header)
    for i, row in enumerate(rows):
        if len(row) < col_count:
            rows[i] = row + [""] * (col_count - len(row))
        elif len(row) > col_count:
            rows[i] = row[:col_count]

    return header, rows


def main():
    parser = argparse.ArgumentParser(description="Upload CSV to Google Sheets")
    parser.add_argument("--csv", required=True, help="Path to CSV file")
    parser.add_argument("--spreadsheet-id", help="Existing spreadsheet ID (append mode)")
    parser.add_argument("--sheet-name", help="Tab name (default: CSV filename)")
    parser.add_argument(
        "--config-dir", default=DEFAULT_CONFIG_DIR,
        help="gws config directory (default: $GOOGLE_WORKSPACE_CLI_CONFIG_DIR or ~/.config/gws-work)",
    )
    parser.add_argument(
        "--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE,
        help=f"Rows per API call (default: {DEFAULT_CHUNK_SIZE})",
    )
    parser.add_argument("--wrap", action="store_true", help="Wrap text in all cells")
    parser.add_argument(
        "--header-color", default=None,
        help="Header background color as hex (e.g. #D0E0E3). Default: #D0E0E3",
    )
    args = parser.parse_args()

    csv_path = os.path.abspath(args.csv)
    if not os.path.exists(csv_path):
        print(json.dumps({"error": f"CSV file not found: {csv_path}"}))
        sys.exit(1)

    sheet_name = args.sheet_name
    if not sheet_name:
        sheet_name = os.path.splitext(os.path.basename(csv_path))[0]

    try:
        # Read CSV
        log(f"Reading CSV: {csv_path}")
        header, rows = read_csv(csv_path)
        log(f"  {len(rows)} data rows, {len(header)} columns")

        if not rows:
            print(json.dumps({"error": "CSV has no data rows"}))
            sys.exit(1)

        # Auth
        log("Authenticating via gws...")
        token = get_access_token(args.config_dir)
        log("  Token acquired")

        # Create or resolve spreadsheet
        append_mode = args.spreadsheet_id is not None

        if append_mode:
            spreadsheet_id = args.spreadsheet_id
            log(f"Appending to existing spreadsheet: {spreadsheet_id}")
            sheet_id, sheet_title, cur_rows, cur_cols = get_sheet_info(
                token, spreadsheet_id, sheet_name if args.sheet_name else None
            )
            sheet_name = sheet_title
        else:
            log(f"Creating new spreadsheet: {sheet_name}")
            spreadsheet_id, sheet_id, sheet_title = create_spreadsheet(token, sheet_name)
            sheet_name = sheet_title
            cur_rows, cur_cols = 1000, 26

        # Ensure grid is large enough
        total_rows_needed = len(rows) + 1  # +1 for header
        ensure_grid_size(
            token, spreadsheet_id, sheet_id,
            total_rows_needed, len(header),
            cur_rows, cur_cols,
        )

        # Upload
        log(f"Uploading {len(rows)} rows in chunks of {args.chunk_size}...")
        written = upload_chunks(
            token, spreadsheet_id, sheet_name, header, rows,
            append_mode=append_mode,
            chunk_size=args.chunk_size,
        )
        log(f"  Upload complete: {written} rows written")

        # Format header (new sheets only)
        if not append_mode:
            log("Formatting header...")
            header_color = None
            if args.header_color:
                try:
                    header_color = _hex_to_rgb(args.header_color)
                except Exception:
                    log(f"  Warning: invalid --header-color '{args.header_color}', using default")
            format_header(token, spreadsheet_id, sheet_id, len(header), header_color=header_color, wrap=args.wrap)

        # Verify
        log("Verifying upload...")
        success, actual_count = verify_upload(
            token, spreadsheet_id, sheet_name, len(rows)
        )
        if success:
            log(f"  Verified: {actual_count} data rows")
        else:
            log(f"  WARNING: Expected {len(rows)} rows, found {actual_count}")

        url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit"
        result = {
            "spreadsheet_id": spreadsheet_id,
            "spreadsheet_url": url,
            "sheet_name": sheet_name,
            "rows_written": written,
            "rows_verified": actual_count,
            "columns": len(header),
            "verified": success,
        }
        print(json.dumps(result))

    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)


if __name__ == "__main__":
    main()
