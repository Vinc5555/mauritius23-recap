// So sieht layout.json aus, die das Python-Skript erzeugt.
// Positionen sind relativ zur Breite der Collage (Breite = 1).
export type Photo = {
  id: string;
  dzi: string;
  x: number;
  y: number;
  w: number;
  h: number;
  px: [number, number];
};

export type Layout = {
  width: number;
  height: number;
  background: string;
  backgroundDzi: string;
  photos: Photo[];
};

// Inhalt von c/index.bin (verschlüsselt): Layout + Pixelgrößen aller Kachelpyramiden
export type CollageIndex = {
  layout: Layout;
  sizes: Record<string, [number, number]>;
  tileSize: number;
  overlap: number;
};
