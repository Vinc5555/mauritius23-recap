"""
encrypt_tiles.py – verschlüsselt die fertigen Kacheln mit einem Passwort.

Ablauf:
  1. Passwort abfragen (wird nirgends gespeichert).
  2. Aus dem Passwort einen Schlüssel ableiten (PBKDF2, 600.000 Runden – bremst Rate-Versuche).
  3. Jede Kachel mit AES-256-GCM verschlüsseln -> viewer/public/c/...
  4. Layout + Bildgrößen als EINE verschlüsselte Datei: c/index.bin
  5. Die unverschlüsselten Kacheln aus "public" herausschieben,
     damit sie nicht versehentlich mit hochgeladen werden.

Aufruf:
    pip install cryptography
    python encrypt_tiles.py "C:\\Users\\vweig\\Documents\\mauritius_recap\\viewer"
"""

import base64
import getpass
import json
import os
import re
import shutil
import sys
from hashlib import pbkdf2_hmac
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ITERATIONEN = 600_000


def verschluesseln(aes, daten: bytes) -> bytes:
    iv = os.urandom(12)  # für jede Datei ein neuer Zufallswert
    return iv + aes.encrypt(iv, daten, None)  # Ergebnis: IV + Geheimtext + Prüfsumme


def main():
    if len(sys.argv) != 2:
        print('Aufruf: python encrypt_tiles.py "Pfad\\zum\\viewer"')
        sys.exit(1)

    viewer = Path(sys.argv[1])
    klar = viewer / "public" / "collage"
    ziel = viewer / "public" / "c"
    ablage = viewer / "collage_unverschluesselt"

    if not (klar / "layout.json").exists():
        sys.exit(f"Keine Kacheln gefunden in {klar}")

    pw = getpass.getpass("Passwort (Eingabe bleibt unsichtbar): ")
    if len(pw) < 10:
        sys.exit("Bitte mindestens 10 Zeichen, z. B. drei Wörter: Palme-Lagune-Dodo")
    if getpass.getpass("Passwort wiederholen: ") != pw:
        sys.exit("Passwörter stimmen nicht überein.")

    salt = os.urandom(16)
    print("Schlüssel wird abgeleitet ...")
    key = pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, ITERATIONEN, dklen=32)
    aes = AESGCM(key)

    if ziel.exists():
        shutil.rmtree(ziel)
    ziel.mkdir(parents=True)

    # Bildgrößen aus den .dzi-Dateien lesen
    groessen = {}
    for dzi in klar.glob("*.dzi"):
        xml = dzi.read_text(encoding="utf-8")
        w = int(re.search(r'Width="(\d+)"', xml).group(1))
        h = int(re.search(r'Height="(\d+)"', xml).group(1))
        groessen[dzi.stem] = [w, h]

    index = {
        "layout": json.loads((klar / "layout.json").read_text(encoding="utf-8")),
        "sizes": groessen,
        "tileSize": 510,
        "overlap": 1,
    }
    (ziel / "index.bin").write_bytes(verschluesseln(aes, json.dumps(index).encode("utf-8")))

    kacheln = list(klar.glob("*_files/*/*.jpg"))
    for n, datei in enumerate(kacheln, 1):
        rel = datei.relative_to(klar).with_suffix(".bin")
        out = ziel / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(verschluesseln(aes, datei.read_bytes()))
        if n % 1000 == 0 or n == len(kacheln):
            print(f"  {n}/{len(kacheln)} Kacheln verschlüsselt")

    # Nur Salt und Rundenzahl sind öffentlich – ohne Passwort nutzlos
    (ziel / "meta.json").write_text(json.dumps({
        "v": 1,
        "salt": base64.b64encode(salt).decode(),
        "iterations": ITERATIONEN,
    }), encoding="utf-8")

    # Klartext-Kacheln raus aus "public"
    if ablage.exists():
        shutil.rmtree(ablage)
    shutil.move(str(klar), str(ablage))
    (viewer / "public" / "collage").mkdir()
    (viewer / "public" / "collage" / ".gitkeep").touch()

    groesse = sum(f.stat().st_size for f in ziel.rglob("*") if f.is_file())
    print(f"\nFertig: {len(kacheln)} Kacheln, {groesse / 1e6:.0f} MB in {ziel}")
    print(f"Unverschlüsselte Kacheln liegen jetzt in {ablage} (wird nicht hochgeladen).")
    print("Passwort gut merken – ohne es lässt sich nichts wiederherstellen!")


if __name__ == "__main__":
    main()
