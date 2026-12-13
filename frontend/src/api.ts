import type { Analysis, Evaluation, Sample } from "./types";

export const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, init);
  } catch {
    throw new ApiError("The API could not be reached. Check the connection and try again.", 0);
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { error?: string };
      if (body?.error) message = body.error;
    } catch {
      /* non-JSON body */
    }
    throw new ApiError(message, response.status);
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
