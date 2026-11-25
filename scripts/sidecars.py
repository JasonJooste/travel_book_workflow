#!/usr/bin/env python3
"""The darktable sidecars whose labels differ from yours, ready for you to copy beside the photos.

Usage: sidecars.py

For each photo the Photos view lists whose rating, colour labels or tags in manual/photo_labels.csv
(a photo with no row has none) differ from those in its sidecar in clean/, writes, for each of its
files, processing/sidecars/<folder>/<file>.xmp (folder photos, sony_jpg or sony_raw): a Sony shot's
labels go to both its JPG's and its raw's sidecar (vision D-024). Each is that file's sidecar with
your labels in place of its own, the rest (darktable's edit history) as it was, or darktable's empty
sidecar where there is none. The directory is rebuilt each run, so it holds only what's still to copy.

It writes nothing outside the repo (vision D-019). processing/sidecars/copy.sh copies each sidecar
to where darktable looks for it, beside its file in its mount's source directory (mounts.toml),
under the file's original name: read it, close darktable, and run it with `sh`. darktable then
reads them at its next start if "look for updated XMP files on startup" is on (preferences >
storage), or with "selected images > history stack > load sidecar file". Once copied, make
clean-data and this again find nothing to do.
"""
import shlex
import shutil
import tomllib
from collections import Counter

from common.previews import photo_files, shot_files
from common.tables import read_rows, write_text
from common.xmp import empty, labels, with_labels
from repo import BASE_DIR, CLEAN, PHOTO_LABELS_CSV, PROCESSING, SIDECARS


def wanted():
    """Your labels by photo: {rating, colours, tags}."""
    return {r["file"]: {"rating": int(r["rating"] or 0), "colours": [c for c in r["colours"].split(";") if c],
                        "tags": sorted(t for t in r["tags"].split(";") if t)} for r in read_rows(PHOTO_LABELS_CSV)}


def raw_names():
    """Each clean/ file's raw path, from clean/.sources.csv."""
    return {r["file"]: r["source"] for r in read_rows(CLEAN / ".sources.csv")}


def mounts():
    """Each raw/ mount point's source directory, from mounts.toml."""
    with (BASE_DIR / "mounts.toml").open("rb") as f:
        return tomllib.load(f).get("mounts", {})


def destination(raw, sources):
    """Where a raw/ file's sidecar goes: beside it, in its mount's source directory, or None."""
    point = next((p for p in sources if raw.startswith(p + "/")), None)
    return f"{sources[point]}/{raw[len(point) + 1:]}.xmp" if point else None


def main():
    want, sources, where = wanted(), raw_names(), mounts()
    blank = {"rating": 0, "colours": [], "tags": []}
    tmp = PROCESSING / ".tmp.sidecars"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    copies, changed, lost = [], Counter(), []
    for photo in photo_files():
        new = want.get(photo, blank)
        for file in shot_files(photo):  # a Sony shot's JPG and raw share its labels (vision D-024)
            side = BASE_DIR / f"{file}.xmp"
            raw = sources.get(file, "raw/" + file.removeprefix("clean/"))
            text = side.read_text(encoding="utf-8") if side.exists() else empty(raw.rsplit("/", 1)[-1])
            have = labels(text)
            if have == new:
                continue
            for k in new:
                changed[k] += have[k] != new[k]
            folder, name = file.removeprefix("clean/").rsplit("/", 1)
            out = tmp / folder / f"{name}.xmp"
            write_text(out, with_labels(text, new))
            if dst := destination(raw, where):
                copies.append((f"processing/sidecars/{folder}/{out.name}", dst))
            else:
                lost.append(file)
    if lost:
        raise SystemExit(f"sidecars: mounts.toml says nothing of where {lost[0]} (and {len(lost) - 1} more) comes from")
    script = ["#!/bin/sh", "# Copies each sidecar beside its photo, for darktable. Close darktable first.",
              "set -e", 'cd "$(dirname "$0")/../.."']
    script += [f"cp -- {shlex.quote(src)} {shlex.quote(dst)}" for src, dst in copies]
    write_text(tmp / "copy.sh", "\n".join(script) + "\n")
    shutil.rmtree(SIDECARS, ignore_errors=True)
    tmp.rename(SIDECARS)
    print(f"sidecars: {len(copies)} to copy ({changed['rating']} ratings, {changed['colours']} colour labels, "
          f"{changed['tags']} tag sets changed)")
    if copies:
        print(f"sidecars: close darktable, then: sh {SIDECARS.relative_to(BASE_DIR)}/copy.sh")


if __name__ == "__main__":
    main()
