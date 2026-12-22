import { useEffect, useRef } from "react";
import OpenSeadragon from "openseadragon";
import type { Layout } from "../types";

type Props = {
  layout: Layout;
  // Gibt den fertigen Viewer nach oben an App weiter,
  // damit z. B. der Home-Knopf ihn steuern kann.
  onReady: (viewer: OpenSeadragon.Viewer) => void;
};

export default function CollageViewer({ layout, onReady }: Props) {
  // useRef: merkt sich das <div>, in das OpenSeadragon zeichnet
  const containerRef = useRef<HTMLDivElement>(null);

  // useEffect: läuft NACH dem ersten Rendern – erst dann gibt es das <div>
  useEffect(() => {
    if (!containerRef.current) return;

    const viewer = OpenSeadragon({
      element: containerRef.current,
      showNavigationControl: false, // eigene Knöpfe statt der Standard-Knöpfe
      showNavigator: false, // Minikarte: später
      visibilityRatio: 1, // Collage kann nicht komplett aus dem Bild geschoben werden
      constrainDuringPan: true,
      minZoomImageRatio: 0.9,
      maxZoomPixelRatio: 2, // max. Zoom: 1 Originalpixel = 2 Bildschirmpixel
      animationTime: 0.8,
      springStiffness: 8,
      gestureSettingsTouch: { pinchRotate: false, flickEnabled: true },
      // Hintergrund (Flagge, Text) zuerst, danach alle Fotos obendrauf
      // (die mitgelieferten Typen kennen diese Schreibweise noch nicht, daher der Cast)
      tileSources: [
        { tileSource: layout.backgroundDzi, x: 0, y: 0, width: 1 },
        ...layout.photos.map((p) => ({ tileSource: p.dzi, x: p.x, y: p.y, width: p.w })),
      ] as unknown as OpenSeadragon.Options["tileSources"],
    });

    viewer.addOnceHandler("open", () => onReady(viewer));

    // Aufräumen, wenn die Komponente verschwindet
    return () => viewer.destroy();
  }, [layout, onReady]);

  return <div ref={containerRef} className="viewer" />;
}
