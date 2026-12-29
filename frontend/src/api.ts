import type {
  AuditRow,
  Drill,
  Poster,
  PublicConfig,
  RespondResult,
  StartDrillResponse,
  StartPosterResponse,
  TelemetryPayload,
} from "./types";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(url, options);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (body?.detail) detail = JSON.stringify(body.detail);
    } catch {
      // keep default detail
    }
    throw new ApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

function sessionHeaders(sessionId?: string | null): Record<string, string> {
  return sessionId ? { "X-Session-Id": sessionId } : {};
}

export async function getConfig(): Promise<PublicConfig> {
  return request<PublicConfig>("/api/config");
}

export async function getDrills(): Promise<{ drills: Drill[]; disclaimer: string }> {
  return request<{ drills: Drill[]; disclaimer: string }>("/api/drills");
}

export async function createSession(previousSessionId?: string | null): Promise<{
  session_id: string;
  rotated_from: string | null;
  audit_count: number;
  telemetry_count: number;
}> {
  return request("/api/sessions/new", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ previous_session_id: previousSessionId ?? null }),
  });
}

export async function startDrill(
  drillId: string,
  sessionId: string | null,
  languageCode?: string,
): Promise<StartDrillResponse> {
  return request<StartDrillResponse>(`/api/drills/${drillId}/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...sessionHeaders(sessionId) },
    body: JSON.stringify({ session_id: sessionId, language_code: languageCode ?? null }),
  });
}

export async function startPosterDrill(
  posterId: string,
  sessionId: string | null,
  posterToken?: string | null,
): Promise<StartPosterResponse> {
  return request<StartPosterResponse>(`/api/posters/${posterId}/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...sessionHeaders(sessionId) },
    body: JSON.stringify({ session_id: sessionId, poster_token: posterToken ?? null }),
  });
}

export async function respondJson(
  runId: string,
  payload: {
    rule_hash: string;
    action_text?: string;
    raw_transcript?: string;
    response_time_ms: number;
    language_code: string;
    mode?: string;
    run_token?: string;
    poster_token?: string;
  },
): Promise<RespondResult> {
  return request<RespondResult>(`/api/drills/${runId}/respond`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function respondMultipart(
  runId: string,
  payload: {
    rule_hash: string;
    audio: Blob;
    filename: string;
    response_time_ms: number;
    language_code: string;
    duration_ms: number;
    action_text?: string;
    raw_transcript?: string;
    run_token?: string;
    poster_token?: string;
  },
): Promise<RespondResult> {
  const form = new FormData();
  form.append("rule_hash", payload.rule_hash);
  form.append("audio", payload.audio, payload.filename);
  form.append("response_time_ms", String(payload.response_time_ms));
  form.append("language_code", payload.language_code);
  form.append("duration_ms", String(payload.duration_ms));
  if (payload.action_text) form.append("action_text", payload.action_text);
  if (payload.raw_transcript) form.append("raw_transcript", payload.raw_transcript);
  if (payload.run_token) form.append("run_token", payload.run_token);
  if (payload.poster_token) form.append("poster_token", payload.poster_token);
  return request<RespondResult>(`/api/drills/${runId}/respond`, {
    method: "POST",
    body: form,
  });
}

export async function timeoutDrill(
  runId: string,
  ruleHash: string,
  runToken?: string | null,
  posterToken?: string | null,
  languageCode?: string,
): Promise<{
  run_id: string;
  verdict: string;
  debrief: { text: string; audio_url: string | null; translated?: boolean; ttfa_ms?: number | null };
  feedback?: import("./types").Feedback;
}> {
  return request(`/api/drills/${runId}/timeout`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      rule_hash: ruleHash,
      run_token: runToken ?? null,
      poster_token: posterToken ?? null,
      language_code: languageCode ?? null,
    }),
  });
}

export async function uploadPoster(
  file: File,
  sessionId: string | null,
  languageCode: string,
): Promise<{ poster: Poster; session_id: string; poster_token?: string }> {
  const form = new FormData();
  form.append("file", file);
  form.append("language_code", languageCode);
  if (sessionId) form.append("session_id", sessionId);
  return request("/api/posters/upload", { method: "POST", body: form });
}

export async function verifyPoster(
  posterId: string,
  payload: {
    hazards: string[];
    critical_dos: string[];
    critical_donts: string[];
    verified_by: "trainee" | "coordinator";
    coordinator_pin?: string;
    confirmed: boolean;
    language_code?: string;
    poster_token?: string;
  },
): Promise<{
  poster: Poster;
  audio: Record<string, unknown>;
  rule_hash: string;
  poster_token?: string;
}> {
  return request(`/api/posters/${posterId}/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function updatePosterRules(
  posterId: string,
  payload: {
    hazards: string[];
    critical_dos: string[];
    critical_donts: string[];
    coordinator_pin: string;
    poster_token?: string;
  },
): Promise<{ poster: Poster; audio?: Record<string, unknown>; rule_hash: string; poster_token?: string }> {
  return request(`/api/posters/${posterId}/rules`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function getTelemetry(): Promise<TelemetryPayload> {
  return request<TelemetryPayload>("/api/telemetry");
}

export async function getAudit(): Promise<{ rows: AuditRow[] }> {
  return request<{ rows: AuditRow[] }>("/api/audit");
}

export async function getBetaFeedbackMarkdown(): Promise<string> {
  const response = await fetch("/api/beta-feedback.md");
  if (!response.ok) throw new ApiError(response.status, "Could not export BETA_FEEDBACK.md");
  return response.text();
}
