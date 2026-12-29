import { fileURLToPath } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  base: "./", // relative links work at any address, also in a subfolder of github.io
  plugins: [react()],
  build: {
    outDir: fileURLToPath(new URL("../site", import.meta.url)),
    emptyOutDir: true,
    chunkSizeWarningLimit: 900, // kB before compression: React and Astryx together, which every page needs
    license: { fileName: "licenses.md" }, // the licences of React, Astryx and the icons ask for their text to go along
  },
});
