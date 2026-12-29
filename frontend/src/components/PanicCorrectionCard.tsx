import type { RespondResult } from "../types";
import { buildDiffTokens } from "../lib/panicDiff";
import { CheckIcon, SparklesIcon, VolumeIcon } from "./Icons";

interface Props {
  result: RespondResult;
}

function formatLatency(ms: number | null | undefined): string | null {
  if (typeof ms !== "number" || !Number.isFinite(ms)) return null;
  return ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${Math.round(ms)} ms`;
}

function correctionLabel(item: unknown): string | null {
  if (typeof item === "string") return item.trim() || null;
  if (!item || typeof item !== "object") return null;
  const record = item as Record<string, unknown>;
  const heard =
    typeof record.heard === "string"
      ? record.heard
      : typeof record.original === "string"
        ? record.original
        : null;
  const wrote =
    typeof record.wrote === "string"
      ? record.wrote
      : typeof record.replacement === "string"
        ? record.replacement
        : null;
  if (heard && wrote) return `${heard} → ${wrote}`;
  return wrote ?? heard ?? null;
}

export function PanicCorrectionCard({ result }: Props) {
  const diff = result.backtrack_diff;
  const dictate = result.dictate;
  const raw = (result.raw_transcript || diff?.raw_transcript || "").trim();
  const cleaned = (result.cleaned_text || diff?.cleaned_text || "").trim();
  const finalCall = (result.final_action_text || cleaned).trim();
  if (result.verdict === "TIMED_OUT" || (!raw && !cleaned && !finalCall)) return null;

  const changed = Boolean(diff?.changed) || (raw !== "" && cleaned !== "" && raw !== cleaned);
  const tokens = buildDiffTokens(diff, raw, cleaned);
  const corrections = Array.isArray(dictate?.corrections) ? dictate?.corrections ?? [] : [];
  const correctionLabels = corrections
    .map(correctionLabel)
    .filter((label): label is string => Boolean(label));
  const latency = formatLatency(dictate?.latency_ms);
  const requestId = typeof dictate?.request_id === "string" ? dictate.request_id : null;
  const degraded = dictate?.degraded ?? null;
  const fallbackUsed = dictate?.fallback_used ?? null;
  const hasDictate = Boolean(dictate && !dictate.error);
  const dictateFallback = Boolean(dictate?.error || dictate?.fallback);

  return (
    <section className="panic-card" aria-label="Dictate transcript vs cleaned text">
      <div className="panic-head">
        <div className="panic-title">
          <SparklesIcon size={15} /> Panic Self-Correction (Dictate)
        </div>
        <span className={`pill ${changed ? "amber" : "gray"}`}>
          {changed ? "Cleaned text differs" : "No text change"}
        </span>
      </div>
      <p className="panic-sub">
        {changed
          ? "Sarvam Dictate returned a cleaned text that differs from the raw transcript. Cleanup is not guaranteed — compare both before acting."
          : hasDictate
            ? "Sarvam Dictate returned the same raw transcript and cleaned text — no self-correction was removed."
            : "Typed or one-tap call — no spoken transcript to compare."}
      </p>

      {changed ? (
        <div className="panic-diff">
          <div className="diff-label">Dictate transcript → cleaned text</div>
          <p className="diff-text">
            {tokens.map((token, index) =>
              token.kind === "removed" ? (
                <span key={index} className="diff-del">
                  {token.text}{" "}
                </span>
              ) : token.kind === "added" ? (
                <span key={index} className="diff-ins">
                  {token.text}{" "}
                </span>
              ) : (
                <span key={index}>{token.text} </span>
              ),
            )}
          </p>
          <div className="panic-legend">
            <span>
              <span className="diff-del">struck</span> = removed in cleaned text
            </span>
            <span>
              <span className="diff-ins">highlighted</span> = added in cleaned text
            </span>
          </div>
        </div>
      ) : null}

      {changed ? (
        <div className="panic-raw-grid">
          <div>
            <div className="diff-label">Dictate transcript (raw)</div>
            <p className="panic-raw">{raw || "—"}</p>
          </div>
          <div>
            <div className="diff-label">Cleaned text — confirm before acting</div>
            <p className="panic-raw">{cleaned || "—"}</p>
          </div>
        </div>
      ) : null}

      <div className="final-call">
        <div className="diff-label">
          <CheckIcon size={12} /> Final call checked against the SOP
        </div>
        <p>{finalCall}</p>
      </div>

      <div className="panic-meta">
        {hasDictate ? (
          <span className="pill blue">
            <VolumeIcon size={11} /> Sarvam Dictate
          </span>
        ) : null}
        {latency ? <span className="pill gray">Dictate {latency}</span> : null}
        {requestId ? (
          <span className="pill gray mono panic-req" title={requestId}>
            request_id {requestId}
          </span>
        ) : null}
        {degraded ? (
          <span className="pill amber">
            degraded: {String(degraded)}
            {fallbackUsed ? " → Saaras v4 fallback" : " → fallback"}
          </span>
        ) : null}
        {correctionLabels.length ? (
          <span className="pill gray">vocabulary corrections: {correctionLabels.length}</span>
        ) : null}
        {dictateFallback ? <span className="pill amber">Dictate fallback: client transcript</span> : null}
        {!hasDictate && !dictateFallback && result.mode_used === "OFFLINE_FALLBACK" ? (
          <span className="pill gray">Offline demo</span>
        ) : null}
      </div>

      {correctionLabels.length ? (
        <div className="panic-corrections">
          <span className="diff-label">Vocabulary corrections (not backtracks)</span>
          <ul>
            {correctionLabels.map((label, index) => (
              <li key={`${index}-${label}`}>{label}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
