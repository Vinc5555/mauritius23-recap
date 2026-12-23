// Entschlüsselung im Browser (Web Crypto API) – passend zu encrypt_tiles.py:
// Schlüssel = PBKDF2-SHA256(Passwort, Salt), Dateien = IV (12 Byte) + AES-GCM-Geheimtext

type Meta = { v: number; salt: string; iterations: number };

export async function deriveKey(password: string): Promise<CryptoKey> {
  const meta: Meta = await fetch("c/meta.json").then((r) => {
    if (!r.ok) throw new Error("meta.json fehlt");
    return r.json();
  });
  const salt = Uint8Array.from(atob(meta.salt), (c) => c.charCodeAt(0));
  const base = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(password),
    "PBKDF2",
    false,
    ["deriveKey"]
  );
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt, iterations: meta.iterations },
    base,
    { name: "AES-GCM", length: 256 },
    true, // exportierbar, damit "auf diesem Gerät merken" funktioniert
    ["decrypt"]
  );
}

export async function decrypt(key: CryptoKey, data: ArrayBuffer): Promise<ArrayBuffer> {
  const iv = data.slice(0, 12);
  // Falsches Passwort -> AES-GCM-Prüfsumme stimmt nicht -> Fehler
  return crypto.subtle.decrypt({ name: "AES-GCM", iv }, key, data.slice(12));
}

export async function fetchDecrypted(key: CryptoKey, url: string, signal?: AbortSignal) {
  const res = await fetch(url, { signal });
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  return decrypt(key, await res.arrayBuffer());
}

// --- "Auf diesem Gerät merken" (nur lokal im Browser) ---
const STORE = "recap-key";

export async function rememberKey(key: CryptoKey) {
  const raw = new Uint8Array(await crypto.subtle.exportKey("raw", key));
  try {
    localStorage.setItem(STORE, btoa(String.fromCharCode(...raw)));
  } catch {
    /* privater Modus o. Ä. – dann eben nicht merken */
  }
}

export async function loadRememberedKey(): Promise<CryptoKey | null> {
  try {
    const b64 = localStorage.getItem(STORE);
    if (!b64) return null;
    const raw = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    return await crypto.subtle.importKey("raw", raw, "AES-GCM", true, ["decrypt"]);
  } catch {
    return null;
  }
}

export function forgetKey() {
  try {
    localStorage.removeItem(STORE);
  } catch {
    /* egal */
  }
}
