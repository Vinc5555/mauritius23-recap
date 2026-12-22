import { useCallback, useEffect, useState } from "react";
import type OpenSeadragon from "openseadragon";
import CollageViewer from "./components/CollageViewer";
import HomeButton from "./components/HomeButton";
import FullscreenButton from "./components/FullscreenButton";
import type { Layout } from "./types";

export default function App() {
  const [layout, setLayout] = useState<Layout | null>(null);
  const [error, setError] = useState(false);
  const [viewer, setViewer] = useState<OpenSeadragon.Viewer | null>(null);

  // layout.json einmal beim Start laden
  useEffect(() => {
    fetch("collage/layout.json")
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setLayout)
      .catch(() => setError(true));
  }, []);

  // useCallback: dieselbe Funktion bei jedem Rendern -> Viewer wird nicht neu gebaut
  const handleReady = useCallback((v: OpenSeadragon.Viewer) => setViewer(v), []);

  if (error) return <p className="message">Collage konnte nicht geladen werden.</p>;
  if (!layout) return <p className="message">Lädt …</p>;

  return (
    <>
      <CollageViewer layout={layout} onReady={handleReady} />
      <div className="controls">
        <FullscreenButton />
        <HomeButton onClick={() => viewer?.viewport.goHome()} />
      </div>
      <p className="hint">Zum Entdecken reinzoomen</p>
    </>
  );
}
