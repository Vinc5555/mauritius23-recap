import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" = relative Pfade, damit die Seite auch unter
// https://vinc5555.github.io/<repo-name>/ funktioniert
export default defineConfig({
  plugins: [react()],
  base: "./",
});
