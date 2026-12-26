#!/usr/bin/env python3
"""Turn the Lawnicons SVGs (black lines) into white-on-black Android icons.

Usage: convert_icons.py LAWNICONS_DIR OUTPUT_DIR

Writes OUTPUT_DIR/res/drawable/*.xml, res/xml/{appfilter,drawable}.xml and
assets/ copies of the two XML files (launchers differ in where they look).
"""
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import quoteattr

CANVAS = 400            # vector viewport; the 192-unit artwork sits centred in it
OFFSET = (CANVAS - 192) / 2
CALENDAR_OLD, CALENDAR_NEW = "themed_icon_calendar_", "calendar_"
INHERITED = ("stroke", "stroke-width", "stroke-dasharray", "stroke-linecap", "stroke-linejoin",
             "stroke-miterlimit", "fill", "fill-rule")
DEFAULTS = {"stroke": "none", "stroke-width": "1", "stroke-dasharray": "none", "stroke-linecap": "butt",
            "stroke-linejoin": "miter", "stroke-miterlimit": "4",
            "fill": "#000", "fill-rule": "nonzero"}
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
ARGS = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "a": 7, "z": 0}


def num(value):
    return f"{value:.4f}".rstrip("0").rstrip(".") or "0"


def clean_path(d):
    """Re-space path data. SVG lets arc flags run together ("0 01-5"); Android doesn't."""
    out, pos, cmd = [], 0, None
    while True:
        while pos < len(d) and d[pos] in " ,\t\r\n":
            pos += 1
        if pos >= len(d):
            return " ".join(out)
        if d[pos].isalpha():
            cmd = d[pos]
            pos += 1
            out.append(cmd)
            if cmd in "zZ":
                continue
        for i in range(ARGS[cmd.lower()]):
            while d[pos] in " ,\t\r\n":
                pos += 1
            if cmd in "aA" and i in (3, 4):
                out.append(d[pos])
                pos += 1
            else:
                m = NUMBER.match(d, pos)
                out.append(m.group())
                pos = m.end()


def path_length(data):
    """Length of a cleaned path made of one circular arc or one relative cubic curve."""
    t = data.split()
    if t[0] == "M" and t[3] == "a" and len(t) == 11 and t[4] == t[5]:
        r, large = float(t[4]), t[7] == "1"
        dx, dy = float(t[9]), float(t[10])
        angle = 2 * math.asin(min(1, math.hypot(dx, dy) / (2 * r)))
        return r * (2 * math.pi - angle if large else angle)
    if t[0] == "M" and t[3] == "c" and len(t) == 10:
        p = [(0.0, 0.0)] + [(float(t[i]), float(t[i + 1])) for i in (4, 6, 8)]
        points = [tuple((1 - u) ** 3 * p[0][k] + 3 * u * (1 - u) ** 2 * p[1][k]
                        + 3 * u * u * (1 - u) * p[2][k] + u ** 3 * p[3][k] for k in (0, 1))
                  for u in (i / 200 for i in range(201))]
        return sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    raise ValueError(f"can't dash this path: {data}")


def dash_trims(data, dasharray):
    """Android has no dashes, so each dash becomes a trimmed copy of the whole path."""
    on, off = (float(v) for v in NUMBER.findall(dasharray))
    length = path_length(data)
    starts = [i * (on + off) for i in range(math.ceil(length / (on + off)))]
    return [(a / length, min(1, (a + on) / length)) for a in starts]


def ellipse_path(cx, cy, rx, ry):
    n = [num(v) for v in (cx - rx, cy, rx, ry, 2 * rx)]
    return f"M {n[0]} {n[1]} a {n[2]} {n[3]} 0 1 0 {n[4]} 0 a {n[2]} {n[3]} 0 1 0 -{n[4]} 0 Z"


def rect_path(e):
    x, y, w, h = (float(e.get(k, 0)) for k in ("x", "y", "width", "height"))
    rx, ry = e.get("rx"), e.get("ry")
    rx, ry = float(rx or ry or 0), float(ry or rx or 0)
    rx, ry = min(rx, w / 2), min(ry, h / 2)
    if not rx or not ry:
        return f"M {num(x)} {num(y)} h {num(w)} v {num(h)} h {num(-w)} Z"
    a = f"a {num(rx)} {num(ry)} 0 0 1"
    return (f"M {num(x + rx)} {num(y)} h {num(w - 2 * rx)} {a} {num(rx)} {num(ry)} "
            f"v {num(h - 2 * ry)} {a} {num(-rx)} {num(ry)} h {num(2 * rx - w)} "
            f"{a} {num(-rx)} {num(-ry)} v {num(2 * ry - h)} {a} {num(rx)} {num(-ry)} Z")


def group_attrs(transform):
    """SVG transform -> attributes of an Android <group>."""
    name, args = re.fullmatch(r"\s*(\w+)\((.*)\)\s*", transform).groups()
    v = [float(x) for x in NUMBER.findall(args)]
    if name == "rotate":
        px, py = v[1:] if len(v) == 3 else (0, 0)
        return {"rotation": v[0], "pivotX": px, "pivotY": py}
    if name != "matrix":
        raise ValueError(f"unsupported transform {transform}")
    a, b, c, d, e, f = v
    sx = math.hypot(a, b)
    sy = (a * d - b * c) / sx
    if abs(a * c + b * d) > 0.02 * abs(sx * sy):
        raise ValueError(f"skewed transform {transform}")
    return {"rotation": math.degrees(math.atan2(b, a)), "scaleX": sx, "scaleY": sy,
            "translateX": e, "translateY": f}


def open_group(attrs):
    return "<group " + " ".join(f'android:{k}="{num(v)}"' for k, v in attrs.items()) + ">"


def draw(e, inherited):
    tag = e.tag.split("}")[-1] if isinstance(e.tag, str) else ""
    if tag not in ("svg", "g", "path", "circle", "ellipse", "rect"):
        return ""
    own = dict(e.attrib)
    own.update(p.strip().split(":", 1) for p in e.get("style", "").split(";") if ":" in p)
    style = {**inherited, **{k: own[k].strip() for k in INHERITED if k in own}}

    if tag in ("svg", "g"):
        body = "".join(draw(child, style) for child in e)
    else:
        if tag == "path":
            data = clean_path(e.get("d"))
        elif tag == "rect":
            data = rect_path(e)
        else:
            rx = float(e.get("r") or e.get("rx"))
            ry = float(e.get("r") or e.get("ry"))
            data = ellipse_path(float(e.get("cx", 0)), float(e.get("cy", 0)), rx, ry)
        paint = {}
        if style["fill"] != "none":
            paint["fillColor"] = "#fff"
            if style["fill-rule"] == "evenodd":
                paint["fillType"] = "evenOdd"
        if style["stroke"] != "none":
            paint["strokeColor"] = "#fff"
            paint["strokeWidth"] = style["stroke-width"]
            if style["stroke-linecap"] != "butt":
                paint["strokeLineCap"] = style["stroke-linecap"]
            if style["stroke-linejoin"] != "miter":
                paint["strokeLineJoin"] = style["stroke-linejoin"]
            else:
                paint["strokeMiterLimit"] = style["stroke-miterlimit"]
        if not paint:
            return ""
        trims = [{}]
        if style["stroke-dasharray"] != "none":
            trims = [{"trimPathStart": num(a), "trimPathEnd": num(b)}
                     for a, b in dash_trims(data, style["stroke-dasharray"])]
        body = "".join(
            f'<path android:pathData="{data}" '
            + " ".join(f'android:{k}="{v}"' for k, v in {**paint, **trim}.items()) + "/>"
            for trim in trims)
    if e.get("transform") and body:
        body = open_group(group_attrs(e.get("transform"))) + body + "</group>"
    return body


def icon_xml(svg_file):
    root = ET.parse(svg_file).getroot()
    x, y, w, h = (float(v) for v in root.get("viewBox", "0 0 192 192").split())
    scale = 192 / max(w, h)
    place = {"translateX": OFFSET - x * scale, "translateY": OFFSET - y * scale}
    if abs(scale - 1) > 1e-6:
        place.update(scaleX=scale, scaleY=scale)
    body = draw(root, DEFAULTS)
    if not body:
        raise ValueError("nothing drawn")
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">'
            '<background android:drawable="@color/icon_background"/><foreground>'
            f'<vector android:width="108dp" android:height="108dp" '
            f'android:viewportWidth="{CANVAS}" android:viewportHeight="{CANVAS}">'
            f'{open_group(place)}{body}</group></vector></foreground></adaptive-icon>\n')


def main(src, out):
    drawables = out / "res/drawable"
    for d in (drawables, out / "res/xml", out / "assets"):
        d.mkdir(parents=True, exist_ok=True)

    names, failed = [], []
    for svg in sorted((src / "svgs").glob("*.svg")):
        name = svg.stem.replace(CALENDAR_OLD, CALENDAR_NEW)
        try:
            xml = icon_xml(svg)
        except Exception as err:            # report every bad icon, then stop
            failed.append(f"{svg.name}: {err!r}")
            continue
        (drawables / f"{name}.xml").write_text(xml, encoding="utf-8")
        names.append(name)
    if failed:
        sys.exit("Could not convert:\n  " + "\n  ".join(failed))

    known = set(names)
    entries = list(ET.parse(src / "app/assets/appfilter.xml").getroot())
    has_item = {e.get("component") for e in entries if e.tag == "item"}
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<resources>",
             '<iconback img1="icon_back"/>', '<scale factor="0.6"/>']
    for e in entries:
        component = quoteattr(e.get("component"))
        if e.tag == "calendar":
            lines.append(f'<calendar component={component} prefix="{CALENDAR_NEW}"/>')
            if e.get("component") not in has_item:   # for launchers without live dates
                lines.append(f'<item component={component} drawable="{CALENDAR_NEW}31"/>')
        else:
            drawable = e.get("drawable").replace(CALENDAR_OLD, CALENDAR_NEW)
            if drawable not in known:
                sys.exit(f"appfilter names a missing icon: {drawable}")
            lines.append(f'<item component={component} drawable="{drawable}"/>')
    appfilter = "\n".join(lines + ["</resources>", ""])

    listing = "\n".join(['<?xml version="1.0" encoding="utf-8"?>', "<resources>",
                         "<version>1</version>", '<category title="Mono"/>']
                        + [f'<item drawable="{n}"/>' for n in names]
                        + ["</resources>", ""])
    for folder in ("res/xml", "assets"):
        (out / folder / "appfilter.xml").write_text(appfilter, encoding="utf-8")
        (out / folder / "drawable.xml").write_text(listing, encoding="utf-8")
    (out / "res/values").mkdir(exist_ok=True)
    (out / "res/values/generated.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>'
        f'<integer name="icon_count">{len(names)}</integer></resources>\n')
    print(f"{len(names)} icons, {len(entries)} app entries")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
