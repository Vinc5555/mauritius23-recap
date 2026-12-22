"""
build_collage.py – macht aus einer Affinity-SVG eine Deep-Zoom-Collage.

Ablauf:
  1. Eingebettete Fotos aus der SVG herausziehen (bleiben auf deinem Laptop).
  2. Für jedes Foto ausrechnen: Wo liegt es, wie groß, gedreht/gespiegelt, wie zugeschnitten?
  3. Nur den sichtbaren Ausschnitt in voller Auflösung ausschneiden.
  4. Daraus Kachelpyramiden (.dzi) erzeugen – die lädt der Viewer beim Zoomen.
  5. Alles, was kein Foto ist (Flaggenstreifen, Text), als Hintergrundebene rendern.
  6. layout.json schreiben: die "Bauanleitung" für den Viewer.

Aufruf:
    python build_collage.py "E:\\Bilder\\mauritius\\mauritius_collage.svg" "E:\\Bilder\\mauritius\\recap\\viewer\\public"

Optionen:
    --qualitaet 88       JPEG-Qualität der Kacheln (Standard 88)
    --hintergrund 12000  Breite der Hintergrundebene in Pixeln (Standard 12000)
"""

import argparse
import base64
import json
import math
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pyvips

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
DATA_URI = re.compile(rb"data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)")


# ---------------------------------------------------------------------------
# 2D-Matrizen: (a, b, c, d, e, f) wie in SVG  ->  x' = a*x + c*y + e,  y' = b*x + d*y + f
# ---------------------------------------------------------------------------
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mul(m, n):
    """m * n (erst n, dann m anwenden)"""
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B,
            a * C + c * D, b * C + d * D,
            a * E + c * F + e, b * E + d * F + f)


def apply(m, x, y):
    a, b, c, d, e, f = m
    return a * x + c * y + e, b * x + d * y + f


def parse_transform(text):
    """Liest SVG-transform-Attribute wie 'matrix(...) translate(...) rotate(...)'."""
    m = IDENTITY
    if not text:
        return m
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if name == "matrix":
            t = tuple(v)
        elif name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0])
            t = (math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0)
            if len(v) == 3:  # rotate(angle, cx, cy)
                t = mul(mul((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "skewX":
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewY":
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = mul(m, t)
    return m


def num(el, attr, default=0.0):
    v = el.get(attr)
    if v is None:
        return default
    return float(re.sub(r"[a-z%]+$", "", v.strip()))


def bbox(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def intersect(r1, r2):
    x0, y0 = max(r1[0], r2[0]), max(r1[1], r2[1])
    x1, y1 = min(r1[2], r2[2]), min(r1[3], r2[3])
    if x1 <= x0 or y1 <= y0:
        return None
    return x0, y0, x1, y1


def path_points(d):
    """Eckpunkte eines SVG-Pfads (absolute UND relative Befehle wie M, l, h, v, Z)."""
    pts, x, y, sx, sy = [], 0.0, 0.0, 0.0, 0.0
    for cmd, args in re.findall(r"([MmLlHhVvCcSsQqTtZz])([^MmLlHhVvCcSsQqTtZz]*)", d):
        v = [float(n) for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE]-?\d+)?", args)]
        rel = cmd.islower()
        c = cmd.upper()
        if c == "Z":
            x, y = sx, sy
            continue
        step = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2}[c]
        for i in range(0, len(v) - step + 1, step):
            g = v[i:i + step]
            if c == "H":
                x = x + g[0] if rel else g[0]
            elif c == "V":
                y = y + g[0] if rel else g[0]
            else:
                for j in range(0, step, 2):  # auch Kontrollpunkte (für eine sichere Bounding-Box)
                    px, py = (x + g[j], y + g[j + 1]) if rel else (g[j], g[j + 1])
                    pts.append((px, py))
                x, y = pts[-1]
                pts.pop()
            pts.append((x, y))
            if c == "M" and i == 0:
                sx, sy = x, y
    return pts


# ---------------------------------------------------------------------------
# Schritt 1: Fotos herausziehen
# ---------------------------------------------------------------------------
def extract_images(svg_path, tmp_dir):
    print(f"Lese {svg_path.name} ({svg_path.stat().st_size / 1e6:.0f} MB) ...")
    data = svg_path.read_bytes()
    tmp_dir.mkdir(parents=True, exist_ok=True)
    count = 0

    def repl(m):
        nonlocal count
        count += 1
        ext = "png" if m.group(1) == b"png" else ("webp" if m.group(1) == b"webp" else "jpg")
        name = f"bild_{count:04d}.{ext}"
        (tmp_dir / name).write_bytes(base64.b64decode(re.sub(rb"\s", b"", m.group(2))))
        return f"EXTRACTED:{name}".encode()

    skeleton = DATA_URI.sub(repl, data)
    print(f"  {count} eingebettete Fotos gefunden")
    return skeleton


# ---------------------------------------------------------------------------
# Schritt 2: SVG durchlaufen, für jedes <image> Matrix und Zuschnitt sammeln
# ---------------------------------------------------------------------------
def collect(root):
    by_id = {el.get("id"): el for el in root.iter() if el.get("id")}
    images = []

    def clip_rect(el, ctm):
        """Zuschnitt (clip-path) als Rechteck in Dokumentkoordinaten."""
        ref = el.get("clip-path") or ""
        style = el.get("style") or ""
        m = re.search(r"url\(#([^)]+)\)", ref) or re.search(r"clip-path:\s*url\(#([^)]+)\)", style)
        if not m or m.group(1) not in by_id:
            return None
        cp = by_id[m.group(1)]
        cp_ctm = mul(ctm, parse_transform(cp.get("transform")))
        pts = []
        for shape in cp.iter():
            tag = shape.tag.split("}")[-1]
            s_ctm = mul(cp_ctm, parse_transform(shape.get("transform")))
            if tag == "rect":
                x, y, w, h = num(shape, "x"), num(shape, "y"), num(shape, "width"), num(shape, "height")
                pts += [apply(s_ctm, *p) for p in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))]
            elif tag == "path":
                pts += [apply(s_ctm, x, y) for x, y in path_points(shape.get("d", ""))]
            elif tag == "use":
                ref_id = (shape.get(f"{{{XLINK_NS}}}href") or shape.get("href") or "").lstrip("#")
                tgt = by_id.get(ref_id)
                if tgt is not None and tgt.tag.split("}")[-1] == "rect":
                    u_ctm = mul(s_ctm, (1, 0, 0, 1, num(shape, "x"), num(shape, "y")))
                    u_ctm = mul(u_ctm, parse_transform(tgt.get("transform")))
                    x, y, w, h = num(tgt, "x"), num(tgt, "y"), num(tgt, "width"), num(tgt, "height")
                    pts += [apply(u_ctm, *p) for p in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))]
        return bbox(pts) if pts else None

    def walk(el, ctm, clip):
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "clipPath", "mask", "symbol"):
            return
        ctm = mul(ctm, parse_transform(el.get("transform")))
        own_clip = clip_rect(el, ctm)
        if own_clip:
            clip = intersect(clip, own_clip) if clip else own_clip
        if tag == "use":
            ref_id = (el.get(f"{{{XLINK_NS}}}href") or el.get("href") or "").lstrip("#")
            tgt = by_id.get(ref_id)
            if tgt is not None:
                walk(tgt, mul(ctm, (1, 0, 0, 1, num(el, "x"), num(el, "y"))), clip)
            return
        if tag == "image":
            href = el.get(f"{{{XLINK_NS}}}href") or el.get("href") or ""
            if href.startswith("EXTRACTED:"):
                images.append({"el": el, "file": href[len("EXTRACTED:"):],
                               "ctm": mul(ctm, (1, 0, 0, 1, num(el, "x"), num(el, "y"))),
                               "w": num(el, "width"), "h": num(el, "height"), "clip": clip})
            return
        for child in el:
            walk(child, ctm, clip)

    walk(root, IDENTITY, None)
    return images


# ---------------------------------------------------------------------------
# Schritt 3: sichtbaren Ausschnitt eines Fotos in voller Auflösung erzeugen
# ---------------------------------------------------------------------------
def render_visible(info, img_path, doc_rect):
    img = pyvips.Image.new_from_file(str(img_path))
    pw, ph = img.width, img.height

    # EXIF-Drehung: passt das Seitenverhältnis erst nach Drehen, hat Affinity gedrehte Pixel gemeint
    if info["w"] and info["h"] and pw and ph:
        r_svg, r_img = info["w"] / info["h"], pw / ph
        if abs(r_svg - r_img) > 0.02 and abs(r_svg - 1 / r_img) < 0.02:
            img = img.autorot()
            pw, ph = img.width, img.height

    # Matrix: Bildpixel -> Dokumentkoordinaten
    m = mul(info["ctm"], (info["w"] / pw, 0, 0, info["h"] / ph, 0, 0))
    corners = [apply(m, x, y) for x, y in ((0, 0), (pw, 0), (0, ph), (pw, ph))]
    full = bbox(corners)
    vis = intersect(full, info["clip"]) if info["clip"] else full
    if vis:
        vis = intersect(vis, doc_rect)
    if not vis:
        return None, None

    a, b, c, d, e, f = m
    k = math.sqrt(abs(a * d - b * c))  # Dokumenteinheiten pro Originalpixel
    axis_aligned = (abs(b) < 1e-9 and abs(c) < 1e-9) or (abs(a) < 1e-9 and abs(d) < 1e-9)

    if axis_aligned:
        # verlustfrei: nur drehen (90°-Schritte), spiegeln, zuschneiden – keine Neuberechnung
        if abs(b) > 1e-9:  # um 90° gedreht: erst Pixel drehen, danach ist die Matrix gerade
            img = img.rot90()
            a, b, c, d = -c, 0.0, 0.0, b
        if a < 0:
            img = img.fliphor()
        if d < 0:
            img = img.flipver()
        sx, sy = abs(a), abs(d)
        left = round((vis[0] - full[0]) / sx)
        top = round((vis[1] - full[1]) / sy)
        width = max(1, min(img.width - left, round((vis[2] - vis[0]) / sx)))
        height = max(1, min(img.height - top, round((vis[3] - vis[1]) / sy)))
        out = img.crop(left, top, width, height)
        if abs(sx - sy) / max(sx, sy) > 0.005:
            # Foto wurde in Affinity verzerrt (nicht proportional skaliert) -> nachbilden
            s_min = min(sx, sy)
            out = out.resize(sx / s_min, vscale=sy / s_min)
    else:
        # schräg gedreht: einmal sauber neu berechnen (bikubisch)
        out_w = max(1, round((vis[2] - vis[0]) / k))
        out_h = max(1, round((vis[3] - vis[1]) / k))
        out = img.affine([a / k, c / k, b / k, d / k],
                         oarea=[0, 0, out_w, out_h],
                         odx=(e - vis[0]) / k, ody=(f - vis[1]) / k,
                         interpolate=pyvips.Interpolate.new("bicubic"),
                         background=[17, 17, 17])
        print(f"    Hinweis: {img_path.name} ist schräg gedreht – Ecken werden dunkel aufgefüllt")

    if out.hasalpha():
        out = out.flatten(background=[17, 17, 17])
    if out.bands == 1:
        out = out.colourspace("srgb")
    return out, vis


# ---------------------------------------------------------------------------
# Hauptprogramm
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("svg")
    ap.add_argument("ziel")
    ap.add_argument("--qualitaet", type=int, default=88)
    ap.add_argument("--hintergrund", type=int, default=12000)
    args = ap.parse_args()

    svg_path, out_dir = Path(args.svg), Path(args.ziel)
    tmp = svg_path.parent / "_tmp_fotos"  # Zwischenablage neben der SVG, nicht im Website-Ordner
    tiles = out_dir / "collage"
    if tiles.exists():
        shutil.rmtree(tiles)
    tiles.mkdir(parents=True)

    skeleton = extract_images(svg_path, tmp)
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", XLINK_NS)
    root = ET.fromstring(skeleton)

    # Dokumentgröße aus viewBox (sonst width/height)
    vb = root.get("viewBox")
    if vb:
        vx, vy, vw, vh = [float(v) for v in re.split(r"[\s,]+", vb.strip())]
    else:
        vx, vy, vw, vh = 0, 0, num(root, "width"), num(root, "height")
    doc_rect = (vx, vy, vx + vw, vy + vh)

    images = collect(root)
    print(f"  {len(images)} Fotos im Layout")

    # Bilder mit Transparenz (z. B. Flaggenstreifen als PNG) gehören zum Hintergrund,
    # sonst würden sie Text und Fotos darunter verdecken
    def ist_transparent(path):
        im = pyvips.Image.new_from_file(str(path))
        return im.hasalpha() and im[im.bands - 1].min() < 255  # PNG mit Alpha, aber komplett deckend = normales Foto

    ebenen = [i for i in images if ist_transparent(tmp / i["file"])]
    images = [i for i in images if i not in ebenen]
    if ebenen:
        print(f"  {len(ebenen)} transparente Ebene(n) -> Hintergrund")

    layout = {"width": vw, "height": vh, "background": "#111111", "photos": []}
    warnungen = []
    for i, info in enumerate(images, 1):
        out, vis = render_visible(info, tmp / info["file"], doc_rect)
        if out is None:
            warnungen.append(f"{info['file']}: liegt komplett außerhalb oder ist verdeckt – übersprungen")
            continue
        name = f"foto_{i:04d}"
        out.dzsave(str(tiles / name), tile_size=510, overlap=1,
                   suffix=f".jpg[Q={args.qualitaet},strip]", depth="onepixel")
        layout["photos"].append({
            "id": name,
            "dzi": f"collage/{name}.dzi",
            # Position relativ zur Dokumentbreite (so rechnet OpenSeadragon)
            "x": (vis[0] - vx) / vw, "y": (vis[1] - vy) / vw,
            "w": (vis[2] - vis[0]) / vw, "h": (vis[3] - vis[1]) / vw,
            "px": [out.width, out.height],
        })
        print(f"  [{i}/{len(images)}] {name}: {out.width}×{out.height} px")

    # Hintergrund: SVG ohne Fotos (Flaggenstreifen, Text, Farbflächen)
    parent_map = {c: p for p in root.iter() for c in p}
    for info in images:
        p = parent_map.get(info["el"])
        if p is not None:
            p.remove(info["el"])
    for info in ebenen:  # transparente Ebenen: auf die herausgezogene Datei verweisen
        info["el"].set(f"{{{XLINK_NS}}}href", info["file"])
    root.set("width", str(vw))   # Größe in Dokumenteinheiten, damit "scale" genau stimmt
    root.set("height", str(vh))
    bg_svg = tmp / "_hintergrund.svg"
    bg_svg.write_bytes(ET.tostring(root))
    bg = pyvips.Image.svgload(str(bg_svg), scale=args.hintergrund / vw)
    if bg.hasalpha():
        bg = bg.flatten(background=[17, 17, 17])
    bg.dzsave(str(tiles / "hintergrund"), tile_size=510, overlap=1,
              suffix=f".jpg[Q={args.qualitaet},strip]", depth="onepixel")
    layout["backgroundDzi"] = "collage/hintergrund.dzi"

    (tiles / "layout.json").write_text(json.dumps(layout, indent=1), encoding="utf-8")
    pyvips.cache_set_max(0)  # offene Dateien freigeben
    shutil.rmtree(tmp, ignore_errors=True)
    if tmp.exists():
        print(f"  Hinweis: {tmp} bitte von Hand löschen (Windows hält noch Dateien offen)")

    groesse = sum(f.stat().st_size for f in tiles.rglob("*") if f.is_file())
    dateien = sum(1 for f in tiles.rglob("*") if f.is_file())
    print(f"\nFertig: {len(layout['photos'])} Fotos, {dateien} Dateien, {groesse / 1e6:.0f} MB")
    print(f"Ordner: {tiles}")
    for w in warnungen:
        print("  Warnung:", w)
    if groesse > 900e6:
        print("  Achtung: über 900 MB – für GitHub Pages knapp. Mit --qualitaet 82 neu starten.")


if __name__ == "__main__":
    main()
