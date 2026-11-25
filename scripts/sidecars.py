#!/usr/bin/env python3
"""The darktable sidecars whose labels differ from yours, ready for you to copy beside the photos.

Usage: sidecars.py

For each photo directly in clean/photos whose rating, colour labels or tags in
manual/photo_labels.csv (a photo with no row has none) differ from those in its sidecar there,
writes processing/sidecars/<photo>.xmp: that sidecar with your labels in place of its own, the rest
(darktable's edit history) as it was, or darktable's empty sidecar for a photo that has none. The
directory is rebuilt each run, so it holds only what's still to copy.

It writes nothing outside the repo (vision D-019). processing/sidecars/copy.sh copies each sidecar
to where darktable looks for it, the photos' own directory (raw/photos's source in mounts.toml),
under the photo's original name: read it, close darktable, and run it with `sh`. darktable then
reads them at its next start if "look for updated XMP files on startup" is on (preferences >
storage), or with "selected images > history stack > load sidecar file". Once copied, make
clean-data and this again find nothing to do.
"""
import shlex
import shutil
import tomllib
from collections import Counter

from common.previews import photo_files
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


def photos_dir():
    with (BASE_DIR / "mounts.toml").open("rb") as f:
        return tomllib.load(f).get("mounts", {}).get("raw/photos")


def main():
    want, sources, target = wanted(), raw_names(), photos_dir()
    blank = {"rating": 0, "colours": [], "tags": []}
    tmp = PROCESSING / ".tmp.sidecars"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    copies, changed = [], Counter()
    for photo in photo_files():
        side = BASE_DIR / f"{photo}.xmp"
        name = (BASE_DIR / photo).name
        text = side.read_text(encoding="utf-8") if side.exists() else empty(sources.get(photo, photo).rsplit("/", 1)[-1])
        have, new = labels(text), want.get(photo, blank)
        if have == new:
            continue
        for k in new:
            changed[k] += have[k] != new[k]
        out = tmp / f"{name}.xmp"
        write_text(out, with_labels(text, new))
        raw = sources.get(photo, f"raw/photos/{name}").removeprefix("raw/photos/")
        copies.append((f"processing/sidecars/{out.name}", f"{target}/{raw}.xmp" if target else None))
    if copies and not target:
        raise SystemExit("sidecars: mounts.toml has no raw/photos: where the photos are is unknown")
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
