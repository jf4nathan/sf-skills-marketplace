---
name: organize-temp
description: Organizes .temp folder by initiative/project, grouping files into dated subfolders. Use when the user asks to organize .temp, clean up temp files, or group temp files by project.
---

# Organize Temp Folder

Organizes `.temp` by initiative/project, creating `YYYY-MM-DD-{initiative}` subfolders and moving files accordingly.

## Workflow

```text
Organize Temp Progress:
- [ ] 1) List current .temp contents
- [ ] 2) Dry-run: show planned moves (optional but recommended)
- [ ] 3) Create dated folders and move files
- [ ] 4) Remove empty directories
```

## Grouping Rules

Apply rules in order; first match wins. Use file name (case-insensitive) and parent path.

The default rules below are examples — replace them with your own initiative names and patterns
by creating a `grouping-rules.json` file in the same directory as this skill (see "Custom Rules" below).

| Initiative   | Patterns (filename or path contains) |
| ------------ | ------------------------------------ |
| auth         | `auth`, `sso`, `login`               |
| reporting    | `report`, `dashboard`, `metrics`     |
| data-ops     | `import`, `export`, `bulk`, `csv`    |
| integrations | `integration`, `sync`, `webhook`     |
| other        | No match (catch-all)                 |

Project-specific rules: if `grouping-rules.json` exists, read it and generate script logic from its `rules` array (pattern matching in order).

## Date Source

Use the **most recent LastWriteTime** among files in each group as the folder date (`YYYY-MM-DD`). Ensures folders reflect when work was last touched.

## Script

Run from project root. Preview first, then execute after user confirms. Detect OS with `uname -s`, then use the matching branch.

### macOS / Linux (Python)

Python is pre-installed on macOS and most Linux distros, handles `mtime` uniformly, and is safer than bash globbing for this kind of grouping.

```python
#!/usr/bin/env python3
import os, re, shutil
from datetime import datetime
from pathlib import Path

BASE = Path(".temp")
RULES = [
    ("auth",         lambda n, p: "auth" in n or "sso" in n or "login" in n),
    ("reporting",    lambda n, p: "report" in n or "dashboard" in n or "metrics" in n),
    ("data-ops",     lambda n, p: "import" in n or "export" in n or "bulk" in n or "csv" in n),
    ("integrations", lambda n, p: "integration" in n or "sync" in n or "webhook" in n),
]
ALREADY_ORGANIZED = re.compile(r"^\d{4}-\d{2}-\d{2}-")

groups = {}
for f in BASE.rglob("*"):
    if not f.is_file():
        continue
    if any(ALREADY_ORGANIZED.match(part) for part in f.relative_to(BASE).parts[:-1]):
        continue
    name = f.name.lower()
    parent = str(f.parent).lower()
    group = next((g for g, match in RULES if match(name, parent)), "other")
    date = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d")
    groups.setdefault(group, []).append((f, date))

for group, items in groups.items():
    latest = max(d for _, d in items)
    folder = BASE / f"{latest}-{group}"
    folder.mkdir(parents=True, exist_ok=True)
    for src, _ in items:
        dest = folder / src.name
        if src.resolve() != dest.resolve():
            shutil.move(str(src), str(dest))

# Remove empty dirs
for d in sorted([p for p in BASE.rglob("*") if p.is_dir()], reverse=True):
    try: d.rmdir()
    except OSError: pass
```

### Windows (PowerShell)

```powershell
$basePath = ".temp"
$files = Get-ChildItem -Path $basePath -Recurse -File
$groups = @{}

foreach ($file in $files) {
  $name = $file.Name.ToLower()
  $date = $file.LastWriteTime.ToString("yyyy-MM-dd")
  $group = "other"
  if ($name -like "*auth*" -or $name -like "*sso*" -or $name -like "*login*") { $group = "auth" }
  elseif ($name -like "*report*" -or $name -like "*dashboard*" -or $name -like "*metrics*") { $group = "reporting" }
  elseif ($name -like "*import*" -or $name -like "*export*" -or $name -like "*bulk*" -or $name -like "*csv*") { $group = "data-ops" }
  elseif ($name -like "*integration*" -or $name -like "*sync*" -or $name -like "*webhook*") { $group = "integrations" }
  if (-not $groups.ContainsKey($group)) { $groups[$group] = @() }
  $groups[$group] += @{ File = $file; Date = $date }
}

foreach ($groupName in $groups.Keys) {
  $groupFiles = $groups[$groupName]
  $latestDate = ($groupFiles | ForEach-Object { $_.Date } | Sort-Object -Descending | Select-Object -First 1)
  $newFolder = Join-Path $basePath "$latestDate-$groupName"
  if (-not (Test-Path $newFolder)) { New-Item -ItemType Directory -Path $newFolder -Force | Out-Null }
  foreach ($item in $groupFiles) {
    $file = $item.File
    $targetPath = Join-Path $newFolder $file.Name
    if ($file.FullName -ne $targetPath) { Move-Item -Path $file.FullName -Destination $targetPath -Force }
  }
}

Get-ChildItem -Path $basePath -Directory -Recurse | Where-Object { (Get-ChildItem -Path $_.FullName -Recurse -File).Count -eq 0 } | Remove-Item -Force -Recurse
```

## Custom Rules

Create a `grouping-rules.json` alongside this skill to override the defaults. Format:

```json
{
  "rules": [
    { "initiative": "auth", "patterns": ["sso", "login", "auth"] },
    { "initiative": "reporting", "patterns": ["report", "dashboard"] },
    { "initiative": "data-ops", "patterns": ["import", "export", "bulk"] }
  ]
}
```

The agent reads this file and generates matching script logic from the `rules` array (pattern matching in order, first match wins).

## Considerations

| Consideration         | Guidance                                                                                                                                                                                                                                                   |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Dry run first**     | Run with a preview loop before moving; show user planned moves                                                                                                                                                                                             |
| **Name conflicts**    | If target file exists, append `_1`, `_2` etc. or ask user                                                                                                                                                                                                  |
| **Rollback**          | Store versions before updates. A simple backup is `cp -R .temp ".temp-backup-$(date +%Y%m%d-%H%M)"` (macOS/Linux) or `Copy-Item -Recurse .temp .temp-backup-$(Get-Date -Format 'yyyyMMdd-HHmm')` (Windows) before running |
| **Loose files**       | Files not matching any rule go to `YYYY-MM-DD-other`                                                                                                                                                                                                       |
| **Already organized** | Skip files already in a `YYYY-MM-DD-*` folder at root of .temp                                                                                                                                                                                             |
| **Custom rules**      | Add project-specific patterns in `grouping-rules.json`; agent reads and merges with defaults                                                                                                                                                               |
| **Folder name**       | Target is `.temp`; if project uses `.tmp`, adjust `$basePath`                                                                                                                                                                                              |
| **Re-running**        | Safe to re-run: files already in `YYYY-MM-DD-*` folders resolve to same target and are skipped                                                                                                                                                             |
