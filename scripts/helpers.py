#!/usr/bin/env python3
"""The helpers' photos and stories, one directory per helper, ready to post.

Usage: helpers.py

A helper's photo is one with the yellow colour label in manual/photo_labels.csv (photos.colour_names:
helper), not rejected. They're grouped by when they were taken (processing/located/photos.csv and
sony.csv, in UTC): a photo within helpers.cluster_minutes of its group's first photo joins it, so the
two or three shots of one helper are one post. Each group is a directory in data/out/helpers/, named
<local date>_<local time>_<town>, holding:

  the photos   copied under their own names; a Sony raw with no JPG as its embedded preview
               (make previews), <stem>.jpg
  story.md     the photos' stories from manual/photo_stories/, in time order (none if none has one)
  .posted      yours: there only once you've posted the helper online (touch it). The date it was
               created is the date posted. make helpers never makes, changes or deletes one

data/out/helpers/index.csv lists each directory: its local date and time, town, country, photos,
the best rating, their tags, the story's words, characters and paragraphs, and the date posted
(local): the earlier of .posted's creation and modification times, so `touch -d <date> .posted`
can set it back where the creation time is wrong (after a fresh git checkout, which makes it anew).

Rerunning is cheap: a photo already copied unchanged is skipped. A group whose name changes (a
helper photo labelled earlier in it, a town corrected) takes the .posted of the old directory that
held any of its photos, found through the last index.csv. A directory no longer made is removed,
unless it holds a .posted that wasn't carried over: that one is kept, and reported. Moving a .posted
keeps its times.
"""
import re
import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from common.photos import read as read_photo_index
from common.previews import RAWS, ensure, preview_path
from common.tables import read_rows, write_rows, write_text
from common.times import exif_time, parse
from repo import BASE_DIR, HELPERS_OUT, INDEX, LOCATED, PHOTO_LABELS_CSV, PHOTO_STORIES
from settings import settings

INDEX_CSV = HELPERS_OUT / "index.csv"
FIELDS = ["dir", "local_date", "local_time", "town", "country", "photos", "files", "rating", "tags",
          "story_words", "story_chars", "story_paragraphs", "posted"]
POSTED = ".posted"


def helper_photos():
    """{file: label row} of the helper photos that aren't rejected."""
    return {r["file"]: r for r in read_rows(PHOTO_LABELS_CSV)
            if "yellow" in r["colours"].split(";") and r["rating"] != "-1"}


def placed(files):
    """[(utc, located row)] of files, in time order, from make locate. Reports the ones it lacks."""
    located = {r["file"]: r for name in ("photos.csv", "sony.csv") for r in read_rows(LOCATED / name)}
    rows, missing = [], []
    for f in files:
        r = located.get(f)
        if r and r["utc"]:
            rows.append((parse(r["utc"]), r))
        else:
            missing.append(f)
    if missing:
        print(f"{len(missing)} helper photos aren't placed by make locate, left out: {', '.join(missing)}")
    return sorted(rows, key=lambda x: (x[0], x[1]["file"]))


def clusters(rows):
    """rows grouped: each within helpers.cluster_minutes of its group's first."""
    span = timedelta(minutes=settings.helpers.cluster_minutes)
    groups = []
    for utc, r in rows:
        if groups and utc - groups[-1][0][0] <= span:
            groups[-1].append((utc, r))
        else:
            groups.append([(utc, r)])
    return groups


def local_times():
    """{file: camera (local) time}: the phone's photos from make index, the Sony's from make locate."""
    times = {r["file"]: exif_time(r["taken"]) for r in read_photo_index()}
    # The Sony's from make locate, which has corrected its clock (manual/sony_clock.csv)
    times |= {r["file"]: datetime.fromisoformat(r["camera_local"]) for r in read_rows(LOCATED / "sony.csv") if r["camera_local"]}
    return {f: t for f, t in times.items() if t}


def dir_name(first, local):
    """<local date>_<HHMM>_<town>, safe for make: the first photo's local time (its UTC if unknown)."""
    t = local.get(first["file"])
    stamp = t.strftime("%Y-%m-%d_%H%M") if t else parse(first["utc"]).strftime("%Y-%m-%d_%H%MZ")
    town = re.sub(r"[^\w-]+", "_", first["town"]).strip("_") or "unknown"
    return f"{stamp}_{town}"


def source(file):
    """(path to copy, name to give it): the file itself, or a Sony raw's preview as <stem>.jpg."""
    if Path(file).suffix.lower() in RAWS:
        ensure(file)
        return preview_path(file), Path(file).stem + ".jpg"
    return BASE_DIR / file, Path(file).name


def copy(src, dst):
    """Copy src to dst unless it's there already, the same size and time. Returns whether it copied."""
    st = src.stat()
    if dst.exists() and (d := dst.stat()).st_size == st.st_size and int(d.st_mtime) == int(st.st_mtime):
        return False
    tmp = dst.with_name(f".{dst.name}.tmp")
    shutil.copy2(src, tmp)
    tmp.replace(dst)
    return True


def story(files):
    """The photos' stories, in their order, one paragraph block each."""
    texts = [(PHOTO_STORIES / f"{Path(f).name}.md") for f in files]
    return "\n\n".join(t.read_text(encoding="utf-8").strip() for t in texts if t.is_file()).strip()


def posted_date(d):
    """The local date d's .posted was created (or modified, if earlier), or "" if there's none."""
    p = d / POSTED
    if not p.is_file():
        return ""
    out = subprocess.run(["stat", "-c", "%W", p], capture_output=True, text=True).stdout.strip()
    times = [p.stat().st_mtime] + ([int(out)] if out.isdigit() and out != "0" else [])  # %W: 0 if unknown
    return datetime.fromtimestamp(min(times)).date().isoformat()


def carry_posted(name, files, old_dirs):
    """Give the new directory name the .posted of an old directory that held any of files."""
    target = HELPERS_OUT / name / POSTED
    if target.exists():
        return
    for old in sorted({o for f in files for o in old_dirs.get(f, [])}):
        src = HELPERS_OUT / old / POSTED
        if old != name and src.is_file():
            src.replace(target)
            print(f"  {old}/.posted -> {name}/.posted")
            return


def main():
    labels = helper_photos()
    groups = clusters(placed(labels))
    local = local_times()
    HELPERS_OUT.mkdir(parents=True, exist_ok=True)

    old_dirs = {}  # file -> the directories that held it, from the last index
    for r in read_rows(INDEX_CSV):
        for f in r["files"].split(";"):
            old_dirs.setdefault(f, []).append(r["dir"])

    rows, made, copied = [], set(), 0
    for group in groups:
        files = [r["file"] for _, r in group]
        first = group[0][1]
        name = dir_name(first, local)
        if name in made:  # two groups starting in the same minute in the same town
            name += f"_{Path(first['file']).stem}"
        made.add(name)
        d = HELPERS_OUT / name
        d.mkdir(exist_ok=True)
        carry_posted(name, files, old_dirs)

        keep = {POSTED}
        for f in files:
            src, out = source(f)
            copied += copy(src, d / out)
            keep.add(out)
        text = story(files)
        if text:
            if not (d / "story.md").is_file() or (d / "story.md").read_text(encoding="utf-8") != text + "\n":
                write_text(d / "story.md", text + "\n")
            keep.add("story.md")
        for p in d.iterdir():
            if p.name not in keep:
                p.unlink()

        t = local.get(first["file"])
        ratings = [int(labels[f]["rating"]) for f in files if labels[f]["rating"]]
        tags = sorted({t for f in files for t in labels[f]["tags"].split(";") if t})
        rows.append({"dir": name, "local_date": first["local_date"], "local_time": t.strftime("%H:%M") if t else "",
                     "town": first["town"], "country": first["country"], "photos": len(files),
                     "files": ";".join(files), "rating": max(ratings) if ratings else "", "tags": ";".join(tags),
                     "story_words": len(text.split()), "story_chars": len(text),
                     "story_paragraphs": len([p for p in text.split("\n\n") if p.strip()]),
                     "posted": posted_date(d)})

    kept = []
    for d in sorted(p for p in HELPERS_OUT.iterdir() if p.is_dir() and p.name not in made):
        if posted_date(d):
            kept.append(d.name)
        else:
            shutil.rmtree(d)
    write_rows(INDEX_CSV, FIELDS, rows)

    sizes = {}
    for r in rows:
        sizes[r["photos"]] = sizes.get(r["photos"], 0) + 1
    with_story = [r for r in rows if r["story_words"]]
    posted = [r for r in rows if r["posted"]]
    print(f"{len(labels)} helper photos in {len(rows)} directories in {HELPERS_OUT.relative_to(BASE_DIR)}/ "
          f"({', '.join(f'{n} of {k} photo' + ('s' if k > 1 else '') for k, n in sorted(sizes.items()))}); "
          f"{copied} copied")
    words = sorted(r["story_words"] for r in with_story)
    print(f"{len(with_story)} with a story" + (f": {words[0]} to {words[-1]} words, {words[len(words) // 2]} the median"
                                                if words else ""))
    print(f"{len(posted)} posted, {len(rows) - len(posted)} to post")
    for name in kept:
        print(f"  kept {name}: no longer made, but it has a .posted")
    print(f"index: {INDEX_CSV.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
