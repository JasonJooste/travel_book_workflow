"""darktable's photo sidecars (.xmp): the labels in one, and the same sidecar with other labels.

The labels are the rating (-1 for rejected, 0 to 5), the colour labels and the tags: xmp:Rating,
darktable:colorlabels (0 red to 4 purple), dc:subject, and lr:hierarchicalSubject, which darktable
writes beside dc:subject (its own darktable|... tags are kept there). Everything else in the
sidecar, the edit history above all, is left as it was.
"""
import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

COLOURS = ["red", "yellow", "green", "blue", "purple"]  # darktable's colorlabels 0 to 4, and F1 to F5

NS = {"x": "adobe:ns:meta/", "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
      "exif": "http://ns.adobe.com/exif/1.0/", "xmp": "http://ns.adobe.com/xap/1.0/",
      "xmpMM": "http://ns.adobe.com/xap/1.0/mm/", "darktable": "http://darktable.sf.net/",
      "dc": "http://purl.org/dc/elements/1.1/", "lr": "http://ns.adobe.com/lightroom/1.0/"}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)


def q(name):
    prefix, local = name.split(":")
    return f"{{{NS[prefix]}}}{local}"


EMPTY = """<?xml version="1.0" encoding="UTF-8"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/" x:xmptk="XMP Core 4.4.0-Exiv2">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/"
    xmlns:xmpMM="http://ns.adobe.com/xap/1.0/mm/" xmlns:darktable="http://darktable.sf.net/"
   xmp:Rating="0" xmpMM:DerivedFrom="{name}" darktable:xmp_version="5"/>
 </rdf:RDF>
</x:xmpmeta>
"""


def empty(photo_name):
    """The sidecar darktable would start from for a photo that has none."""
    from xml.sax.saxutils import quoteattr
    return EMPTY.replace('"{name}"', quoteattr(photo_name))


def description(root):
    d = root.find(f".//{q('rdf:Description')}")
    if d is None:
        raise ValueError("no rdf:Description")
    return d


def items(d, name):
    el = d.find(q(name))
    return [] if el is None else [li.text or "" for li in el.iter(q("rdf:li"))]


def labels(text):
    """{rating, colours, tags} of a sidecar's text: an int, and lists in COLOURS' order and sorted."""
    d = description(ET.fromstring(text))
    try:
        rating = int(d.get(q("xmp:Rating"), "0"))
    except ValueError:
        rating = 0
    codes = {int(c) for c in items(d, "darktable:colorlabels") if c.strip().isdigit()}
    return {"rating": max(-1, min(5, rating)), "colours": [c for i, c in enumerate(COLOURS) if i in codes],
            "tags": sorted({t.strip() for t in items(d, "dc:subject") if t.strip()})}


def block(name, kind, values, indent):
    """An element holding a kind (Seq or Bag) of values, laid out as darktable writes it."""
    if not values:
        return ""
    lis = "".join(f"{indent}  <rdf:li>{escape(v)}</rdf:li>\n" for v in values)
    return f"{indent}<{name}>\n{indent} <rdf:{kind}>\n{lis}{indent} </rdf:{kind}>\n{indent}</{name}>\n"


def with_labels(text, new):
    """The sidecar's text with new {rating, colours, tags} in place of its labels. Only those
    elements change, as text, so the rest reads exactly as darktable wrote it."""
    tags = sorted(new["tags"])
    own = [t for t in items(description(ET.fromstring(text)), "lr:hierarchicalSubject") if t.startswith("darktable|")]
    out, prefix = text, {}
    for want in ("xmp", "darktable", "dc", "lr"):  # each namespace as this file names it, or declared beside the others
        found = re.search(rf'xmlns:([\w.-]+)="{re.escape(NS[want])}"', out)
        prefix[want] = found[1] if found else want
        needed = {"xmp": True, "darktable": bool(new["colours"]), "dc": bool(tags), "lr": bool(tags)}[want]
        if not found and needed:
            out = out.replace('rdf:about=""', f'rdf:about=""\n    xmlns:{want}="{NS[want]}"', 1)
    rating = rf'\b{re.escape(prefix["xmp"])}:Rating="[^"]*"'
    if re.search(rating, out):
        out = re.sub(rating, f'{prefix["xmp"]}:Rating="{new["rating"]}"', out, count=1)
    else:
        out = re.sub(r'(<rdf:Description\b[^>]*?)(\s*/?>)', lambda m: f'{m[1]}\n   {prefix["xmp"]}:Rating="{new["rating"]}"{m[2]}',
                     out, count=1, flags=re.S)
    for ns, local, kind, values in [("darktable", "colorlabels", "Seq", [str(COLOURS.index(c)) for c in COLOURS if c in new["colours"]]),
                                    ("dc", "subject", "Bag", tags), ("lr", "hierarchicalSubject", "Bag", tags + own)]:
        name = f"{prefix[ns]}:{local}"
        old = re.search(rf"^([ \t]*)<{re.escape(name)}(?:\s*/>|>.*?</{re.escape(name)}>)[ \t]*\n", out, flags=re.S | re.M)
        if old:
            out = out[:old.start()] + block(name, kind, values, old[1]) + out[old.end():]
        elif values:  # before the end of the description, or open a self-closed one
            end = re.search(r"^([ \t]*)</rdf:Description>", out, flags=re.M)
            if end:
                out = out[:end.start()] + block(name, kind, values, end[1] + " ") + out[end.start():]
            else:
                closed = re.search(r"(<rdf:Description\b[^>]*?)\s*/>", out, flags=re.S)
                out = (out[:closed.start()] + closed[1] + ">\n" + block(name, kind, values, "   ")
                       + "  </rdf:Description>" + out[closed.end():])
    if labels(out) != {"rating": new["rating"], "colours": [c for c in COLOURS if c in new["colours"]], "tags": tags}:
        raise ValueError("the rewritten sidecar doesn't read back with the new labels")
    return out
