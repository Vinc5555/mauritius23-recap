# Urlaub Recap – Zoom-Collage

Affinity-Collage → Website, auf der man bis in Originalqualität reinzoomen kann.

```
recap/
├─ pipeline/
│  ├─ svg_gerippe.py        SVG ohne Fotos (zum Prüfen durch Claude)
│  └─ build_collage.py      SVG → Kacheln + layout.json (läuft lokal)
└─ viewer/                  React-Website (Vite + OpenSeadragon)
   ├─ public/collage/       hier landen die Kacheln
   └─ src/components/       Viewer + deine 2 Übungen
```

## Heute Abend – Schritt für Schritt

Den Ordner `recap` z. B. nach `E:\Bilder\mauritius\recap` entpacken.
Alle Befehle im **Anaconda Prompt**.

### 0. Einmalig installieren
```
pip install "pyvips[binary]"
node -v
```
`node -v` sollte v20 oder höher zeigen, sonst von nodejs.org installieren.

### 1. Gerippe prüfen (5 Min.)
```
python E:\Bilder\mauritius\recap\pipeline\svg_gerippe.py "E:\Bilder\mauritius\mauritius_collage.svg"
```
→ `..._gerippe.svg` und `..._bilder.csv` an Claude schicken.

### 2. Kacheln erzeugen (15–45 Min., läuft allein)
```
python E:\Bilder\mauritius\recap\pipeline\build_collage.py "E:\Bilder\mauritius\mauritius_collage.svg" "E:\Bilder\mauritius\recap\viewer\public"
```
Die Kacheln landen direkt in `viewer\public\collage`.
Am Ende steht die Größe. Über 900 MB → mit `--qualitaet 82` wiederholen.

### 3. Lokal ansehen
```
cd E:\Bilder\mauritius\recap\viewer
npm install
npm run dev
```
→ Link im Terminal öffnen (http://localhost:5173).

### 4. Übungen (je ~15 Min.)
- `src/components/HomeButton.tsx`
- `src/components/FullscreenButton.tsx`

Anleitung steht oben in den Dateien. Lösungen: `LOESUNGEN.md`.
Speichern → die Seite aktualisiert sich von selbst.

### 5. Online stellen (GitHub Pages)
1. Auf github.com ein neues **öffentliches** Repo anlegen, z. B. `mauritius-recap` (ohne README).
2. Im Ordner `recap`:
   ```
   git init
   git add .
   git commit -m "Mauritius Recap v1"
   git branch -M main
   git remote add origin https://github.com/Vinc5555/mauritius-recap.git
   git push -u origin main
   ```
3. Website hochladen:
   ```
   cd viewer
   npm run deploy
   ```
4. Auf GitHub: **Settings → Pages → Branch: `gh-pages`** → Save.
5. Nach 1–2 Min. läuft sie unter `https://vinc5555.github.io/mauritius-recap/`

Die Kacheln landen nur im Branch `gh-pages`, nicht doppelt im Haupt-Repo.
Die Seite ist per `noindex` und `robots.txt` aus Suchmaschinen ausgeschlossen,
das Repo selbst ist aber öffentlich einsehbar.

## Nächste Reise
Collage in Affinity bauen → SVG exportieren (Downsampling aus, JPEG-Qualität 98,
Raster-DPI 1200) → Schritte 2–5 wiederholen, z. B. in einem neuen Repo.
