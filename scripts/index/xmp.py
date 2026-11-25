"""The labels in each photo's darktable sidecar: its rating (-1 for rejected), colour labels and
tags (;-separated). make sidecars compares them with manual/photo_labels.csv."""
from common.xmp import labels

PATTERNS = ["photos/*.xmp", "sony_jpg/*.xmp", "sony_raw/*.xmp"]
COLUMNS = ["rating", "colours", "tags"]


def row(path):
    try:
        found = labels(path.read_text(encoding="utf-8"))
    except (ValueError, SyntaxError) as e:  # ElementTree's ParseError is a SyntaxError
        print(f"index: {path.name}: not a sidecar ({e})")
        return {}
    return {"rating": found["rating"], "colours": ";".join(found["colours"]), "tags": ";".join(found["tags"])}
