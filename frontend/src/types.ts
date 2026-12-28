export interface PublicConfig {
  live_enabled: boolean;
  credentials_configured: boolean;
  offline_fallback: boolean;
  mode: "LIVE" | "OFFLINE_FALLBACK";
  model_label: string;
  flash_model_label: string;
  mayura_languages: string[];
  language_labels: Record<string, string>;
  suspense_voices: Record<string, string>;
  regional_suspense_gaps: string[];
  disclaimer: string;
  coordinator_pin_required: boolean;
  coordinator_pin_default?: boolean;
}

export interface AudioClip {
  file: string;
  url: string;
  source: string;
  model_label: string;
  speaker: string;
  language_code: string;
  request_id: string;
  warnings: string[];
  duration_s: number;
  raw_peak_dbfs: number;
  raw_clipped_samples: number;
  raw_clipped_runs: number;
  max_clipped_run: number;
  true_peak_dbtp: number;
  mastered_peak_dbtp: number;
  mastered_lufs: number;
  cough_detected: boolean | null;
  cough_evidence: string[];
  duration_delta_s: number | null;
  latency_ms: number;
  tags_used: string[];
  prompt_text: string;
}

export interface DrillAudioByLang {
  [lang: string]: {
    panic?: AudioClip;
    flash?: AudioClip;
    dispatcher?: AudioClip;
  };
}

export interface Drill {
  id: string;
  title: string;
  title_hi: string;
  subtitle: string;
  hazard_tags: string[];
  languages: string[];
  voices: Record<string, { suspense: string; dispatcher: string; flash: string; debrief: string }>;
  panic_prompts: Record<string, string>;
  flash_prompts: Record<string, string>;
  dispatcher_cues: Record<string, string>;
  hazards: string[];
  critical_dos: string[];
  critical_donts: string[];
  secondary_dos: string[];
  actions: string[];
  safe_actions?: string[];
  unsafe_actions?: string[];
  rule_hash: string;
  audio: DrillAudioByLang;
  alert_prompts?: Record<string, string>;
  alert?: { url?: string; duration_s?: number } | null;
  disclaimer: string;
}

export interface BBoxRegion {
  field: string;
  index?: number;
  path?: string;
  text: string;
  bbox_norm: [number, number, number, number];
  confidence?: number | null;
  page_num?: number | null;
}

export interface NegationWarning {
  field: string;
  index: number;
  text: string;
  reason: string;
}

export interface ReasonedHint {
  rule: string;
  hint: string;
}

export interface ReasonedRules {
  source?: string;
  model?: string;
  request_id?: string;
  latency_ms?: number;
  hints?: ReasonedHint[];
  added_hazards?: number;
  added_dos?: number;
  added_donts?: number;
}

export interface Poster {
  id: string;
  session_id: string;
  title: string;
  language_code: string;
  source_image_url: string | null;
  source_filename: string | null;
  status: "UNVERIFIED" | "VERIFIED";
  hazards: string[];
  critical_dos: string[];
  critical_donts: string[];
  bbox_regions: BBoxRegion[];
  negation_warnings: NegationWarning[];
  rule_hash: string | null;
  verified_by: string | null;
  extract_meta: Record<string, unknown>;
  reasoned_rules?: ReasonedRules | null;
  audio: Record<string, unknown>;
  image_url: string | null;
  image_data_url?: string | null;
  created_at: string;
  updated_at: string;
}

export interface BacktrackDiff {
  raw_transcript: string;
  cleaned_text: string;
  ops: Array<{ type: string; raw: string[]; cleaned: string[] }>;
  removed_words: string[];
  added_words: string[];
  removed_count: number;
  added_count: number;
  changed: boolean;
  summary: string;
}

export interface BlockHit {
  rule_id: string;
  matched_text: string;
  explanation: string;
  hint?: string;
}

export interface DictateMeta {
  degraded?: string | null;
  fallback_used?: string | null;
  request_id?: string | null;
  fallback_request_id?: string | null;
  corrections?: Array<Record<string, unknown>> | null;
  language_code?: string | null;
  latency_ms?: number | null;
  error?: string | null;
  fallback?: string | null;
}

export interface Feedback {
  headline: string;
  spoken_text: string;
  text: string;
  hint: string;
  matched_steps: string[];
  missing_steps: string[];
  session_complete: boolean;
  next_action: "end" | "retry";
  audio_url: string | null;
  audio_data_url?: string | null;
  translated: boolean;
  ttfa_ms: number | null;
  language_code: string;
}

export interface RespondResult {
  run_id: string;
  verdict: "SAFE_CORRECT" | "PARTIAL" | "CRITICAL_HAZARD" | "TIMED_OUT";
  choice: string;
  prob: number;
  source: string;
  deterministic_block_hit: boolean;
  block_hits: BlockHit[];
  raw_transcript: string;
  cleaned_text: string;
  final_action_text: string;
  backtrack_diff: BacktrackDiff;
  feedback?: Feedback;
  debrief: {
    text: string;
    audio_url: string | null;
    audio_data_url?: string | null;
    translated: boolean;
    ttfa_ms: number | null;
    error?: string;
  };
  prism: {
    choice: string | null;
    prob: number | null;
    latency_ms: number | null;
    request_id: string | null;
    overridden_choice: string | null;
    error: string | null;
  };
  dictate: DictateMeta | null;
  rule_hash: string;
  mode_used: string;
  disclaimer: string;
}

export interface StartDrillResponse {
  run_id: string;
  rule_hash: string;
  session_id: string;
  drill: Drill;
  run_token?: string;
  disclaimer: string;
}

export interface StartPosterResponse {
  run_id: string;
  rule_hash: string;
  session_id: string;
  poster: Poster;
  audio: Record<string, unknown>;
  panic_text: string;
  dispatcher_text: string;
  run_token?: string;
  poster_token?: string;
  disclaimer: string;
}

export interface TelemetryPayload {
  generated_at: string;
  model_label: string;
  flash_model_label: string;
  spike_decision: string | null;
  spike_gates: Record<string, boolean> | null;
  cough_yield: Record<string, unknown>;
  cough_takes: Array<Record<string, unknown>>;
  cough_controls: Array<Record<string, unknown>>;
  cough_only: Array<Record<string, unknown>>;
  short_calibration: Array<Record<string, unknown>>;
  clipping_rows: Array<Record<string, unknown>>;
  dictate_probes: Array<Record<string, unknown>>;
  prism_probes: Array<Record<string, unknown>>;
  extract_probes: Array<Record<string, unknown>>;
  mayura_probes: Array<Record<string, unknown>>;
  probe: Record<string, unknown>;
  spike_b: Record<string, unknown>;
  regional_parity: Array<{
    language_code: string;
    language: string;
    suspense_voice: string | null;
    suspense_available: boolean;
    fallback_voice: string | null;
    fallback_model: string | null;
    note: string;
  }>;
  regional_suspense_gaps: string[];
  db_counts: Record<string, number>;
  db_telemetry: Array<Record<string, unknown>>;
  live_telemetry_count?: number;
  seeded_telemetry_count?: number;
  disclaimer: string;
}

export interface AuditRow {
  id: number;
  run_id: string | null;
  poster_id: string | null;
  session_id: string | null;
  actor_role: string;
  event_type: string;
  rule_hash_checked: string | null;
  prev_state: string | null;
  new_state: string | null;
  detail: Record<string, unknown>;
  created_at: string;
}
