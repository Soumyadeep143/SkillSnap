import { API_BASE } from "./api";

/**
 * Where the documented example points.
 *
 * A loopback address in a section addressed to outside developers is the kind of
 * thing that ships by accident, so this module never produces one. A production
 * build refuses to compile without a public https base (see vite.config.ts), and
 * this function keeps the same promise at runtime: if the configured base or the
 * page's own origin is loopback, it returns a clearly-marked placeholder instead
 * of an address only this machine can reach.
 */
const LOOPBACK = /^(localhost|127\.|0\.0\.0\.0|\[?::1\]?)$/i;

export const API_BASE_PLACEHOLDER = "https://your-api-host";

function hostnameOf(value: string): string {
  try {
    return new URL(value).hostname;
  } catch {
    // A bare host such as "localhost:5000" has no scheme; URL() throws, so treat
    // it as a hostname and let the same test decide.
    return value.replace(/^\/+/, "").split(/[/:]/)[0] ?? "";
  }
}

export function isLoopback(value: string): boolean {
  const trimmed = value.trim();
  if (!trimmed) return true;
  const hostname = hostnameOf(trimmed);
  return LOOPBACK.test(hostname) || hostname.toLowerCase().endsWith(".localhost");
}

export function publicApiBase(): string {
  if (API_BASE && !isLoopback(API_BASE)) return API_BASE.replace(/\/+$/, "");
  const origin = typeof window === "undefined" ? "" : window.location.origin;
  if (origin && !isLoopback(origin)) return origin;
  return API_BASE_PLACEHOLDER;
}
