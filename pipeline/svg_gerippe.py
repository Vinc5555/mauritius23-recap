"""
svg_gerippe.py – macht aus der riesigen SVG ein kleines "Gerippe" ohne Fotos.

Was es tut:
  1. Liest die exportierte SVG (mit eingebetteten Fotos).
  2. Ersetzt jedes eingebettete Foto durch einen Platzhalter (BILD_001, BILD_002, ...).
  3. Prüft bei jedem Foto die EXIF-Drehung (Orientation) – ein Verdacht für die
     "rotierten" Bilder in Chrome.
  4. Schreibt zwei kleine Dateien neben die SVG:
       - <name>_gerippe.svg   -> Positionen, Größen, Zuschnitte, aber KEINE Fotos
       - <name>_bilder.csv    -> Liste der Fotos: Format, Größe, EXIF-Drehung

Die Fotos selbst verlassen deinen Laptop nicht. Nur die zwei kleinen Dateien
schickst du mir.

Aufruf (in der Konsole / Anaconda Prompt):
    python svg_gerippe.py "E:\\Bilder\\mauritius\\mauritius_collage.svg"
"""

import base64
import csv
import re
import sys
from pathlib import Path

# Findet z. B. href="data:image/jpeg;base64,/9j/4AAQ..."
DATA_URI = re.compile(rb"data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)")


def exif_drehung(jpeg_anfang: bytes):
    """Liest den EXIF-Wert 'Orientation' (1 = normal, 3/6/8 = gedreht).
    Gibt None zurück, wenn keiner vorhanden ist."""
    i = 2  # die ersten 2 Bytes sind der JPEG-Start (FF D8)
    while i + 4 <= len(jpeg_anfang):
        if jpeg_anfang[i] != 0xFF:
            return None
        marker = jpeg_anfang[i + 1]
        laenge = int.from_bytes(jpeg_anfang[i + 2:i + 4], "big")
        if marker == 0xE1 and jpeg_anfang[i + 4:i + 10] == b"Exif\x00\x00":
            tiff = jpeg_anfang[i + 10:i + 2 + laenge]
            reihenfolge = "little" if tiff[:2] == b"II" else "big"
            ifd = int.from_bytes(tiff[4:8], reihenfolge)
            anzahl = int.from_bytes(tiff[ifd:ifd + 2], reihenfolge)
            for n in range(anzahl):
                e = ifd + 2 + n * 12
                tag = int.from_bytes(tiff[e:e + 2], reihenfolge)
                if tag == 0x0112:  # Orientation
                    return int.from_bytes(tiff[e + 8:e + 10], reihenfolge)
            return None
        if marker == 0xDA:  # ab hier kommen Bilddaten, kein EXIF mehr
            return None
        i += 2 + laenge
    return None


def main():
    if len(sys.argv) != 2:
        print('Aufruf: python svg_gerippe.py "Pfad\\zur\\collage.svg"')
        sys.exit(1)

    quelle = Path(sys.argv[1])
    print(f"Lese {quelle.name} ({quelle.stat().st_size / 1e6:.0f} MB) ...")
    daten = quelle.read_bytes()

    bilder = []

    def ersetzen(treffer):
        nummer = len(bilder) + 1
        fmt = treffer.group(1).decode()
        b64 = re.sub(rb"\s", b"", treffer.group(2))
        groesse_mb = len(b64) * 3 / 4 / 1e6
        drehung = None
        if fmt in ("jpeg", "jpg"):
            anfang = base64.b64decode(b64[:87384])  # ~64 KB reichen für EXIF
            drehung = exif_drehung(anfang)
        bilder.append({"platzhalter": f"BILD_{nummer:03d}", "format": fmt,
                       "groesse_mb": round(groesse_mb, 2),
                       "exif_drehung": drehung if drehung is not None else ""})
        return f"BILD_{nummer:03d}".encode()

    gerippe = DATA_URI.sub(ersetzen, daten)

    ziel_svg = quelle.with_name(quelle.stem + "_gerippe.svg")
    ziel_csv = quelle.with_name(quelle.stem + "_bilder.csv")
    ziel_svg.write_bytes(gerippe)
    with ziel_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=bilder[0].keys() if bilder else ["platzhalter"])
        w.writeheader()
        w.writerows(bilder)

    gedreht = sum(1 for b in bilder if b["exif_drehung"] not in ("", 1))
    print(f"Fertig: {len(bilder)} Fotos gefunden, davon {gedreht} mit EXIF-Drehung.")
    print(f"  {ziel_svg.name}: {ziel_svg.stat().st_size / 1e3:.0f} KB")
    print(f"  {ziel_csv.name}")
    print("Diese zwei Dateien kannst du mir schicken.")


if __name__ == "__main__":
    main()
