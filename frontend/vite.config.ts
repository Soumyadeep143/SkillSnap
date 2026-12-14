import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

/**
 * A public base is an https URL that is not this machine. Anything else would
 * put an address outside developers cannot reach into the documented example on
 * the page, so a production build refuses to compile rather than shipping it.
 */
function isPublicApiBase(value: string): boolean {
  if (!value) return false;
  let url: URL;
  try {
    url = new URL(value);
  } catch {
    return false;
  }
  if (url.protocol !== "https:") return false;
  const hostname = url.hostname.toLowerCase();
  if (/^(localhost|127\.|0\.0\.0\.0|\[?::1\]?)$/.test(hostname)) return false;
  return !hostname.endsWith(".localhost");
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  const apiBase = (env.VITE_API_BASE_URL ?? "").trim();

  // mode "production" is what `npm run build` uses, and what Vercel runs.
  // `npm run build:local` builds the same app in a different mode, for
  // same-origin verification against a local API, and is exempt on purpose.
  if (mode === "production" && !isPublicApiBase(apiBase)) {
    throw new Error(
      [
        "",
        "VITE_API_BASE_URL must be a public https URL for a production build.",
        `  got: ${apiBase || "(empty)"}`,
        "",
        "A loopback or empty base would print an address outside developers cannot reach",
        "in the example on the page. Set VITE_API_BASE_URL, for example",
        "  VITE_API_BASE_URL=https://skillsnap-api-wgei.onrender.com npm run build",
        "For a same-origin build against a local API, use `npm run build:local`.",
        "",
      ].join("\n"),
    );
  }

  return {
    plugins: [react()],
    server: { port: 5174, proxy: { "/api": { target: "http://127.0.0.1:5000", changeOrigin: true } } },
    build: { outDir: "dist", sourcemap: false },
  };
});
