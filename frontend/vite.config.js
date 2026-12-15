import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// Vant declares its icon font as a data: URL with a CDN fallback, both blocked by the page CSP (no font-src);
// drop that declaration so only the same-origin copy declared in src/mobile/styles.css is used.
const vantIconFont = {
  name: "vant-icon-font",
  enforce: "pre",
  transform(code, id) {
    if (!/node_modules[\\/]vant[\\/].*\.css$/.test(id)) return null;
    return { code: code.replace(/@font-face\s*\{[^}]*vant-icon[^}]*\}/g, ""), map: null };
  },
};

// The FastAPI app serves the build from app/static, with "/" returning index.html and "/m/" m/index.html.
export default defineConfig({
  plugins: [vue(), vantIconFont],
  base: "/static/",
  build: {
    outDir: fileURLToPath(new URL("../app/static", import.meta.url)),
    emptyOutDir: true,
    chunkSizeWarningLimit: 1500,
    // The server CSP allows same-origin images only, so assets must not become data: URLs.
    assetsInlineLimit: 0,
    rollupOptions: {
      // index.html is the desktop pages at "/", m/index.html the mobile pages at "/m/".
      input: {
        web: fileURLToPath(new URL("./index.html", import.meta.url)),
        mobile: fileURLToPath(new URL("./m/index.html", import.meta.url)),
      },
      output: {
        // Each entry loads only its own component library: Vue is shared, the other packages serve TDesign.
        codeSplitting: {
          groups: [
            // Loaded on demand by the login page.
            { name: "wecom", test: /node_modules[\\/]@wecom[\\/]/, priority: 4 },
            { name: "vue", test: /node_modules[\\/](vue|@vue|vue-router)[\\/]/, priority: 3 },
            { name: "vant", test: /node_modules[\\/](vant|@vant)[\\/]/, priority: 2 },
            { name: "tdesign", test: /node_modules[\\/]/, priority: 1 },
          ],
        },
      },
    },
  },
  server: {
    proxy: { "/api": "http://127.0.0.1:8000", "/health": "http://127.0.0.1:8000" },
  },
});
