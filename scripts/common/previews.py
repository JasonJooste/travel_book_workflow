"""The photos the Photos view shows, and their previews and thumbnails, made once.

A preview or thumbnail is named by a hash of the photo's path, modification time, size and pixel
size, so a photo that changes gets a new one, and its URL can be cached by the browser for good.
make previews makes them all ahead (vision D-022); the review app makes a missing one as asked.
"""
import hashlib
import os
import threading

from repo import BASE_DIR, PHOTOS, PREVIEWS, THUMBS, rel
from settings import settings

THUMB_PX = 400
IMAGES = {".jpg", ".jpeg", ".png"}
VIDEOS = {".mp4", ".mov", ".3gp", ".webm", ".mkv"}


def photo_files():
    """Every photo directly in clean/photos (not videos: D-104, nor darktable's exports), as clean/photos/NAME."""
    return sorted(rel(p) for p in PHOTOS.iterdir() if p.suffix.lower() in IMAGES and not p.name.startswith("."))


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
