import type { Analysis, Evaluation, Lexicon, Sample } from "./types";

export const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

/** Two minutes: the free API instance sleeps when idle and can take most of a
 *  minute to wake, so a short client timeout would report a failure that is
 *  really a cold start. */
const TIMEOUT_MS = 120_000;

export class ApiError extends Error {
  status: number;
  retryAfter: number | null;
  constructor(message: string, status: number, retryAfter: number | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, signal: controller.signal });
  } catch (caught) {
    if (caught instanceof DOMException && caught.name === "AbortError") {
      throw new ApiError(
        "The API did not answer within two minutes. It sleeps when idle, so try again and it should be awake.",
        0,
      );
    }
    throw new ApiError("The API could not be reached. Check the connection and try again.", 0);
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let retryAfter: number | null = null;
    try {
      const body = (await response.json()) as { error?: string; retry_after?: number };
      if (body?.error) message = body.error;
      if (typeof body?.retry_after === "number") retryAfter = body.retry_after;
    } catch {
      /* non-JSON body */
    }
    if (response.status === 429 && retryAfter !== null) {
      message = `${message} Try again in ${Math.max(1, Math.ceil(retryAfter))} seconds.`;
    }
    throw new ApiError(message, response.status, retryAfter);
  }
  return (await response.json()) as T;
}

export function analyze(input: {
  resumeFile: File | null;
  resumeText: string;
  jdFile: File | null;
  jdText: string;
}): Promise<Analysis> {
  const form = new FormData();
  if (input.resumeFile) form.append("resume_file", input.resumeFile);
  else form.append("resume_text", input.resumeText);
  if (input.jdFile) form.append("jd_file", input.jdFile);
  else form.append("jd_text", input.jdText);
  return request<Analysis>("/api/analyze", { method: "POST", body: form });
}

export const getEvaluation = () => request<Evaluation>("/api/evaluation");
export const getSample = () => request<Sample>("/api/sample");
export const getLexicon = () => request<Lexicon>("/api/lexicon");
