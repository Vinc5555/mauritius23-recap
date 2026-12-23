import { useEffect, useRef } from "react";
import OpenSeadragon from "openseadragon";
import { fetchDecrypted } from "../crypto";
import type { CollageIndex } from "../types";

type Props = {
  index: CollageIndex;
  cryptoKey: CryptoKey;
  // Gibt den fertigen Viewer nach oben an App weiter,
  // damit z. B. der Home-Knopf ihn steuern kann.
  onReady: (viewer: OpenSeadragon.Viewer) => void;
};

// Eine Kachelpyramide, deren Kacheln verschlüsselt sind:
// statt sie direkt als Bild zu laden, holen wir die Bytes,
// entschlüsseln sie und geben OpenSeadragon das fertige JPG.
function encryptedSource(index: CollageIndex, id: string, key: CryptoKey) {
  const [w, h] = index.sizes[id];
  const src = new OpenSeadragon.DziTileSource(w, h, index.tileSize, index.overlap, `c/${id}_files/`, "bin");

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const s = src as any;
  s.downloadTileStart = (job: any) => {
    const ctrl = new AbortController();
    job.userData.ctrl = ctrl;
    fetchDecrypted(key, job.src, ctrl.signal)
      .then((buf) => job.finish(new Blob([buf], { type: "image/jpeg" }), null, "rasterBlob"))
      .catch((err) => job.fail(String(err), null));
  };
  s.downloadTileAbort = (job: any) => job.userData.ctrl?.abort();
  return src;
}

export default function CollageViewer({ index, cryptoKey, onReady }: Props) {
  // useRef: merkt sich das <div>, in das OpenSeadragon zeichnet
  const containerRef = useRef<HTMLDivElement>(null);

  // useEffect: läuft NACH dem ersten Rendern – erst dann gibt es das <div>
  useEffect(() => {
    if (!containerRef.current) return;
    const { layout } = index;

    const viewer = OpenSeadragon({
      element: containerRef.current,
      showNavigationControl: false, // eigene Knöpfe statt der Standard-Knöpfe
      showNavigator: false, // Minikarte: später
      visibilityRatio: 1,
      constrainDuringPan: true,
      minZoomImageRatio: 0.9,
      maxZoomPixelRatio: 2, // max. Zoom: 1 Originalpixel = 2 Bildschirmpixel
      animationTime: 0.8,
      springStiffness: 8,
      gestureSettingsTouch: { pinchRotate: false, flickEnabled: true },
      // Hintergrund (Flagge, Text) zuerst, danach alle Fotos obendrauf
      tileSources: [
        { tileSource: encryptedSource(index, "hintergrund", cryptoKey), x: 0, y: 0, width: 1 },
        ...layout.photos.map((p) => ({
          tileSource: encryptedSource(index, p.id, cryptoKey),
          x: p.x,
          y: p.y,
          width: p.w,
        })),
      ] as unknown as OpenSeadragon.Options["tileSources"],
    });

    viewer.addOnceHandler("open", () => onReady(viewer));
    return () => viewer.destroy();
  }, [index, cryptoKey, onReady]);

  return <div ref={containerRef} className="viewer" />;
}
