import { useState, type FormEvent } from "react";
import { decrypt, deriveKey, rememberKey } from "../crypto";
import type { CollageIndex } from "../types";

type Props = {
  onUnlock: (key: CryptoKey, index: CollageIndex) => void;
};

export default function PasswordGate({ onUnlock }: Props) {
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const key = await deriveKey(password);
      const data = await fetch("c/index.bin").then((r) => r.arrayBuffer());
      const index: CollageIndex = JSON.parse(new TextDecoder().decode(await decrypt(key, data)));
      if (remember) await rememberKey(key);
      onUnlock(key, index);
    } catch {
      setError("Passwort falsch.");
      setBusy(false);
    }
  }

  return (
    <form className="gate" onSubmit={handleSubmit}>
      <h1>Mauritius 2023</h1>
      <p>Bitte Passwort eingeben</p>
      <input
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        autoFocus
        autoComplete="current-password"
        aria-label="Passwort"
      />
      <label className="remember">
        <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
        Auf diesem Gerät merken
      </label>
      <button type="submit" disabled={busy || !password}>
        {busy ? "Öffne …" : "Öffnen"}
      </button>
      <p className="error" role="alert">{error}</p>
    </form>
  );
}
