# csv_cleaner.py — Documentation
**GLOCAL Foundation of Canada | Task T01148 | Data Track**

---

## Table of Contents
1. [What This Script Does](#what-this-script-does)
2. [How to Run It](#how-to-run-it)
3. [How It Works — Step by Step](#how-it-works--step-by-step)
4. [Script Structure Map](#script-structure-map)
5. [What Each Section Does](#what-each-section-does)
6. [What Gets Fixed and How](#what-gets-fixed-and-how)
7. [Understanding the Audit Report](#understanding-the-audit-report)
8. [How to Customize It](#how-to-customize-it)
9. [Python Concepts Used](#python-concepts-used)
10. [Troubleshooting](#troubleshooting)

---

## What This Script Does

When organizations collect data through web forms, spreadsheets, or manual entry,
the result is almost always inconsistent. Different volunteers enter names in all-caps,
dates in different formats, phone numbers with or without dashes, and emails with
accidental spaces. Over time this makes the data hard to search, filter, or use.

`csv_cleaner.py` reads any CSV file and automatically standardizes it:

| Problem | Example Input | Fixed Output |
|---|---|---|
| Inconsistent name casing | `"  john   DOE "` | `"John Doe"` |
| Uppercase emails | `"John@Gmail.COM "` | `"john@gmail.com"` |
| Mixed phone formats | `"4165551234"` | `"(416) 555-1234"` |
| Mixed date formats | `"15/04/2024"` | `"2024-04-15"` |
| Inconsistent labels | `"ACTIVE "` | `"active"` |
| Duplicate rows | row 3 = row 7 | flagged with `__duplicate__ = YES` |
| Malformed emails | `"alice@"` | kept as-is, **flagged for review** |

It does NOT delete or overwrite your original file. It produces a **new cleaned CSV**
and prints an **audit report** so you know exactly what changed.

---

## How to Run It

### Requirements
- Python 3.6 or higher (no extra packages to install)
- Your CSV file and `csv_cleaner.py` in the same folder

### Basic usage
```
python csv_cleaner.py volunteers.csv
```
This creates `volunteers_cleaned.csv` in the same folder.

### All options
```
python csv_cleaner.py INPUT [--output FILE] [--date-format FMT] [--delimiter CHAR] [--dry-run]
```

| Flag | What it does | Example |
|---|---|---|
| *(none)* | Clean the file, auto-name the output | `python csv_cleaner.py data.csv` |
| `--output` | Choose the output filename yourself | `--output results_clean.csv` |
| `--date-format` | Change how dates are written in output | `--date-format "%d/%m/%Y"` |
| `--delimiter` | Use if fields are separated by `;` instead of `,` | `--delimiter ";"` |
| `--dry-run` | Show report only — don't write any file | `--dry-run` |

### Getting help from Python itself
```
python csv_cleaner.py --help
```

---

## How It Works — Step by Step

When you run the script, here is exactly what happens in order:

```
1. READ        Open the CSV file. Read headers and all rows into memory.

2. PRE-COMPUTE Look at each column header. Decide what type it is
               (name / email / phone / date / category / generic).

3. DEDUPLICATE Go through every row. For each one, create a "fingerprint"
               (a snapshot of all its values). If we've seen that fingerprint
               before, flag the row as a duplicate.

4. CLEAN       Loop through every row × every column.
               For each cell: skip if blank, otherwise call the right cleaner.
               Record what changed and what looks suspicious.

5. WRITE       Save the cleaned rows to a new CSV file.
               Add a new column "__duplicate__" so you can filter duplicates in Excel.

6. REPORT      Print a summary: what was fixed, what's blank, what needs review.
```

---

## Script Structure Map

```
csv_cleaner.py
│
├── IMPORTS                     Standard library modules only
│
├── SECTION 1: CONFIGURATION
│   ├── NAME_COLUMNS            Set of column names → name cleaner
│   ├── EMAIL_COLUMNS           Set of column names → email cleaner
│   ├── PHONE_COLUMNS           Set of column names → phone cleaner
│   ├── DATE_COLUMNS            Set of column names → date cleaner
│   ├── CATEGORY_COLUMNS        Set of column names → category cleaner
│   ├── DATE_INPUT_FORMATS      List of date patterns to try when reading dates
│   └── EMAIL_REGEX             Compiled pattern for validating email addresses
│
├── SECTION 2: CLEANER FUNCTIONS
│   ├── clean_name(value)       Title Case + collapse whitespace
│   ├── clean_email(value)      Lowercase + validate structure
│   ├── clean_phone(value)      Strip non-digits + format (XXX) XXX-XXXX
│   ├── clean_date(value, fmt)  Try many input formats → unified output
│   ├── clean_category(value)   Strip + lowercase
│   └── clean_generic(value)    Strip only (safe fallback)
│
├── SECTION 3: COLUMN TYPE DETECTOR
│   └── detect_column_type(header)   Check header against config sets → return type string
│
├── SECTION 4: AUDIT TRACKER
│   └── class AuditTracker
│       ├── __init__()          Set up tracking containers
│       ├── record_change()     Count a modified cell
│       ├── record_flag()       Log a problem for review
│       ├── record_blank()      Count an empty cell
│       ├── record_duplicate()  Log a duplicate row
│       └── print_report()      Print the formatted summary
│
├── SECTION 5: MAIN CLEANING FUNCTION
│   └── clean_csv(...)          Orchestrates all 6 steps (read→dedup→clean→write→report)
│
└── SECTION 6: COMMAND-LINE INTERFACE
    ├── main()                  Parse arguments, build output path, call clean_csv()
    └── if __name__ == "__main__"   Entry point guard
```

---

## What Each Section Does

### Section 1 — Configuration
This is the "settings" area. You don't need to touch the code logic — just add
column names to the right set if your CSV uses different headers.

**Example:** Your CSV has a column called `"organizer"` with people's names.
Add `"organizer"` to `NAME_COLUMNS` and it will automatically get Title Case treatment.

```python
NAME_COLUMNS = {
    "name", "full name", "volunteer name",
    "organizer"    # ← add your column here
}
```

---

### Section 2 — Cleaner Functions
Each function handles exactly one type of cleaning. They are intentionally small
so they're easy to read, test, and modify independently.

**Why separate functions instead of one big function?**
- Easier to understand — each function has one job
- Easier to test — you can call `clean_phone("416-555-1234")` by itself
- Easier to modify — changing phone logic doesn't risk breaking email logic

---

### Section 3 — Column Type Detector
`detect_column_type(header)` is the bridge between your CSV's column names and
the cleaner functions. It normalizes the header to lowercase and checks which
configuration set it belongs to.

```
"Email Address" → lowercase → "email address" → in EMAIL_COLUMNS → return "email"
"Notes"         → lowercase → "notes"         → not in any set  → return "generic"
```

---

### Section 4 — Audit Tracker
The `AuditTracker` class is a scoreboard. It silently collects statistics
while the cleaning loop runs, then prints everything at the end.

**Why a class?**
Because we need to pass several related counters and lists around together.
A class keeps them organized under one name (`audit`) rather than having
5 separate variables floating around the code.

**`defaultdict` explained:**
```python
# Normal dict — crashes if key doesn't exist:
counts = {}
counts["Name"] += 1   # KeyError! "Name" doesn't exist yet

# defaultdict(int) — auto-initializes missing keys to 0:
counts = defaultdict(int)
counts["Name"] += 1   # Works fine. "Name" starts at 0, becomes 1.
```

---

### Section 5 — Main Cleaning Function
`clean_csv()` is the director. It calls all the other pieces in the right order.
Think of it as the recipe: "first do this, then that, then write the result."

The core cleaning loop looks like this conceptually:
```
for each row in the file:
    for each column in that row:
        if the cell is blank → record blank, skip
        figure out what type this column is
        call the right cleaner
        if the value changed → record the change
        if there's a problem → record the flag
        update the cell
```

---

### Section 6 — Command-Line Interface
`main()` uses Python's `argparse` library to handle everything you type after
`python csv_cleaner.py`. It maps your words into Python variables:

```
python csv_cleaner.py volunteers.csv --output clean.csv --dry-run
                      ↓                ↓               ↓
                  args.input      args.output     args.dry_run = True
```

The `if __name__ == "__main__":` guard at the bottom is standard Python practice.
It means: "only run `main()` if someone ran this file directly — not if it was
imported by another script."

---

## What Gets Fixed and How

### Names → Title Case
```python
" ".join(value.split()).title()
```
- `value.split()` splits on any whitespace and discards empty pieces
- `" ".join(...)` puts it back together with exactly one space
- `.title()` capitalizes the first letter of each word

### Emails → Lowercase + Validated
```python
value.strip().lower()
EMAIL_REGEX.match(cleaned)
```
- `.strip()` removes invisible whitespace at the edges
- `.lower()` makes all letters lowercase
- The regex checks for the structure `something@something.tld`
- Invalid ones are **not deleted** — they're kept as-is but **flagged**

### Phones → (XXX) XXX-XXXX
```python
re.sub(r"\D", "", value)   # strip all non-digits
```
- Remove everything that isn't a number
- If 11 digits starting with `1` → strip the country code
- If exactly 10 digits → format as `(416) 555-1234`
- Otherwise → keep original and flag

### Dates → Unified Format
```python
datetime.strptime(stripped, fmt)   # parse
dt.strftime(target_format)         # reformat
```
- Try 13 different input patterns in order
- First one that succeeds → reformat to `YYYY-MM-DD` (or your chosen format)
- If none match → keep original and flag

### Categories → Lowercase
```python
value.strip().lower()
```
- Removes invisible whitespace
- Lowercases everything so "Active", "ACTIVE", "active" all become "active"

### Duplicates → Flagged
```python
row_tuple = tuple(row[h].strip() for h in headers)
if row_tuple in seen: ...
```
- Each row is converted to a tuple of its values
- Tuples are stored in a set for fast lookup
- If the tuple already exists → it's a duplicate

---

## Understanding the Audit Report

After cleaning, you'll see a report like this:

```
════════════════════════════════════════════════════════════
  AUDIT REPORT — csv_cleaner.py
════════════════════════════════════════════════════════════
  Total rows processed :  12
  Duplicate rows found :   1
    Rows: [8]

────────────────────────────────────────────────────────────
  VALUES CHANGED (standardization applied)
────────────────────────────────────────────────────────────
  Date                              9 value(s) updated
  Email                             2 value(s) updated
  Name                             11 value(s) updated
  Phone                             8 value(s) updated
  Role                              4 value(s) updated
  Status                            4 value(s) updated

────────────────────────────────────────────────────────────
  BLANK / MISSING VALUES
────────────────────────────────────────────────────────────
  Email                             1 blank(s)
  Phone                             2 blank(s)

────────────────────────────────────────────────────────────
  FLAGS (rows needing manual review)
────────────────────────────────────────────────────────────

  ⚠  Invalid email (2 occurrence(s))
     Row    4 | Email                | 'alice@'
     Row    7 | Email                | 'jameswilson'
════════════════════════════════════════════════════════════
```

**Reading the report:**
- **VALUES CHANGED** → these were fixed automatically. No action needed.
- **BLANK / MISSING** → open your CSV and fill these in manually.
- **FLAGS** → open your CSV, go to the listed row, and fix the value by hand.
  The script kept the original value — it didn't guess.

---

## How to Customize It

### Add a new column name to an existing type
```python
# In SECTION 1, add your column name to the right set:
NAME_COLUMNS = {
    "name", "full name", "organizer", "presenter"  # ← added
}
```

### Change the default output date format
```python
# In main(), change the default= value:
parser.add_argument("--date-format", default="%d/%m/%Y", ...)
# Or just pass it on the command line: --date-format "%d/%m/%Y"
```

### Add a new date input format
```python
# In SECTION 1, add your format to DATE_INPUT_FORMATS:
DATE_INPUT_FORMATS = [
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%Y.%m.%d",   # ← added: 2024.04.15
    ...
]
```

### Add an entirely new cleaning type (advanced)
1. Add a new set of column names (e.g. `URL_COLUMNS`)
2. Write a `clean_url(value)` function in Section 2
3. Add an `if h in URL_COLUMNS: return "url"` check in `detect_column_type()`
4. Add an `elif ctype == "url":` branch in the cleaning loop in `clean_csv()`

---

## Python Concepts Used

| Concept | Where Used | What It Does |
|---|---|---|
| `set` | `NAME_COLUMNS`, `seen` | Fast membership checking (`in` operator) |
| `dict` | `col_types`, each CSV row | Key-value mapping |
| `defaultdict` | `audit.changes`, `audit.flags` | Dict that auto-creates missing keys |
| `tuple` | Row fingerprints for duplicate check | Immutable, hashable list — can be stored in a set |
| `re.compile` / `re.sub` | Email regex, phone digit stripping | Pattern matching and text replacement |
| `datetime.strptime` | Date parsing | Convert text → datetime object |
| `datetime.strftime` | Date formatting | Convert datetime object → text |
| `csv.DictReader` | Reading CSV | Reads rows as dicts keyed by column name |
| `csv.DictWriter` | Writing CSV | Writes dicts as CSV rows |
| `argparse` | `main()` | Parses command-line flags |
| `try / except` | File read/write | Graceful error handling |
| `enumerate(x, start=2)` | Row loops | Iterate with a counter starting at 2 |
| `if __name__ == "__main__"` | Bottom of file | Only run main() when executed directly |
| f-strings | Throughout | String formatting: `f"Hello {name}"` |

---

## Troubleshooting

**"No such file or directory"**
→ You're not in the right folder. Use `cd` to navigate to where your files are.
```
cd C:\Users\YourName\Downloads
python csv_cleaner.py volunteers.csv
```

**"Python is not recognized"**
→ Python isn't installed, or not in your system PATH.
Download from https://python.org — make sure to check "Add Python to PATH" during install.

**Dates aren't being recognized**
→ Your format isn't in the list. Add it to `DATE_INPUT_FORMATS` in Section 1.
Use Python strftime format codes: `%d` = day, `%m` = month, `%Y` = 4-digit year.

**A column isn't being cleaned**
→ Its header name isn't in the configuration sets. Add it to the right set in Section 1.

**I want to preview without writing a file**
→ Add `--dry-run` to your command:
```
python csv_cleaner.py volunteers.csv --dry-run
```

**My CSV uses semicolons (`;`) not commas**
→ This is common with European Excel exports. Use:
```
python csv_cleaner.py data.csv --delimiter ";"
```
