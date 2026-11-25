"""When each of the Sony camera's photos (JPG and raw) was taken, from one exiftool call.

The Sony has no GPS. taken is its DateTimeOriginal, the local time; utc its SonyDateTime2, which
it keeps in UTC (both corrected by the author before: vision D-024). make locate places them from
utc, into located/sony.csv.
"""
import csv
import io
import subprocess
from pathlib import Path

PATTERNS = ["sony_jpg/*.jpg", "sony_raw/*.arw"]
COLUMNS = ["taken", "utc", "orientation"]
TAGS = {"taken": "DateTimeOriginal", "utc": "SonyDateTime2", "orientation": "Orientation"}


def exif_time(text):
    """2025:08:10 10:11:34 -> 2025-08-10T10:11:34, or "" """
    text = (text or "").strip()[:19]
    return f"{text[:10].replace(':', '-')}T{text[11:]}" if len(text) == 19 else ""


def rows(paths):
    # File names on stdin (-@ -), as thousands of them would overflow the command line
    out = subprocess.run(["exiftool", "-@", "-", "-n", "-csv", "-q", "-q", *(f"-{t}" for t in TAGS.values())],
                         input="\n".join(map(str, paths)), capture_output=True, text=True, check=True).stdout
    found = {}
    for r in csv.DictReader(io.StringIO(out)):
        found[Path(r["SourceFile"])] = {"taken": exif_time(r.get("DateTimeOriginal")),
                                        "utc": exif_time(r.get("SonyDateTime2")),
                                        "orientation": r.get("Orientation", "")}
    return found
