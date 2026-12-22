// ÜBUNG 2 – Vollbild-Knopf (ca. 15 Min.)  –> lernst: useState
//
// Ziel: Knopf schaltet Vollbild an/aus und zeigt das passende Symbol.
//
// 1. import { useState, useEffect } from "react";
// 2. const [isFull, setIsFull] = useState(false);
// 3. Beim Klick:
//      if (!document.fullscreenElement) document.documentElement.requestFullscreen();
//      else document.exitFullscreen();
// 4. useEffect: auf das Event "fullscreenchange" hören und
//      setIsFull(!!document.fullscreenElement) setzen
//    (so stimmt das Symbol auch, wenn man mit ESC rausgeht).
//    Nicht vergessen: removeEventListener im Aufräum-Return.
// 5. Symbol: isFull ? "⤡" : "⤢"
//
// Lösung: LOESUNGEN.md

export default function FullscreenButton() {
  return null; // <- hier deinen Button zurückgeben
}
