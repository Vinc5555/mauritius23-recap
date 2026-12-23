import { useCallback, useEffect, useState } from "react";
import type OpenSeadragon from "openseadragon";
import CollageViewer from "./components/CollageViewer";
import HomeButton from "./components/HomeButton";
import FullscreenButton from "./components/FullscreenButton";
import PasswordGate from "./components/PasswordGate";
import { decrypt, forgetKey, loadRememberedKey } from "./crypto";
import type { CollageIndex } from "./types";

type Unlocked = { key: CryptoKey; index: CollageIndex };

export default function App() {
  const [unlocked, setUnlocked] = useState<Unlocked | null>(null);
  const [checking, setChecking] = useState(true);
  const [viewer, setViewer] = useState<OpenSeadragon.Viewer | null>(null);

  // Beim Start: gibt es einen gemerkten Schlüssel auf diesem Gerät?
  useEffect(() => {
    (async () => {
      const key = await loadRememberedKey();
      if (key) {
        try {
          const data = await fetch("c/index.bin").then((r) => r.arrayBuffer());
          const index = JSON.parse(new TextDecoder().decode(await decrypt(key, data)));
          setUnlocked({ key, index });
        } catch {
          forgetKey(); // z. B. neues Passwort -> alten Schlüssel vergessen
        }
      }
      setChecking(false);
    })();
  }, []);

  // useCallback: dieselbe Funktion bei jedem Rendern -> Viewer wird nicht neu gebaut
  const handleReady = useCallback((v: OpenSeadragon.Viewer) => setViewer(v), []);
  const handleUnlock = useCallback((key: CryptoKey, index: CollageIndex) => setUnlocked({ key, index }), []);

  if (checking) return <p className="message">Lädt …</p>;
  if (!unlocked) return <PasswordGate onUnlock={handleUnlock} />;

  return (
    <>
      <CollageViewer index={unlocked.index} cryptoKey={unlocked.key} onReady={handleReady} />
      <div className="controls">
        <FullscreenButton />
        <HomeButton onClick={() => viewer?.viewport.goHome()} />
      </div>
      <p className="hint">Zum Entdecken reinzoomen</p>
    </>
  );
}
