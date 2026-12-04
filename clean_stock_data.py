"""
Comprehensive Stock Dataset Cleaning Script
Historical Equity Analytics Project
Uses Python stdlib only (csv, statistics, datetime, collections, zipfile, xml)
to avoid pandas DLL issues under Application Control policy.
Produces:
  - cleaned_stock_dataset.csv
  - cleaning_log.csv
  - data_cleaning_report.xlsx  (built via OpenXML zipfile — no external libs)
"""

import csv
import statistics
import math
import datetime
import collections
import zipfile
import os
import re
import sys
import io

INPUT_FILE   = "stock_price_f.csv"
CLEANED_FILE = "cleaned_stock_dataset.csv"
LOG_FILE     = "cleaning_log.csv"
REPORT_FILE  = "data_cleaning_report.xlsx"

# ---------------------------------------------------------------------------
# 1. LOAD RAW DATA
# ---------------------------------------------------------------------------
print("[1] Loading raw data...")
raw_rows = []
with open(INPUT_FILE, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    for row in reader:
        raw_rows.append(row)

total_raw = len(raw_rows)
print(f"    Loaded {total_raw:,} rows, columns: {fieldnames}")

# ---------------------------------------------------------------------------
# 2. BEFORE-STATS (baseline quality snapshot)
# ---------------------------------------------------------------------------
def count_missing(rows, col):
    return sum(1 for r in rows if r.get(col, "").strip() == "")

def count_non_numeric(rows, col):
    count = 0
    for r in rows:
        v = r.get(col, "").strip()
        if v == "":
            continue
        try:
            float(v)
        except ValueError:
            count += 1
    return count

price_cols = ["Open", "High", "Low", "Close"]
all_cols   = ["Date", "Stock", "Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits"]

before_missing = {c: count_missing(raw_rows, c) for c in all_cols}
before_non_numeric = {c: count_non_numeric(raw_rows, c) for c in price_cols + ["Volume"]}
before_full_dups = total_raw - len({tuple(r[c] for c in all_cols) for r in raw_rows})

print(f"    Missing values: {before_missing}")
print(f"    Non-numeric in price/volume cols: {before_non_numeric}")
print(f"    Full duplicate rows: {before_full_dups}")

# ---------------------------------------------------------------------------
# 3. CLEANING LOG setup
# ---------------------------------------------------------------------------
log_entries = []  # list of dicts

def log(issue_type, row_index, stock, date, detail, action):
    log_entries.append({
        "row_index_original": row_index,
        "stock": stock,
        "date": date,
        "issue_type": issue_type,
        "detail": detail,
        "action": action,
    })

# ---------------------------------------------------------------------------
# 4. PARSE & NORMALIZE DATE
# ---------------------------------------------------------------------------
print("[2] Parsing and normalising dates...")

def parse_date(raw_date_str):
    """
    Accepts formats like:
      '2000-01-03 00:00:00+05:30'
      '2000-01-03'
      '2000/01/03'
      '03-01-2000'
    Returns 'YYYY-MM-DD' string or None on failure.
    """
    s = raw_date_str.strip()
    # Strip timezone part
    s = re.sub(r'\s*[+-]\d{2}:\d{2}$', '', s)
    s = re.sub(r'\s*UTC$', '', s, flags=re.IGNORECASE)
    # Strip time part
    s = re.sub(r'\s+\d{2}:\d{2}:\d{2}.*$', '', s)
    s = s.strip()
    formats = ["%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y"]
    for fmt in formats:
        try:
            dt = datetime.datetime.strptime(s, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None

date_parse_errors = 0
for i, row in enumerate(raw_rows):
    parsed = parse_date(row.get("Date", ""))
    if parsed is None:
        date_parse_errors += 1
        log("INVALID_DATE", i+2, row.get("Stock",""), row.get("Date",""),
            f"Cannot parse date '{row.get('Date','')}'", "FLAGGED_FOR_REMOVAL")
    row["_date_parsed"] = parsed   # store normalised date back

print(f"    Date parse errors: {date_parse_errors}")

# ---------------------------------------------------------------------------
# 5. CAST NUMERICS
# ---------------------------------------------------------------------------
print("[3] Casting numeric columns...")

def safe_float(val, default=None):
    try:
        v = float(str(val).strip())
        return v
    except (ValueError, TypeError):
        return default

def safe_int(val, default=None):
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return default

cast_errors = collections.defaultdict(int)
for i, row in enumerate(raw_rows):
    for col in price_cols:
        v = safe_float(row.get(col, ""))
        row[col + "_num"] = v
        if v is None:
            cast_errors[col] += 1
            log("CAST_ERROR", i+2, row.get("Stock",""), row.get("_date_parsed",""),
                f"Non-numeric value in {col}: '{row.get(col,'')}'", "FLAGGED_FOR_REMOVAL")

    vol = safe_int(row.get("Volume", ""))
    row["Volume_num"] = vol
    if vol is None:
        cast_errors["Volume"] += 1
        log("CAST_ERROR", i+2, row.get("Stock",""), row.get("_date_parsed",""),
            f"Non-numeric value in Volume: '{row.get('Volume','')}'", "FLAGGED_FOR_REMOVAL")

    for col in ["Dividends", "Stock Splits"]:
        v = safe_float(row.get(col, ""))
        row[col + "_num"] = v

print(f"    Cast errors: {dict(cast_errors)}")

# ---------------------------------------------------------------------------
# 6. FILTER: remove rows with parse/cast errors, missing critical fields
# ---------------------------------------------------------------------------
print("[4] Removing rows with critical parse/cast errors...")

def row_is_critical_ok(row, idx):
    """Return True if row passes basic critical checks."""
    if row["_date_parsed"] is None:
        return False
    if row.get("Stock","").strip() == "":
        log("MISSING_STOCK", idx+2, "", row.get("_date_parsed",""),
            "Stock ticker is empty", "REMOVED")
        return False
    for col in price_cols:
        if row[col+"_num"] is None:
            return False
    if row["Volume_num"] is None:
        return False
    return True

working = []
removed_critical = 0
for i, row in enumerate(raw_rows):
    if row_is_critical_ok(row, i):
        working.append(row)
    else:
        removed_critical += 1

print(f"    Removed {removed_critical} rows with critical errors. Remaining: {len(working):,}")

# ---------------------------------------------------------------------------
# 7. REMOVE FULL DUPLICATES
# ---------------------------------------------------------------------------
print("[5] Removing full duplicate rows...")

seen_full = set()
deduped = []
removed_full_dup = 0
for i, row in enumerate(working):
    key = tuple(row.get(c,"") for c in all_cols)
    if key in seen_full:
        removed_full_dup += 1
        log("FULL_DUPLICATE", "—", row.get("Stock",""), row.get("_date_parsed",""),
            "Exact duplicate row", "REMOVED")
    else:
        seen_full.add(key)
        deduped.append(row)

print(f"    Removed {removed_full_dup} full duplicate rows. Remaining: {len(deduped):,}")

# ---------------------------------------------------------------------------
# 8. REMOVE DATE+STOCK DUPLICATES (keep first occurrence)
# ---------------------------------------------------------------------------
print("[6] Removing Date+Stock duplicates (keep first)...")

seen_ds = set()
no_ds_dups = []
removed_ds_dup = 0
for row in deduped:
    key = (row["_date_parsed"], row.get("Stock","").strip())
    if key in seen_ds:
        removed_ds_dup += 1
        log("DATE_STOCK_DUPLICATE", "—", row.get("Stock",""), row.get("_date_parsed",""),
            "Duplicate Date+Stock key (kept first)", "REMOVED")
    else:
        seen_ds.add(key)
        no_ds_dups.append(row)

print(f"    Removed {removed_ds_dup} Date+Stock duplicates. Remaining: {len(no_ds_dups):,}")

# ---------------------------------------------------------------------------
# 9. REMOVE NEGATIVE / ZERO PRICES
# ---------------------------------------------------------------------------
print("[7] Removing rows with negative or zero prices...")

valid_price = []
removed_neg_price = 0
for row in no_ds_dups:
    has_bad = False
    for col in price_cols:
        v = row[col+"_num"]
        if v <= 0:
            has_bad = True
            log("INVALID_PRICE", "—", row.get("Stock",""), row.get("_date_parsed",""),
                f"{col}={v} is <= 0", "REMOVED")
            break
    if not has_bad:
        valid_price.append(row)
    else:
        removed_neg_price += 1

print(f"    Removed {removed_neg_price} rows with invalid prices. Remaining: {len(valid_price):,}")

# ---------------------------------------------------------------------------
# 10. REMOVE NEGATIVE VOLUME
# ---------------------------------------------------------------------------
print("[8] Removing rows with negative volume...")

valid_vol = []
removed_neg_vol = 0
for row in valid_price:
    if row["Volume_num"] < 0:
        removed_neg_vol += 1
        log("NEGATIVE_VOLUME", "—", row.get("Stock",""), row.get("_date_parsed",""),
            f"Volume={row['Volume_num']}", "REMOVED")
    else:
        valid_vol.append(row)

print(f"    Removed {removed_neg_vol} negative-volume rows. Remaining: {len(valid_vol):,}")

# ---------------------------------------------------------------------------
# 11. FLAG ZERO-VOLUME FLAT OHLC ROWS (stale carry-forward / holiday markers)
#     These are NOT removed — market data providers emit them on exchange holidays.
#     They are flagged in the log and a flag column is added.
# ---------------------------------------------------------------------------
print("[9] Flagging zero-volume flat OHLC rows (holiday/carry-forward)...")

flagged_flat = 0
for row in valid_vol:
    o = row["Open_num"]; h = row["High_num"]; lo = row["Low_num"]; c = row["Close_num"]
    v = row["Volume_num"]
    flat = (o == h == lo == c)
    row["_is_flat_zero_vol"] = (flat and v == 0)
    if flat and v == 0:
        flagged_flat += 1
        log("FLAT_ZERO_VOLUME", "—", row.get("Stock",""), row.get("_date_parsed",""),
            f"Open=High=Low=Close={o}, Volume=0 — likely holiday/no-trade day",
            "FLAGGED_holiday_marker_retained")

print(f"    Flagged {flagged_flat} flat zero-volume rows (retained, holiday markers).")

# ---------------------------------------------------------------------------
# 12. OHLC CONSTRAINT VIOLATIONS
#     High >= max(Open, Close) >= min(Open, Close) >= Low
#     Tolerance: floating point rounding up to 1e-6
# ---------------------------------------------------------------------------
print("[10] Checking and correcting OHLC constraint violations...")

EPS = 1e-6
ohlc_violations = 0

for row in valid_vol:
    o = row["Open_num"]; h = row["High_num"]; lo = row["Low_num"]; c = row["Close_num"]
    # Determine actual high/low from the four values
    true_high = max(o, h, lo, c)
    true_low  = min(o, h, lo, c)

    corrected = False
    details = []

    if h < c - EPS or h < o - EPS:
        details.append(f"High({h:.4f}) < max(Open({o:.4f}), Close({c:.4f}))")
        row["High_num"] = true_high
        corrected = True

    if lo > c + EPS or lo > o + EPS:
        details.append(f"Low({lo:.4f}) > min(Open({o:.4f}), Close({c:.4f}))")
        row["Low_num"] = true_low
        corrected = True

    if h < lo - EPS:
        details.append(f"High({h:.4f}) < Low({lo:.4f})")
        row["High_num"] = true_high
        row["Low_num"]  = true_low
        corrected = True

    if corrected:
        ohlc_violations += 1
        log("OHLC_VIOLATION", "—", row.get("Stock",""), row.get("_date_parsed",""),
            "; ".join(details),
            f"CORRECTED: High set to {row['High_num']:.4f}, Low set to {row['Low_num']:.4f}")

print(f"    Corrected {ohlc_violations} OHLC constraint violations.")

# ---------------------------------------------------------------------------
# 13. OUTLIER DETECTION  — per-stock daily return IQR method
#     Flag (but DO NOT remove) rows where single-day absolute return > 50%
#     AND the row is not on a known corporate-action date (Dividends > 0 or
#     Stock Splits != 0).  Extreme single-day moves can be genuine; we flag
#     them so the analyst can review.
# ---------------------------------------------------------------------------
print("[11] Detecting extreme single-day return outliers (per stock)...")

# Group rows by stock, sort by date
stock_rows = collections.defaultdict(list)
for row in valid_vol:
    stock_rows[row["Stock"].strip()].append(row)

for stock, rows in stock_rows.items():
    rows.sort(key=lambda r: r["_date_parsed"])
    for j in range(1, len(rows)):
        prev_close = rows[j-1]["Close_num"]
        curr_close = rows[j]["Close_num"]
        if prev_close <= 0:
            continue
        daily_return = abs((curr_close - prev_close) / prev_close)
        rows[j]["_daily_return"] = daily_return
        if daily_return > 0.50:
            # Check if corporate action explains it
            div  = rows[j].get("Dividends_num") or 0.0
            splt = rows[j].get("Stock Splits_num") or 0.0
            if div > 0 or splt not in (0.0, None):
                rows[j]["_outlier_flag"] = "CORPORATE_ACTION"
                log("OUTLIER_CORPORATE_ACTION", "—", stock, rows[j]["_date_parsed"],
                    f"Daily return={daily_return:.1%}, Dividends={div}, Splits={splt}",
                    "RETAINED_corporate_action_explains_move")
            else:
                rows[j]["_outlier_flag"] = "EXTREME_RETURN"
                log("EXTREME_RETURN_OUTLIER", "—", stock, rows[j]["_date_parsed"],
                    f"Daily return={daily_return:.1%} (prev_close={prev_close:.4f}, curr_close={curr_close:.4f})",
                    "FLAGGED_analyst_review_required_retained")
        else:
            rows[j]["_outlier_flag"] = ""
    if rows:
        rows[0]["_daily_return"] = None
        rows[0]["_outlier_flag"] = ""

# Flatten back to single list (sorted by stock then date)
valid_vol_sorted = []
for stock in sorted(stock_rows.keys()):
    valid_vol_sorted.extend(stock_rows[stock])

print(f"    Extreme return outliers flagged (see log for details).")

# Count for report
n_extreme = sum(1 for r in valid_vol_sorted if r.get("_outlier_flag","") == "EXTREME_RETURN")
n_corp    = sum(1 for r in valid_vol_sorted if r.get("_outlier_flag","") == "CORPORATE_ACTION")
print(f"    Extreme return flags: {n_extreme}, Corporate action flags: {n_corp}")

# ---------------------------------------------------------------------------
# 14. WRITE CLEANED CSV
# ---------------------------------------------------------------------------
print("[12] Writing cleaned_stock_dataset.csv...")

output_cols = ["Date", "Stock", "Open", "High", "Low", "Close", "Volume",
               "Dividends", "Stock Splits", "is_holiday_marker", "outlier_flag"]

with open(CLEANED_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(output_cols)
    for row in valid_vol_sorted:
        writer.writerow([
            row["_date_parsed"],
            row["Stock"].strip(),
            f"{row['Open_num']:.6f}",
            f"{row['High_num']:.6f}",
            f"{row['Low_num']:.6f}",
            f"{row['Close_num']:.6f}",
            row["Volume_num"],
            f"{row.get('Dividends_num', 0.0) or 0.0:.6f}",
            f"{row.get('Stock Splits_num', 0.0) or 0.0:.6f}",
            "YES" if row.get("_is_flat_zero_vol") else "NO",
            row.get("_outlier_flag", ""),
        ])

total_cleaned = len(valid_vol_sorted)
print(f"    Written {total_cleaned:,} rows to {CLEANED_FILE}")

# ---------------------------------------------------------------------------
# 15. WRITE CLEANING LOG CSV
# ---------------------------------------------------------------------------
print("[13] Writing cleaning_log.csv...")

log_cols = ["row_index_original", "stock", "date", "issue_type", "detail", "action"]
with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=log_cols)
    writer.writeheader()
    writer.writerows(log_entries)

print(f"    Written {len(log_entries):,} log entries to {LOG_FILE}")

# ---------------------------------------------------------------------------
# 16. AFTER-STATS (validation checks on cleaned data)
# ---------------------------------------------------------------------------
print("[14] Running post-cleaning validation checks...")

cleaned_rows = valid_vol_sorted

after_total         = len(cleaned_rows)
after_missing_date  = sum(1 for r in cleaned_rows if not r.get("_date_parsed",""))
after_missing_stock = sum(1 for r in cleaned_rows if not r.get("Stock","").strip())
after_neg_prices    = sum(1 for r in cleaned_rows
                          if any(r[c+"_num"] <= 0 for c in price_cols))
after_neg_vol       = sum(1 for r in cleaned_rows if r["Volume_num"] < 0)

after_ohlc_viol = 0
for row in cleaned_rows:
    o = row["Open_num"]; h = row["High_num"]; lo = row["Low_num"]; c = row["Close_num"]
    if h < lo - EPS or h < o - EPS or h < c - EPS or lo > o + EPS or lo > c + EPS:
        after_ohlc_viol += 1

after_dups_full = after_total - len({
    (r["_date_parsed"], r["Stock"].strip(),
     round(r["Open_num"],4), round(r["High_num"],4),
     round(r["Low_num"],4),  round(r["Close_num"],4))
    for r in cleaned_rows
})
after_dups_ds = after_total - len({
    (r["_date_parsed"], r["Stock"].strip()) for r in cleaned_rows
})

print(f"    After-cleaning stats:")
print(f"      Total rows           : {after_total:,}")
print(f"      Missing dates        : {after_missing_date}")
print(f"      Missing stocks       : {after_missing_stock}")
print(f"      Negative/zero prices : {after_neg_prices}")
print(f"      Negative volume      : {after_neg_vol}")
print(f"      OHLC violations      : {after_ohlc_viol}")
print(f"      Full duplicates      : {after_dups_full}")
print(f"      Date+Stock dups      : {after_dups_ds}")
print(f"      Holiday markers      : {flagged_flat}")
print(f"      Extreme return flags : {n_extreme}")

# Compute total removed
total_removed = total_raw - total_cleaned
print(f"\n    TOTAL rows removed: {total_removed:,} ({100*total_removed/total_raw:.2f}%)")
print(f"    TOTAL rows cleaned: {total_cleaned:,}")

# ---------------------------------------------------------------------------
# 17. BUILD XLSX REPORT (pure OpenXML via zipfile — no external libs)
# ---------------------------------------------------------------------------
print("[15] Building data_cleaning_report.xlsx...")

def esc(s):
    """Escape XML special chars."""
    return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"','&quot;')

# shared strings
shared = []
shared_index = {}

def si(val):
    s = str(val)
    if s not in shared_index:
        shared_index[s] = len(shared)
        shared.append(s)
    return shared_index[s]

# helper: build a cell reference
def cellref(col_idx, row_idx):
    # col_idx is 0-based
    letters = ""
    n = col_idx + 1
    while n > 0:
        n, r = divmod(n - 1, 26)
        letters = chr(65 + r) + letters
    return f"{letters}{row_idx}"

def make_row(row_idx, cells):
    """
    cells: list of (value, style_id)
    style_id: 0=default, 1=header, 2=good, 3=warn, 4=bad
    """
    parts = []
    for ci, (val, sid) in enumerate(cells):
        ref = cellref(ci, row_idx)
        if isinstance(val, (int, float)):
            parts.append(f'<c r="{ref}" s="{sid}" t="n"><v>{val}</v></c>')
        else:
            parts.append(f'<c r="{ref}" s="{sid}" t="s"><v>{si(val)}</v></c>')
    return f'<row r="{row_idx}">' + "".join(parts) + "</row>"

def build_summary_sheet():
    """Sheet 1: Before vs After summary."""
    rows_xml = []
    r = 1

    # Title
    rows_xml.append(make_row(r, [("Historical Equity Analytics — Data Quality Report", 1)])); r+=1
    rows_xml.append(make_row(r, [(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 0)])); r+=1
    rows_xml.append(make_row(r, [("", 0)])); r+=1

    # Header
    rows_xml.append(make_row(r, [
        ("Metric", 1), ("Before Cleaning", 1), ("After Cleaning", 1), ("Status", 1)
    ])); r+=1

    def status(val, threshold=0):
        return "✓ PASS" if val <= threshold else "✗ FAIL"

    data = [
        ("Total Rows",             total_raw,                       total_cleaned,     "INFO"),
        ("Full Duplicate Rows",    before_full_dups,                after_dups_full,   status(after_dups_full)),
        ("Date+Stock Duplicates",  before_full_dups,                after_dups_ds,     status(after_dups_ds)),
        ("Missing Date Values",    before_missing.get("Date",0),    after_missing_date,status(after_missing_date)),
        ("Missing Stock Values",   before_missing.get("Stock",0),   after_missing_stock,status(after_missing_stock)),
        ("Non-numeric Open",       before_non_numeric.get("Open",0),0,                 status(0)),
        ("Non-numeric High",       before_non_numeric.get("High",0),0,                 status(0)),
        ("Non-numeric Low",        before_non_numeric.get("Low",0), 0,                 status(0)),
        ("Non-numeric Close",      before_non_numeric.get("Close",0),0,                status(0)),
        ("Non-numeric Volume",     before_non_numeric.get("Volume",0),0,               status(0)),
        ("Neg/Zero Price Rows",    "unknown",                        after_neg_prices,  status(after_neg_prices)),
        ("Negative Volume Rows",   "unknown",                        after_neg_vol,     status(after_neg_vol)),
        ("OHLC Violations",        "unknown",                        after_ohlc_viol,   status(after_ohlc_viol)),
        ("Holiday Markers (kept)", "—",                              flagged_flat,      "INFO"),
        ("Extreme Return Flags",   "—",                              n_extreme,         "REVIEW" if n_extreme>0 else "✓ PASS"),
        ("Corporate Action Flags", "—",                              n_corp,            "INFO"),
        ("Total Rows Removed",     total_removed,                    "—",               "INFO"),
        ("Total Log Entries",      len(log_entries),                  "—",              "INFO"),
    ]

    for metric, bef, aft, st in data:
        sid = 2 if "PASS" in str(st) else (3 if "INFO" in str(st) or "REVIEW" in str(st) else 4)
        rows_xml.append(make_row(r, [(metric,0),(str(bef),0),(str(aft),0),(st,sid)])); r+=1

    return "\n".join(rows_xml)

def build_log_sheet():
    """Sheet 2: Cleaning log summary by issue type."""
    counter = collections.Counter(e["issue_type"] for e in log_entries)
    rows_xml = []
    r = 1
    rows_xml.append(make_row(r, [("Issue Type", 1), ("Count", 1), ("Description", 1)])); r+=1

    descriptions = {
        "INVALID_DATE":            "Date string could not be parsed",
        "CAST_ERROR":              "Non-numeric value in price/volume column",
        "MISSING_STOCK":           "Stock ticker is empty",
        "FULL_DUPLICATE":          "Exact duplicate row removed",
        "DATE_STOCK_DUPLICATE":    "Duplicate Date+Stock key (kept first occurrence)",
        "INVALID_PRICE":           "Open/High/Low/Close <= 0",
        "NEGATIVE_VOLUME":         "Volume < 0",
        "FLAT_ZERO_VOLUME":        "Open=High=Low=Close with Volume=0 (holiday marker, retained)",
        "OHLC_VIOLATION":          "OHLC constraint violated, corrected by expansion",
        "EXTREME_RETURN_OUTLIER":  "Single-day return > 50%, no corporate action — flagged for review",
        "OUTLIER_CORPORATE_ACTION":"Single-day return > 50%, explained by corporate action",
    }

    for issue_type, count in sorted(counter.items()):
        desc = descriptions.get(issue_type, "")
        rows_xml.append(make_row(r, [(issue_type,0),(count,0),(desc,0)])); r+=1

    return "\n".join(rows_xml)

summary_rows = build_summary_sheet()
log_rows     = build_log_sheet()

# Build shared strings XML
ss_items = "".join(f"<si><t>{esc(s)}</t></si>" for s in shared)
ss_xml = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{len(shared)}" uniqueCount="{len(shared)}">{ss_items}</sst>'

# Styles XML
styles_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="3">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="12"/><color rgb="FF1F5B9C"/><name val="Calibri"/></font>
  </fonts>
  <fills count="6">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF4472C4"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF70AD47"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFFD966"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFF7676"/></patternFill></fill>
  </fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="5">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"><alignment horizontal="center"/></xf>
    <xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="0" fontId="0" fillId="4" borderId="0" xfId="0" applyFill="1"/>
    <xf numFmtId="0" fontId="1" fillId="5" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
  </cellXfs>
</styleSheet>'''

def sheet_xml(sheet_data_rows):
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheetData>
{sheet_data_rows}
  </sheetData>
</worksheet>'''

workbook_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Quality Report" sheetId="1" r:id="rId1"/>
    <sheet name="Issue Summary" sheetId="2" r:id="rId2"/>
  </sheets>
</workbook>'''

workbook_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>
  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>'''

content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml"  ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml"           ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml"  ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/worksheets/sheet2.xml"  ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/sharedStrings.xml"      ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>
  <Override PartName="/xl/styles.xml"             ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>'''

package_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>'''

with zipfile.ZipFile(REPORT_FILE, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml",         content_types)
    zf.writestr("_rels/.rels",                 package_rels)
    zf.writestr("xl/workbook.xml",             workbook_xml)
    zf.writestr("xl/_rels/workbook.xml.rels",  workbook_rels)
    zf.writestr("xl/sharedStrings.xml",        ss_xml)
    zf.writestr("xl/styles.xml",               styles_xml)
    zf.writestr("xl/worksheets/sheet1.xml",    sheet_xml(summary_rows))
    zf.writestr("xl/worksheets/sheet2.xml",    sheet_xml(log_rows))

print(f"    Written {REPORT_FILE}")

# ---------------------------------------------------------------------------
# 18. FINAL SUMMARY PRINTOUT
# ---------------------------------------------------------------------------
print()
print("=" * 65)
print("  CLEANING COMPLETE — FINAL SUMMARY")
print("=" * 65)
print(f"  Input file            : {INPUT_FILE}")
print(f"  Raw rows              : {total_raw:,}")
print(f"  Cleaned rows          : {total_cleaned:,}")
print(f"  Total rows removed    : {total_removed:,} ({100*total_removed/total_raw:.2f}%)")
print()
print("  Issues detected & addressed:")
print(f"    Critical parse/cast errors removed : {removed_critical}")
print(f"    Full duplicate rows removed        : {removed_full_dup}")
print(f"    Date+Stock duplicates removed      : {removed_ds_dup}")
print(f"    Negative/zero price rows removed   : {removed_neg_price}")
print(f"    Negative volume rows removed       : {removed_neg_vol}")
print(f"    OHLC violations corrected          : {ohlc_violations}")
print(f"    Holiday markers flagged (retained) : {flagged_flat}")
print(f"    Extreme return outliers flagged    : {n_extreme}")
print(f"    Corporate action moves flagged     : {n_corp}")
print()
print("  Post-cleaning validation:")
print(f"    Missing dates        : {after_missing_date}  {'✓' if after_missing_date==0 else '✗'}")
print(f"    Missing stocks       : {after_missing_stock}  {'✓' if after_missing_stock==0 else '✗'}")
print(f"    Neg/zero prices      : {after_neg_prices}  {'✓' if after_neg_prices==0 else '✗'}")
print(f"    Negative volume      : {after_neg_vol}  {'✓' if after_neg_vol==0 else '✗'}")
print(f"    OHLC violations      : {after_ohlc_viol}  {'✓' if after_ohlc_viol==0 else '✗'}")
print(f"    Full duplicates      : {after_dups_full}  {'✓' if after_dups_full==0 else '✗'}")
print(f"    Date+Stock dups      : {after_dups_ds}  {'✓' if after_dups_ds==0 else '✗'}")
print()
print("  Output files:")
print(f"    {CLEANED_FILE}")
print(f"    {LOG_FILE}")
print(f"    {REPORT_FILE}")
print()
if (after_missing_date + after_missing_stock + after_neg_prices +
    after_neg_vol + after_ohlc_viol + after_dups_full + after_dups_ds) == 0:
    print("  ✓ Dataset is READY FOR EDA.")
    if n_extreme > 0:
        print(f"  ⚠  {n_extreme} extreme return rows are retained but flagged —")
        print("     review 'outlier_flag' column before modelling.")
else:
    print("  ✗ Remaining issues detected — review validation results above.")
print("=" * 65)
