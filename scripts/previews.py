#!/usr/bin/env python3
"""The previews the review app's Photos view shows, made ahead so stepping through photos never waits.

Usage: previews.py

For each photo directly in clean/photos (videos left out), a JPEG photos.preview_px on its long
side in processing/previews/ and the app's 400 px thumbnail in processing/thumbs/, named as the
server names them (scripts/common/previews.py). Photos whose images are there are skipped, so it
can be stopped and run again. photos.workers photos are made at once.
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from common.previews import ensure, photo_files
from settings import settings


def one(path):
    try:
        return path, ensure(path), None
    except OSError as e:
        return path, 0, str(e)


def main():
    files = photo_files()
    start, made, failed = time.time(), 0, []
    with ProcessPoolExecutor(settings.photos.workers) as pool:
        jobs = [pool.submit(one, f) for f in files]
        for n, job in enumerate(as_completed(jobs), 1):
            path, count, error = job.result()
            made += bool(count)
            if error:
                failed.append(f"{path}: {error}")
            if n % 250 == 0 or n == len(files):
                rate = made / max(time.time() - start, 1e-9)
                left = (len(files) - n) / rate / 60 if made and rate else 0
                print(f"previews: {n}/{len(files)}, {made} made" + (f", about {left:.0f} min left" if made else ""),
                      flush=True)
    for line in failed:
        print(f"previews: can't read {line}", file=sys.stderr)
    print(f"previews: {len(files)} photos, {made} made, {len(failed)} unreadable")


if __name__ == "__main__":
    main()
