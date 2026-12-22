// So sieht layout.json aus, die das Python-Skript erzeugt.
// Positionen sind relativ zur Breite der Collage (Breite = 1).
export type Photo = {
  id: string;
  dzi: string; // Pfad zur Kachelpyramide
  x: number;
  y: number;
  w: number;
  h: number;
  px: [number, number]; // Originalpixel des sichtbaren Ausschnitts
};

export type Layout = {
  width: number;
  height: number;
  background: string;
  backgroundDzi: string;
  photos: Photo[];
};
