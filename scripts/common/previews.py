"""The photos the Photos view shows, and their previews and thumbnails, made once.

The photos are the phone's (clean/photos) and the Sony camera's shots (vision D-024): each JPG in
clean/sony_jpg, and each raw in clean/sony_raw with no same-name JPG, shown from the preview
embedded in it. A shot's files are its JPG and its raw, which share its labels.

A preview or thumbnail is named by a hash of the photo's path, modification time, size and pixel
size, so a photo that changes gets a new one, and its URL can be cached by the browser for good.
make previews makes them all ahead (vision D-022); the review app makes a missing one as asked.
"""
import hashlib
import os
import threading

import io
import subprocess
from pathlib import Path

from repo import BASE_DIR, PHOTOS, PREVIEWS, SONY_JPG, SONY_RAW, THUMBS, rel
from settings import settings

THUMB_PX = 400
IMAGES = {".jpg", ".jpeg", ".png"}
VIDEOS = {".mp4", ".mov", ".3gp", ".webm", ".mkv"}


RAWS = {".arw"}
DIRS = ("clean/photos/", "clean/sony_jpg/", "clean/sony_raw/")  # where a photo the view lists can be


def listed(directory, suffixes):
    if not directory.is_dir():
        return []
    return sorted(rel(p) for p in directory.iterdir() if p.suffix.lower() in suffixes and not p.name.startswith("."))


def photo_files():
    """Every photo the view lists, as clean/... paths: the phone's directly in clean/photos (not videos:
    D-104, nor darktable's exports), each Sony JPG, and each Sony raw with no same-name JPG."""
    jpgs = listed(SONY_JPG, IMAGES)
    stems = {Path(j).stem for j in jpgs}
    return listed(PHOTOS, IMAGES) + jpgs + [r for r in listed(SONY_RAW, RAWS) if Path(r).stem not in stems]


def is_photo(path):
    """Whether path (clean/...) could be a photo the view lists: in one of DIRS, not below it."""
    path = os.path.normpath(path)
    d = next((d for d in DIRS if path.startswith(d)), None)
    return bool(d) and "/" not in path[len(d):] and Path(path).suffix.lower() in IMAGES | RAWS \
        and (BASE_DIR / path).is_file()


def shot_files(path):
    """The files a photo's labels go to: itself, and a Sony JPG's same-name raw if there is one."""
    if path.startswith("clean/sony_jpg/"):
        raws = [SONY_RAW / (Path(path).stem + s) for s in (".ARW", ".arw")]
        return [path] + [rel(r) for r in raws if r.exists()][:1]
    return [path]


def camera(path):
    return "sony" if path.startswith(("clean/sony_jpg/", "clean/sony_raw/")) else "phone"


def key(path, px, st=None):
    """The hash naming path's version at px pixels, path relative to the repo (st: its stat, if known)."""
    st = st or (BASE_DIR / path).stat()
    return hashlib.sha1(f"{path}\0{st.st_mtime_ns}\0{st.st_size}\0{px}".encode()).hexdigest()


def preview_path(path, st=None):
    k = key(path, settings.photos.preview_px, st)
    return PREVIEWS / k[:2] / f"{k}.jpg"


def thumb_path(path, st=None):
    k = key(path, THUMB_PX, st)
    return THUMBS / k[:2] / f"{k}.jpg"


def save(im, out, quality):
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(f".tmp.{os.getpid()}.{threading.get_ident()}.{out.name}")
    im.convert("RGB").save(part, "JPEG", quality=quality)
    os.replace(part, out)


def make(path, sizes):
    """Make path's images at each (out, px, quality) of sizes, biggest first, from one decode."""
    from PIL import Image, ImageFile, ImageOps
    ImageFile.LOAD_TRUNCATED_IMAGES = True  # a dozen photos end a few bytes short: show what's there
    if Path(path).suffix.lower() in RAWS:  # the JPEG embedded in a raw, turned as the raw says (D-116)
        src = BASE_DIR / path
        data = subprocess.run(["exiftool", "-b", "-PreviewImage", src], capture_output=True, check=True).stdout
        turn = subprocess.run(["exiftool", "-n", "-s3", "-Orientation", src], capture_output=True, text=True).stdout.strip()
        if not data:
            raise OSError("no preview embedded in the raw")
        with Image.open(io.BytesIO(data)) as im:
            im = im.transpose({"3": Image.Transpose.ROTATE_180, "6": Image.Transpose.ROTATE_270,
                               "8": Image.Transpose.ROTATE_90}[turn]) if turn in ("3", "6", "8") else im.copy()
        for out, px, quality in sorted(sizes, key=lambda s: -s[1]):
            im.thumbnail((px, px))
            save(im, out, quality)
        return
    with Image.open(BASE_DIR / path) as im:
        biggest = max(px for _, px, _ in sizes)
        im.draft("RGB", (biggest, biggest))  # a JPEG decodes at a fraction of its size
        im = ImageOps.exif_transpose(im)
        for out, px, quality in sorted(sizes, key=lambda s: -s[1]):
            im.thumbnail((px, px))
            save(im, out, quality)


def ensure(path):
    """Make whichever of path's preview and thumbnail is missing. Returns how many were made."""
    sizes = [(out, px, quality) for out, px, quality in [
        (preview_path(path), settings.photos.preview_px, settings.photos.preview_quality),
        (thumb_path(path), THUMB_PX, 80)] if not out.exists()]
    if sizes:
        make(path, sizes)
    return len(sizes)
