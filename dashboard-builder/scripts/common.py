"""Helpers shared by the dashboard-builder scripts: reading data, hashing, parsing text."""
from __future__ import annotations

import csv
import difflib
import hashlib
import io
import json
import re
import sys
import time
import warnings
from datetime import datetime
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"


def install_hint():
    """The exact command that installs the skill's packages into the Python that is running now."""
    return f'"{sys.executable}" -m pip install -r "{SKILL_DIR / "requirements.txt"}"'


try:
    import pandas as pd
    import plotly  # noqa: F401
except ImportError as e:   # a Python without the packages: say how to fix it instead of a traceback
    sys.exit(f"ERROR: the package {e.name!r} is missing in this Python. Install the skill's packages once:\n"
             f"  {install_hint()}")

warnings.filterwarnings("ignore", category=UserWarning)
PANDAS2 = int(pd.__version__.split(".")[0]) >= 2      # pandas 1.x lacks format="ISO8601" / "mixed"
TEXT_EXT = {".csv", ".tsv", ".txt"}
EXCEL_EXT = {".xlsx", ".xlsm", ".xls"}
ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")
BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
NUMBER = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")
CURRENCY = re.compile(r"(?i)^(bdt|tk\.?|taka|usd|us\$|৳|\$|€|£)\s*|\s*(bdt|tk\.?|taka|usd|৳|%)$")
MONTH_YEAR = ("%B %Y", "%b %Y", "%b-%Y", "%b-%y", "%m/%Y", "%Y%m")


def utf8_console():
    """Print Bangla and other non-ASCII text on any console (Windows defaults to cp1252)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


RUN_LOG = Path("work") / "run_log.jsonl"      # in the folder the agent works in
_notes, _errors = [], []


def fail(message, code=2):
    print(f"ERROR: {message}", file=sys.stderr)
    _errors.append(str(message))
    sys.exit(code)


def not_found(path, what="data file"):
    """'not found' message that suggests close file names, e.g. a typo such as Sep_2026 for Sep2026."""
    p = Path(path)
    folder = p.resolve().parent
    names = [f.name for f in folder.iterdir() if f.is_file()] if folder.is_dir() else []
    near = difflib.get_close_matches(p.name, names, n=3, cutoff=0.6)
    return f"{what} not found: {p}" + (f". Did you mean: {', '.join(near)}?" if near else
                                         f". Files in {folder}: {', '.join(names[:15]) or 'none'}")


def note(text):
    """Add a line (a failed check, a warning) to this script's entry in work/run_log.jsonl."""
    _notes.append(str(text))


def run_logged(main):
    """Run a script's main() and append what happened to work/run_log.jsonl, for report_run.py."""
    entry = {"time": datetime.now().isoformat(timespec="seconds"), "script": Path(sys.argv[0]).name,
             "args": sys.argv[1:], "python": sys.executable}
    start, code = time.time(), 0
    try:
        main()
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        raise
    except BaseException as e:
        code = 1
        _errors.append(f"{type(e).__name__}: {e}")
        raise
    finally:
        entry.update(ok=code == 0, seconds=round(time.time() - start, 1),
                     error=_errors[-1] if code and _errors else None, notes=_notes[:20])
        try:
            RUN_LOG.parent.mkdir(exist_ok=True)
            with open(RUN_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            pass


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def read_json(path, what="JSON file"):
    p = Path(path)
    if not p.is_file():
        fail(f"{what} not found: {p}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        fail(f"{what} {p} is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}")


def read_table(path, sheet=None, header=0):
    """Read CSV/TSV/TXT, Excel or Parquet. The file is opened read-only and never changed."""
    p = Path(path)
    if not p.is_file():
        fail(not_found(p))
    ext = p.suffix.lower()
    info = {"file": str(p.resolve()), "format": ext.lstrip(".") or "text"}
    if ext in EXCEL_EXT:
        try:
            xl = pd.ExcelFile(p)
        except ImportError:
            fail(f"reading {ext} files needs an extra package: python -m pip install "
                 + ("xlrd" if ext == ".xls" else "openpyxl"))
        name = sheet if sheet is not None else xl.sheet_names[0]
        if name not in xl.sheet_names:
            fail(f"sheet {name!r} not found. Sheets: {xl.sheet_names}")
        info.update(sheet=name, sheets=xl.sheet_names)
        return pd.read_excel(xl, name, header=header), info
    if ext == ".parquet":
        try:
            return pd.read_parquet(p), info
        except ImportError:
            fail("reading Parquet files needs pyarrow: python -m pip install pyarrow")
    if ext in TEXT_EXT or ext == "":
        raw = p.read_bytes()   # shortcut: whole file in memory; fine up to a few hundred MB
        for enc in ENCODINGS:
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        try:
            sep = csv.Sniffer().sniff(text[:65536], delimiters=",;\t|").delimiter
        except csv.Error:
            sep = "\t" if ext == ".tsv" else ","
        info.update(encoding=enc, separator=sep)
        return pd.read_csv(io.StringIO(text), sep=sep, header=header, low_memory=False), info
    fail(f"unsupported file type {ext!r}: use CSV, TSV, Excel (.xlsx) or Parquet")


def is_text(s):
    return pd.api.types.is_string_dtype(s) or pd.api.types.is_object_dtype(s)


def parse_numbers(s):
    """Text such as '1,234', '৳ 5,000', '12%', '(300)' or Bangla digits to numbers; others become NaN."""
    t = s.astype("string").str.strip().str.translate(BN_DIGITS)
    neg = t.str.fullmatch(r"\(.*\)").fillna(False).astype(bool)
    t = t.str.replace(r"^\((.*)\)$", r"\1", regex=True).str.replace(CURRENCY, "", regex=True)
    t = t.str.replace(r"[,\s ]", "", regex=True)
    ok = t.str.fullmatch(NUMBER.pattern).fillna(False).astype(bool)
    out = pd.to_numeric(t.where(ok).astype(object), errors="coerce").astype("float64")
    return out.where(~neg, -out)


def _dates(t, fmt=None, dayfirst=False):
    if fmt in ("ISO8601", "mixed") and not PANDAS2:
        fmt = None                                   # pandas 1.x: let it work out the format
    return pd.to_datetime(t.astype(object), errors="coerce", format=fmt, dayfirst=dayfirst)


def parse_dates(s, dayfirst=False):
    """Text dates to datetimes: ISO first, then month-year forms, then mixed formats."""
    t = s.astype("string").str.strip()
    # a date needs a 4-digit year or a d/m/y pattern; bare month names stay text
    datelike = t.str.contains(r"\d{4}|\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2}", regex=True).fillna(False).astype(bool)
    t = t.where(datelike)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        best = _dates(t, "ISO8601")
        if best.notna().mean() < 0.9:
            for fmt in MONTH_YEAR:
                d = _dates(t, fmt)
                if d.notna().sum() > best.notna().sum():
                    best = d
        if best.notna().mean() < 0.9:
            d = _dates(t, "mixed", dayfirst)
            if d.notna().sum() > best.notna().sum():
                best = d
    return best


def cellmap(df, fn):
    """Apply fn to every cell: DataFrame.map in pandas 2.1+, applymap before."""
    return df.map(fn) if hasattr(df, "map") else df.applymap(fn)


def kind_of(s):
    """What a column holds: empty, boolean, date, number, id, date_as_text, number_as_text, category or text."""
    v = s.dropna()
    if v.empty:
        return "empty"
    if pd.api.types.is_bool_dtype(s):
        return "boolean"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "date"
    if pd.api.types.is_numeric_dtype(s):
        if pd.api.types.is_integer_dtype(s) and re.search(r"(^|[_\s])(id|code)$|^id([_\s]|$)", str(s.name).lower()):
            return "id"
        return "number"
    sample = v.astype(str).head(2000)
    leading_zero = sample.str.fullmatch(r"0\d+").mean() > 0.1
    if not leading_zero and parse_numbers(sample).notna().mean() >= 0.9:
        return "number_as_text"
    if parse_dates(sample).notna().mean() >= 0.9:
        return "date_as_text"
    unique = v.nunique()
    if unique == len(v) and len(v) > 50:
        return "id"
    if unique <= max(30, 0.05 * len(v)):
        return "category"
    return "text"


def short(value, n=40):
    """One-line, shortened text for printing values that come from the data."""
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(value)).strip()
    return text if len(text) <= n else text[: n - 1] + "…"
