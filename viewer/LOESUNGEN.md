# Lösungen zu den Übungen

Erst selbst probieren! 🙂

## Übung 1 – HomeButton.tsx

```tsx
type Props = { onClick: () => void };

export default function HomeButton({ onClick }: Props) {
  return (
    <button className="round-button" onClick={onClick} aria-label="Gesamtansicht">
      ⌂
    </button>
  );
}
```

## Übung 2 – FullscreenButton.tsx

```tsx
import { useEffect, useState } from "react";

export default function FullscreenButton() {
  const [isFull, setIsFull] = useState(false);

  useEffect(() => {
    const update = () => setIsFull(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", update);
    return () => document.removeEventListener("fullscreenchange", update);
  }, []);

  const toggle = () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen();
    else document.exitFullscreen();
  };

  return (
    <button className="round-button" onClick={toggle} aria-label={isFull ? "Vollbild beenden" : "Vollbild"}>
      {isFull ? "⤡" : "⤢"}
    </button>
  );
}
```
