"""The Photos view's data: every photo, the phone's and the Sony's shots (vision D-024), in time order, with when and where it was taken, its labels
and its story.

  GET /api/photos    {"photos": [{file, name, camera (phone or sony), raw (a Sony raw with no JPG),
                     preview, thumb, when, taken, town, country, labels, story}], "tags": the tag list, "groups", "colours", "story_words",
                     "colour_names": what each colour means to the author (settings photos.colour_names)}

preview and thumb are URLs naming the image's version, so the browser keeps them for good. when
is {utc, local, offset} where make locate placed the photo; taken, the camera's own local time,
for the photos outside the trip. labels is {rating, colours, tags}; story the text or null.
The labels are saved through /api/change (table photo_labels), the stories as text operations.
"""
import re
from datetime import datetime, timezone
from urllib.parse import quote

from common.previews import camera, photo_files, preview_path, thumb_path
from common.tables import read_rows
from common.xmp import COLOURS
from repo import BASE_DIR, INDEX, LOCATED, PHOTO_STORIES, PHOTOS, SONY_JPG, SONY_RAW
from settings import settings
from shared import cached, when
from store import rows, split


def iso(text):
    """A camera time as YYYY-MM-DDTHH:MM, from the phone index's 2025:07:19 16:46:01 or the Sony's ISO."""
    text = (text or "").strip()
    if re.match(r"\d{4}:\d{2}:\d{2}", text):
        text = text[:10].replace(":", "-") + "T" + text[11:]
    return text[:16]


def base():
    """The photos and what doesn't change while you label them, read again when the outputs do."""
    located = {r["file"]: r for name in ("photos", "sony") for r in read_rows(LOCATED / f"{name}.csv")}
    taken = {r["file"]: r["taken"] for name in ("photos", "sony") for r in read_rows(INDEX / f"{name}.csv")}
    out = []
    for f in photo_files():
        loc = located.get(f)
        w = None
        if loc and loc["utc"]:
            utc = datetime.strptime(loc["utc"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
            lat, lon = (float(loc["lat"]), float(loc["lon"])) if loc["lat"] else (None, None)
            w = when(utc, lat, lon)
        name, st = f.rsplit("/", 1)[1], (BASE_DIR / f).stat()
        out.append({"file": f, "name": name, "camera": camera(f), "raw": f.lower().endswith(".arw"), "when": w, "taken": iso(taken.get(f)),
                    "town": loc["town"] if loc else "", "country": loc["country"] if loc else "",
                    "preview": f"/api/preview?f={quote(f)}&v={preview_path(f, st).stem[:16]}",
                    "thumb": f"/api/thumb?f={quote(f)}&v={thumb_path(f, st).stem[:16]}"})
    out.sort(key=lambda p: (p["when"]["utc"] if p["when"] else p["taken"] or "9999", p["name"]))
    return out


def stories(photos):
    """Each photo's story, by its file: a story is named by the photo's file name."""
    if not PHOTO_STORIES.is_dir():
        return {}
    by_name = {p["name"]: p["file"] for p in photos}
    return {by_name[p.stem]: p.read_text(encoding="utf-8").strip() for p in PHOTO_STORIES.glob("*.md") if p.stem in by_name}


def listing():
    photos = cached([LOCATED / "photos.csv", LOCATED / "sony.csv", INDEX / "photos.csv", INDEX / "sony.csv",
                     PHOTOS, SONY_JPG, SONY_RAW], base)
    labels = {r["file"]: {"rating": int(r["rating"] or 0), "colours": split(r["colours"]), "tags": split(r["tags"])}
              for r in rows("photo_labels")}
    texts, blank = stories(photos), {"rating": 0, "colours": [], "tags": []}
    return {"photos": [{**p, "labels": labels.get(p["file"], blank), "story": texts.get(p["file"])} for p in photos],
            "tags": rows("tags"), "groups": settings.tags.groups, "colours": COLOURS,
            "story_words": settings.photos.story_words, "colour_names": settings.photos.colour_names}


def handle(method, rest, query, body):
    if method == "GET" and not rest:
        return listing()
    return None
