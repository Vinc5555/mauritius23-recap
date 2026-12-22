// ÜBUNG 1 – Home-Knopf (ca. 15 Min.)
//
// Ziel: Ein runder Knopf unten rechts. Klick -> zurück zur Gesamtansicht.
//
// 1. Die Komponente bekommt eine Funktion als Prop: onClick
//    -> Typ dafür: type Props = { onClick: () => void }
// 2. Gib ein <button> zurück mit className="round-button"
//    und dem Zeichen ⌂ (oder einem SVG-Icon) als Inhalt.
// 3. Hänge onClick an den Button.
// 4. Denk an aria-label="Gesamtansicht" für Screenreader.
//
// In App.tsx ist der Knopf schon eingebaut – sobald diese Datei fertig ist,
// funktioniert er. Lösung: LOESUNGEN.md

type Props = { onClick: () => void };

export default function HomeButton(_props: Props) {
  return null; // <- hier deinen Button zurückgeben
}
