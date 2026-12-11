"""The Sony camera's clock errors, from manual/sony_clock.csv.

The camera's clock was wrong for part of the trip, and the camera writes its time into every
file: make index records it as it is, and make locate corrects it here. Each row of the table
covers the shots from first to last (file names, DSC09000 to DSC09511) and has

  id      the row's number
  first, last   the shots it covers, by file name stem, compared by their number
  shift   seconds to add to SonyDateTime2 (UTC) to make it right
  local   how to get the local time: "shift" (add the same to DateTimeOriginal) or "zone" (from the
          corrected UTC and where the shot was, as for a phone photo without GPS: the camera's own
          local time follows no time zone worth keeping)
  note    why

A shot no row covers is as the camera wrote it.
"""
import re
from datetime import timedelta

from common.tables import read_rows
from repo import SONY_CLOCK_CSV


def number(name):
    """DSC09000.ARW -> 9000, or None."""
    m = re.search(r"(\d+)", name)
    return int(m.group(1)) if m else None


def read():
    """[(first, last, shift, local, id)] of the table, numbers as ints."""
    return [(number(r["first"]), number(r["last"]), timedelta(seconds=int(r["shift"])), r["local"], r["id"])
            for r in read_rows(SONY_CLOCK_CSV)]


def find(rows, name):
    """(shift, local, id) of the row covering the shot called name, or None."""
    n = number(name)
    for first, last, shift, local, id_ in rows:
        if n is not None and first <= n <= last:
            return shift, local, id_
    return None
