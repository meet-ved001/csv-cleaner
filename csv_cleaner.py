"""
csv_cleaner.py
==============
GLOCAL Foundation of Canada — Data Standardization Tool
Task Code: T01148 | Track: Data | Level: Intermediate

PURPOSE
-------
Cleans and standardizes messy CSV files containing volunteer/contact records.
Fixes common real-world problems: inconsistent name casing, mixed date formats,
malformed emails, extra whitespace, inconsistent phone numbers, duplicate rows,
and non-standard category/label values.

USAGE
-----
    python csv_cleaner.py input.csv

    Optional flags:
        --output results.csv        Custom output filename (default: input_cleaned.csv)
        --date-format %Y-%m-%d      Target date format (default: YYYY-MM-DD)
        --delimiter ;               Input delimiter if not a comma
        --dry-run                   Preview changes without writing output

REQUIREMENTS
------------
Uses only Python standard library (csv, re, os, sys, argparse, datetime, collections).
No pip installs needed.

OUTPUT
------
1. A cleaned CSV file (same columns, standardized values)
2. A printed audit report showing exactly what was changed and flagged

WHAT IT FIXES
-------------
  Names       → Title Case, collapsed extra spaces (e.g. "  john   DOE " → "John Doe")
  Emails      → Lowercased, whitespace stripped, flagged if malformed
  Phones      → Normalized to (XXX) XXX-XXXX for 10-digit North American numbers
  Dates       → Parses many common formats → outputs as YYYY-MM-DD (or custom)
  Categories  → Strips whitespace, lowercases for consistency
  Duplicates  → Flags exact duplicate rows (keeps first, marks rest)
  Blanks      → Counts and reports missing values per column
"""

import csv
import re
import os
import sys
import argparse
import logging
from datetime import datetime
from collections import defaultdict


# ──────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────

# Columns treated as "name" fields → Title Case
NAME_COLUMNS = {"name", "full name", "fullname", "first name", "firstname",
                "last name", "lastname", "contact", "volunteer name"}

# Columns treated as "email" fields → lowercase + validation
EMAIL_COLUMNS = {"email", "e-mail", "email address", "emailaddress"}

# Columns treated as "phone" fields → normalized format
PHONE_COLUMNS = {"phone", "phone number", "phonenumber", "tel", "telephone",
                 "mobile", "cell"}

# Columns treated as "date" fields → parsed + reformatted
DATE_COLUMNS = {"date", "joined", "join date", "joindate", "start date",
                "startdate", "dob", "birth date", "birthdate", "event date",
                "eventdate", "registration date", "registered"}

# Columns treated as "category" fields → stripped + lowercased
CATEGORY_COLUMNS = {"status", "role", "type", "category", "group", "team",
                    "department", "region", "province", "track"}

# Date formats to try when parsing incoming dates (order matters)
DATE_INPUT_FORMATS = [
    "%Y-%m-%d", "%d-%m-%Y", "%m-%d-%Y",
    "%Y/%m/%d", "%d/%m/%Y", "%m/%d/%Y",
    "%d %b %Y", "%d %B %Y", "%B %d, %Y",
    "%b %d, %Y", "%d-%b-%Y", "%d %b, %Y",
    "%Y%m%d",
]

# Simple email regex
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


# ──────────────────────────────────────────────
# CLEANERS
# ──────────────────────────────────────────────

def clean_name(value):
    """Collapse whitespace and apply Title Case."""
    cleaned = " ".join(value.split())
    return cleaned.title()


def clean_email(value):
    """Lowercase and strip whitespace. Return (cleaned, is_valid)."""
    cleaned = value.strip().lower()
    is_valid = bool(EMAIL_REGEX.match(cleaned))
    return cleaned, is_valid


def clean_phone(value):
    """
    Strip all non-digits. If 10 digits → (XXX) XXX-XXXX.
    If 11 digits starting with 1 → strip leading 1 then format.
    Otherwise return original with a flag.
    """
    digits = re.sub(r"\D", "", value)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}", True
    return value.strip(), False  # couldn't normalize


def clean_date(value, target_format="%Y-%m-%d"):
    """Try multiple input formats. Return (formatted_date, success)."""
    stripped = value.strip()
    for fmt in DATE_INPUT_FORMATS:
        try:
            dt = datetime.strptime(stripped, fmt)
            return dt.strftime(target_format), True
        except ValueError:
            continue
    return stripped, False  # unrecognized format — return original


def clean_category(value):
    """Strip whitespace and lowercase for consistency."""
    return value.strip().lower()


def clean_generic(value):
    """Universal fallback: strip leading/trailing whitespace."""
    return value.strip()


# ──────────────────────────────────────────────
# COLUMN TYPE DETECTOR
# ──────────────────────────────────────────────

def detect_column_type(header):
    """Map a column header to its cleaning category."""
    h = header.strip().lower()
    if h in NAME_COLUMNS:
        return "name"
    if h in EMAIL_COLUMNS:
        return "email"
    if h in PHONE_COLUMNS:
        return "phone"
    if h in DATE_COLUMNS:
        return "date"
    if h in CATEGORY_COLUMNS:
        return "category"
    return "generic"


# ──────────────────────────────────────────────
# AUDIT TRACKER
# ──────────────────────────────────────────────

class AuditTracker:
    def __init__(self):
        self.changes = defaultdict(int)       # col → number of values changed
        self.flags = defaultdict(list)        # issue_type → list of (row, col, value)
        self.blank_counts = defaultdict(int)  # col → blank count
        self.duplicate_rows = []              # list of row indices that are duplicates
        self.total_rows = 0

    def record_change(self, col):
        self.changes[col] += 1

    def record_flag(self, issue, row_num, col, value):
        self.flags[issue].append((row_num, col, value))

    def record_blank(self, col):
        self.blank_counts[col] += 1

    def record_duplicate(self, row_num):
        self.duplicate_rows.append(row_num)

    def print_report(self):
        separator = "─" * 60
        print(f"\n{'═' * 60}")
        print("  AUDIT REPORT — csv_cleaner.py")
        print(f"{'═' * 60}")
        print(f"  Total rows processed : {self.total_rows}")
        print(f"  Duplicate rows found : {len(self.duplicate_rows)}")
        if self.duplicate_rows:
            print(f"    Rows: {self.duplicate_rows}")

        print(f"\n{separator}")
        print("  VALUES CHANGED (standardization applied)")
        print(separator)
        if self.changes:
            for col, count in sorted(self.changes.items()):
                print(f"  {col:<30} {count:>4} value(s) updated")
        else:
            print("  No values needed changing.")

        print(f"\n{separator}")
        print("  BLANK / MISSING VALUES")
        print(separator)
        if self.blank_counts:
            for col, count in sorted(self.blank_counts.items()):
                print(f"  {col:<30} {count:>4} blank(s)")
        else:
            print("  No blank values found.")

        print(f"\n{separator}")
        print("  FLAGS (rows needing manual review)")
        print(separator)
        if self.flags:
            for issue, entries in self.flags.items():
                print(f"\n  ⚠  {issue} ({len(entries)} occurrence(s))")
                for row_num, col, value in entries[:10]:  # show max 10 per issue
                    print(f"     Row {row_num:>4} | {col:<20} | '{value}'")
                if len(entries) > 10:
                    print(f"     ... and {len(entries) - 10} more.")
        else:
            print("  No flags raised. Data looks clean!")

        print(f"\n{'═' * 60}\n")


# ──────────────────────────────────────────────
# MAIN CLEANER
# ──────────────────────────────────────────────

def clean_csv(input_path, output_path, date_format="%Y-%m-%d",
              delimiter=",", dry_run=False):
    audit = AuditTracker()

    # ── Read ──────────────────────────────────
    try:
        with open(input_path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter=delimiter)
            if reader.fieldnames is None:
                print("ERROR: Could not read headers from CSV. Is the file empty?")
                sys.exit(1)
            headers = reader.fieldnames
            rows = list(reader)
    except FileNotFoundError:
        print(f"ERROR: File not found — '{input_path}'")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR reading file: {e}")
        sys.exit(1)

    audit.total_rows = len(rows)
    col_types = {h: detect_column_type(h) for h in headers}

    # ── Deduplicate ───────────────────────────
    seen = set()
    cleaned_rows = []
    for i, row in enumerate(rows, start=2):  # row 1 = header
        row_tuple = tuple(row[h].strip() for h in headers)
        if row_tuple in seen:
            audit.record_duplicate(i)
            row["__duplicate__"] = "YES"
        else:
            seen.add(row_tuple)
            row["__duplicate__"] = "NO"
        cleaned_rows.append(row)

    # ── Clean each cell ───────────────────────
    for i, row in enumerate(cleaned_rows, start=2):
        for col in headers:
            raw = row[col]

            # Track blanks
            if raw.strip() == "":
                audit.record_blank(col)
                continue

            ctype = col_types[col]

            if ctype == "name":
                cleaned = clean_name(raw)
                if cleaned != raw:
                    audit.record_change(col)
                row[col] = cleaned

            elif ctype == "email":
                cleaned, valid = clean_email(raw)
                if cleaned != raw:
                    audit.record_change(col)
                if not valid:
                    audit.record_flag("Invalid email", i, col, raw)
                row[col] = cleaned

            elif ctype == "phone":
                cleaned, valid = clean_phone(raw)
                if cleaned != raw:
                    audit.record_change(col)
                if not valid:
                    audit.record_flag("Unrecognized phone format", i, col, raw)
                row[col] = cleaned

            elif ctype == "date":
                cleaned, success = clean_date(raw, date_format)
                if cleaned != raw:
                    audit.record_change(col)
                if not success:
                    audit.record_flag("Unrecognized date format", i, col, raw)
                row[col] = cleaned

            elif ctype == "category":
                cleaned = clean_category(raw)
                if cleaned != raw:
                    audit.record_change(col)
                row[col] = cleaned

            else:
                cleaned = clean_generic(raw)
                if cleaned != raw:
                    audit.record_change(col)
                row[col] = cleaned

    # ── Write output ──────────────────────────
    out_headers = headers + ["__duplicate__"]

    if not dry_run:
        try:
            with open(output_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=out_headers)
                writer.writeheader()
                writer.writerows(cleaned_rows)
            print(f"\n✓ Cleaned file saved to: {output_path}")
        except Exception as e:
            print(f"ERROR writing output: {e}")
            sys.exit(1)
    else:
        print("\n[DRY RUN] No file written. Audit report only.")

    # ── Print report ──────────────────────────
    audit.print_report()


# ──────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Standardize messy CSV files: names, emails, phones, dates, categories.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python csv_cleaner.py volunteers.csv
  python csv_cleaner.py volunteers.csv --output volunteers_clean.csv
  python csv_cleaner.py data.csv --date-format "%d/%m/%Y" --delimiter ";"
  python csv_cleaner.py data.csv --dry-run
        """
    )
    parser.add_argument("input", help="Path to input CSV file")
    parser.add_argument("--output", help="Path for cleaned output CSV (default: input_cleaned.csv)")
    parser.add_argument("--date-format", default="%Y-%m-%d",
                        help="Target date output format (default: %%Y-%%m-%%d)")
    parser.add_argument("--delimiter", default=",",
                        help="CSV delimiter character (default: comma)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print audit report without writing output file")

    args = parser.parse_args()

    # Auto-generate output filename
    if args.output:
        output_path = args.output
    else:
        base, ext = os.path.splitext(args.input)
        output_path = f"{base}_cleaned{ext or '.csv'}"

    print(f"\ncsv_cleaner.py — GLOCAL Foundation of Canada")
    print(f"Input  : {args.input}")
    if not args.dry_run:
        print(f"Output : {output_path}")
    print(f"Target date format: {args.date_format}")

    clean_csv(
        input_path=args.input,
        output_path=output_path,
        date_format=args.date_format,
        delimiter=args.delimiter,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
