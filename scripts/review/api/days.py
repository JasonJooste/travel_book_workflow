"""The Days view's data: every day of the trip, with what the trip left from it, to search and scroll.

  GET  /api/days              one row per day that has anything: its date, the towns, the km, the stay, and
                              how many photos, events and entries; `text` is what the search looks through
  GET  /api/days/YYYY-MM-DD   that day as the Story view shows a story's days (story.gather_span)

Photos are the phone's and the Sony's (a raw with a same-name JPG counts once). Only read. A day is a local day, as in the Story view; the list's km are the legs' routed km on the day
each starts, so a few edge cases differ from the detail, which is worked out from the route itself.
"""
import re
from datetime import date
from pathlib import Path

from common.tables import read_rows as rows
from repo import ROUTE
from api import story
from store import Refused

MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def summaries():
    """The list, built from the outputs and read again when they change."""
    def load():
        days = {}

        def at(iso):
            if iso not in days:
                d = date.fromisoformat(iso)
                days[iso] = {"date": iso, "towns": {}, "km": 0.0, "stay": [], "photos": 0, "events": 0, "entries": 0,
                             "titles": [], "words": [],
                             "text": [iso, MONTHS[d.month], WEEKDAYS[d.weekday()], str(d.year)]}
            return days[iso]

        shots = story.index("photos") + story.index("sony")
        jpgs = {Path(r["file"]).stem for r in shots if r["file"].lower().endswith(".jpg") and "/sony_" in r["file"]}
        for r in shots:
            if r["file"].lower().endswith(".arw") and Path(r["file"]).stem in jpgs:
                continue
            d = at(r["local_date"])
            d["photos"] += 1
            if r["town"]:
                d["towns"][r["town"]] = d["towns"].get(r["town"], 0) + 1
                d["text"] += [r["town"], r["country"]]
        for r in story.index("events"):
            iso = r["date"] or r["entry_date"]
            if not iso:
                continue
            d = at(iso)
            d["events"] += 1
            d["titles"].append(r["title"])
            d["text"] += [r["title"], r["summary"], r["place"], r["people"].replace(";", " "),
                          r["tags"].replace(";", " ")]
        for name in ("audio", "written", "blog"):
            for r in story.index(name):
                if r["local_date"]:
                    d = at(r["local_date"])
                    d["entries"] += 1
                    d["text"] += [r["town"], r["file"].rsplit("/", 1)[-1]]
        off = story.offsets()
        for r in rows(ROUTE / "legs.csv"):
            iso = off.local(story.utc(r["start_utc"])).date().isoformat()
            d = at(iso)
            d["km"] += float(r["routed_km"] or 0)
            d["text"] += [r["from"], r["to"], r["mode"], r["mode_note"]]
        for s in story.stays():
            first, leaving = date.fromisoformat(s["first_night"]), date.fromisoformat(s["leaving"])
            for n in range((leaving - first).days):
                iso = date.fromordinal(first.toordinal() + n).isoformat()
                d = at(iso)
                d["stay"].append(s["town"])
                d["text"] += [s["town"], s.get("notes") or ""]
        out = []
        for iso in sorted(days):
            d = days[iso]
            towns = sorted(d["towns"], key=lambda t: -d["towns"][t])
            out.append({"date": iso, "towns": towns[:4], "km": round(d["km"], 1), "stay": d["stay"],
                        "photos": d["photos"], "events": d["events"], "entries": d["entries"],
                        "titles": d["titles"][:3],
                        "text": " ".join(x for x in d["text"] + towns if x)})
        return out
    return story.cached([story.LOCATED / "photos.csv", story.LOCATED / "sony.csv", story.EVENTS / "events.csv", ROUTE / "legs.csv",
                         story.STAYS, story.LOCATED / "audio.csv", story.LOCATED / "written.csv",
                         story.LOCATED / "blog.csv"], load)


def handle(method, parts, query, body):
    if method != "GET":
        return None
    if parts == []:
        return summaries()
    if len(parts) == 1 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", parts[0]):
        try:
            d = date.fromisoformat(parts[0])
        except ValueError:
            raise Refused(400, f"{parts[0]} isn't a date")
        return story.gather_span(d, d)
    return None
