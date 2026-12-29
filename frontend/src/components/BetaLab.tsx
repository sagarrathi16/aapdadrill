import { useState } from "react";
import { getBetaFeedbackMarkdown } from "../api";
import { telemetrySource, telemetrySourceLabel } from "../lib/telemetry";
import type { AuditRow, TelemetryPayload } from "../types";
import {
  ActivityIcon,
  AlertTriangleIcon,
  CheckCircleIcon,
  DownloadIcon,
  FlaskIcon,
  InfoIcon,
  RefreshIcon,
  ShieldCheckIcon,
  XIcon,
} from "./Icons";

interface Props {
  open: boolean;
  onClose: () => void;
  telemetry: TelemetryPayload | null;
  audit: AuditRow[];
  loading: boolean;
  onRefresh: () => void;
  onToast: (message: string) => void;
}

type TabKey = "cough" | "clipping" | "dictate" | "prism" | "parity" | "audit";

const TABS: Array<{ key: TabKey; label: string }> = [
  { key: "cough", label: "Cough yield" },
  { key: "clipping", label: "Clipping matrix" },
  { key: "dictate", label: "Dictate recovery" },
  { key: "prism", label: "Prism & Extract" },
  { key: "parity", label: "Regional parity" },
  { key: "audit", label: "Audit & telemetry" },
];

function num(value: unknown, digits = 1): string {
  if (typeof value === "number" && Number.isFinite(value)) return value.toFixed(digits);
  return "—";
}

function shortId(value: unknown): string {
  if (typeof value !== "string" || !value) return "—";
  return value.length > 22 ? `${value.slice(0, 22)}…` : value;
}

function asString(value: unknown, fallback = "—"): string {
  if (typeof value === "string" && value) return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return fallback;
}

function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : {};
}

function SeededBanner() {
  return (
    <div className="lab-note">
      <span className="pill amber">Seeded spike fixtures</span> Captured during the Dec 26–28 spike and
      bundled in <span className="mono">data/fixtures/drills.json</span>; not live calls from this
      instance.
    </div>
  );
}

export function BetaLab({ open, onClose, telemetry, audit, loading, onRefresh, onToast }: Props) {
  const [tab, setTab] = useState<TabKey>("cough");
  const [exporting, setExporting] = useState(false);

  if (!open) return null;

  const cough = asRecord(telemetry?.cough_yield);
  const takes = asArray(telemetry?.cough_takes);
  const controls = asArray(telemetry?.cough_controls);
  const coughOnly = asArray(telemetry?.cough_only);
  const shortCal = asArray(telemetry?.short_calibration);
  const clipping = asArray(telemetry?.clipping_rows);
  const dictate = asArray(telemetry?.dictate_probes);
  const prism = asArray(telemetry?.prism_probes);
  const extract = asArray(telemetry?.extract_probes);
  const mayura = asArray(telemetry?.mayura_probes);
  const parity = telemetry?.regional_parity ?? [];
  const dbCounts = telemetry?.db_counts ?? {};
  const dbTelemetry = asArray(telemetry?.db_telemetry);
  const gates = telemetry?.spike_gates ?? {};

  const handleExport = async () => {
    setExporting(true);
    try {
      const md = await getBetaFeedbackMarkdown();
      const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "BETA_FEEDBACK.md";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      onToast("BETA_FEEDBACK.md exported.");
    } catch {
      onToast("Could not export BETA_FEEDBACK.md.");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Beta Feedback Lab" onClick={onClose}>
      <div className="modal" onClick={(event) => event.stopPropagation()}>
        <div className="modal-head">
          <div className="modal-title">
            <div className="upload-icon" style={{ width: 40, height: 40, borderRadius: 12 }}>
              <FlaskIcon size={20} />
            </div>
            <div>
              <h2>Beta Feedback Lab</h2>
              <p>
                Seeded spike fixtures + live rows from this instance ·{" "}
                {telemetry?.model_label ?? "Sarvam's latest TTS model"} vs{" "}
                {telemetry?.flash_model_label ?? "Bulbul v4 Flash"}
              </p>
            </div>
          </div>
          <div className="modal-head-actions">
            <button className="btn btn-secondary btn-sm" onClick={onRefresh} disabled={loading}>
              {loading ? <span className="spinner" /> : <RefreshIcon size={14} />}
              Refresh
            </button>
            <button className="btn btn-primary btn-sm" onClick={handleExport} disabled={exporting}>
              {exporting ? <span className="spinner" /> : <DownloadIcon size={14} />}
              Export BETA_FEEDBACK.md
            </button>
            <button className="icon-btn" onClick={onClose} aria-label="Close Beta Lab">
              <XIcon size={18} />
            </button>
          </div>
        </div>

        <div className="tabs" role="tablist">
          {TABS.map((item) => (
            <button
              key={item.key}
              role="tab"
              aria-selected={tab === item.key}
              className={`tab ${tab === item.key ? "active" : ""}`}
              onClick={() => setTab(item.key)}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div className="modal-body">
          {!telemetry ? (
            <div className="loading-block">
              <span className="spinner" /> Loading telemetry…
            </div>
          ) : null}

          {telemetry && tab === "cough" ? (
            <>
              <SeededBanner />
              <div className="lab-grid">
                <div className="lab-card">
                  <div className="stat-value green">
                    {asString(cough.cough_hits, "0")}/{asString(cough.total_takes, "0")}
                  </div>
                  <div className="stat-label">[COUGH] tag presence across multi-take probes</div>
                </div>
                <div className="lab-card">
                  <div className="stat-value saffron">
                    {asString(cough.duration_delta_hits, "0")}/{asString(cough.total_takes, "0")}
                  </div>
                  <div className="stat-label">duration delta vs no-cough controls</div>
                </div>
                <div className="lab-card">
                  <div className="stat-value blue">
                    {asString(cough.breathy_segment_hits, "0")}/{asString(cough.total_takes, "0")}
                  </div>
                  <div className="stat-label">breathy-segment evidence vs controls</div>
                </div>
                <div className="lab-card">
                  <div className="stat-value">
                    {asString(cough.clipped_takes, "0")}/{asString(cough.total_takes, "0")}
                  </div>
                  <div className="stat-label">raw takes hit 0.0 dBFS · mastered to -1.0 dBTP</div>
                </div>
              </div>

              <div className="lab-note">
                <strong>Honest read:</strong> the <span className="mono">[COUGH]</span> tag appeared in{" "}
                {asString(cough.cough_hits, "0")}/{asString(cough.total_takes, "0")} takes, but duration delta
                vs no-cough controls fired in {asString(cough.duration_delta_hits, "0")}/
                {asString(cough.total_takes, "0")} and breathy-segment evidence in{" "}
                {asString(cough.breathy_segment_hits, "0")}/{asString(cough.total_takes, "0")}. Tag presence
                alone is not proof the cough is audible. Isolated <span className="mono">[COUGH]</span>{" "}
                durations: {asArray(cough.cough_only_durations_s).map((v) => `${num(v, 2)}s`).join(", ") || "—"}.
                Short-prompt calibration deltas:{" "}
                {asArray(cough.short_calibration_deltas_s).map((v) => `${num(v, 2)}s`).join(", ") || "—"}.
              </div>

              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Take</th>
                      <th>Voice</th>
                      <th>Lang</th>
                      <th>Tag</th>
                      <th>Evidence</th>
                      <th>Δ vs control</th>
                      <th>Latency</th>
                      <th>Request ID</th>
                    </tr>
                  </thead>
                  <tbody>
                    {takes.map((raw, index) => {
                      const row = asRecord(raw);
                      return (
                        <tr key={index}>
                          <td className="mono">{asString(row.tag)}</td>
                          <td>{asString(row.speaker)}</td>
                          <td>{asString(row.language_code)}</td>
                          <td>
                            {row.cough_detected ? (
                              <span className="pill green">present</span>
                            ) : (
                              <span className="pill red">missing</span>
                            )}
                          </td>
                          <td>{asArray(row.cough_evidence).join(", ") || "—"}</td>
                          <td className="num">{num(row.duration_delta_s, 2)}s</td>
                          <td className="num">{num(row.latency_ms, 0)}ms</td>
                          <td className="mono-break" title={asString(row.request_id)}>
                            {shortId(row.request_id)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="probe-grid">
                <div className="probe-card">
                  <h4>
                    No-cough controls <span className="pill gray">{controls.length} takes</span>
                  </h4>
                  <div className="table-wrap" style={{ marginBottom: 0 }}>
                    <table className="data-table" style={{ minWidth: 420 }}>
                      <thead>
                        <tr>
                          <th>Control</th>
                          <th>Detected</th>
                          <th>Count</th>
                          <th>Request ID</th>
                        </tr>
                      </thead>
                      <tbody>
                        {controls.map((raw, index) => {
                          const row = asRecord(raw);
                          return (
                            <tr key={index}>
                              <td className="mono">{asString(row.tag)}</td>
                              <td>
                                {row.cough_detected ? (
                                  <span className="pill amber">detected</span>
                                ) : (
                                  <span className="pill green">none</span>
                                )}
                              </td>
                              <td className="num">{asString(row.cough_count, "—")}</td>
                              <td className="mono-break">{shortId(row.request_id)}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
                <div className="probe-card">
                  <h4>
                    Isolated [COUGH] <span className="pill gray">{coughOnly.length} takes</span>
                  </h4>
                  <div className="table-wrap" style={{ marginBottom: 0 }}>
                    <table className="data-table" style={{ minWidth: 420 }}>
                      <thead>
                        <tr>
                          <th>Take</th>
                          <th>Duration</th>
                          <th>Raw peak</th>
                          <th>Request ID</th>
                        </tr>
                      </thead>
                      <tbody>
                        {coughOnly.map((raw, index) => {
                          const row = asRecord(raw);
                          return (
                            <tr key={index}>
                              <td className="mono">{asString(row.tag)}</td>
                              <td className="num">{num(row.duration_s, 2)}s</td>
                              <td className="num">{num(row.raw_peak_dbfs, 2)} dBFS</td>
                              <td className="mono-break">{shortId(row.request_id)}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 520 }}>
                  <thead>
                    <tr>
                      <th>Short-prompt calibration</th>
                      <th>Voice</th>
                      <th>With [COUGH]</th>
                      <th>Without</th>
                      <th>Delta</th>
                      <th>Request IDs</th>
                    </tr>
                  </thead>
                  <tbody>
                    {shortCal.map((raw, index) => {
                      const row = asRecord(raw);
                      return (
                        <tr key={index}>
                          <td>{asString(row.language_code)}</td>
                          <td>{asString(row.speaker)}</td>
                          <td className="num">{num(row.with_cough_duration_s, 2)}s</td>
                          <td className="num">{num(row.without_cough_duration_s, 2)}s</td>
                          <td className="num">{num(row.delta_s, 2)}s</td>
                          <td className="mono-break">
                            {shortId(row.with_cough_request_id)} / {shortId(row.without_cough_request_id)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          ) : null}

          {telemetry && tab === "clipping" ? (
            <>
              <SeededBanner />
              <div className="lab-note">
                <strong>Why this matters:</strong> raw <span className="mono">&lt;shout&gt;</span> output
                clips at 0.0 dBFS while the TTS API still returns{" "}
                <span className="mono">warnings: []</span>. We count raw clipped samples per take and master
                every playback clip to -1.0 dBTP. Rows with clipped samples and empty warnings are the blind
                spot this telemetry exists to expose.
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>Voice</th>
                      <th>Lang</th>
                      <th>Take</th>
                      <th>Raw peak</th>
                      <th>Clipped samples</th>
                      <th>Max run</th>
                      <th>Mastered dBTP</th>
                      <th>LUFS</th>
                      <th>Warnings</th>
                      <th>Request ID</th>
                    </tr>
                  </thead>
                  <tbody>
                    {clipping.map((raw, index) => {
                      const row = asRecord(raw);
                      const clipped = Number(row.raw_clipped_samples ?? 0);
                      const warnings = asArray(row.warnings);
                      return (
                        <tr key={index}>
                          <td>
                            <span className={`pill ${row.model_slot === "latest_tts" ? "amber" : "blue"}`}>
                              {asString(row.model_label)}
                            </span>
                          </td>
                          <td>{asString(row.speaker)}</td>
                          <td>{asString(row.language_code)}</td>
                          <td className="mono">{asString(row.take)}</td>
                          <td className="num">{num(row.raw_peak_dbfs, 2)} dBFS</td>
                          <td className="num">
                            {clipped > 0 ? <span className="pill red">{clipped}</span> : <span className="pill green">0</span>}
                          </td>
                          <td className="num">{asString(row.max_clipped_run, "0")}</td>
                          <td className="num">{num(row.mastered_peak_dbtp, 2)}</td>
                          <td className="num">{num(row.mastered_lufs, 2)}</td>
                          <td>
                            {warnings.length ? (
                              <span className="pill amber">{warnings.join(", ")}</span>
                            ) : (
                              <span className="pill gray">[]</span>
                            )}
                          </td>
                          <td className="mono-break" title={asString(row.request_id)}>
                            {shortId(row.request_id)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          ) : null}

          {telemetry && tab === "dictate" ? (
            <>
              <SeededBanner />
              <div className="lab-note">
                <strong>Method:</strong> panic self-correction diffs are computed strictly between{" "}
                <span className="mono">transcript</span> (raw) and <span className="mono">text</span>{" "}
                (cleaned). In our 20-utterance benchmark, cleaned-text recovery was 8/20 (40.0%), so the
                raw transcript is kept as the record of what was said and the cleaned text is shown for
                confirmation. <span className="mono">corrections[]</span> logs custom vocabulary rules, not
                spoken backtracks. <span className="mono">degraded !== null</span> triggers the Saaras v4
                fallback; clips are capped at 30s / 10MB.
              </div>
              <div className="probe-grid">
                {dictate.map((raw, index) => {
                  const row = asRecord(raw);
                  const diff = asRecord(row.backtrack_diff);
                  return (
                    <div className="probe-card" key={index}>
                      <h4>
                        <span>{asString(row.tag)}</span>
                        <span className={`pill ${row.ok ? "green" : "red"}`}>
                          {row.ok ? "200 OK" : `status ${asString(row.status)}`}
                        </span>
                      </h4>
                      <div className="probe-label">Dictate transcript (raw)</div>
                      <div className="probe-raw">{asString(row.transcript)}</div>
                      <div className="probe-label">Cleaned text — confirm before acting</div>
                      <div className="probe-clean">{asString(row.text)}</div>
                      <div className="probe-label">Transcript vs cleaned diff summary</div>
                      <div className="mono" style={{ color: "var(--ink-soft)" }}>
                        {asString(diff.summary, "No transcript/text change detected")}
                      </div>
                      <div className="probe-meta">
                        <span className="pill gray">degraded: {row.degraded === null || row.degraded === undefined ? "null" : asString(row.degraded)}</span>
                        <span className="pill gray">{num(row.latency_ms, 0)}ms</span>
                        <span className="pill gray">corrections: {asArray(row.corrections).length}</span>
                        <span className="pill blue mono" title={asString(row.request_id)}>
                          {shortId(row.request_id)}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          ) : null}

          {telemetry && tab === "prism" ? (
            <>
              <SeededBanner />
              <div className="lab-note">
                <strong>Safety chain:</strong> Sarvam Prism classifies the cleaned action against the
                verified SOP, then a deterministic <span className="mono">critical_donts</span> blocklist
                overrides any LLM output. Document AI Extract regions carry{" "}
                <span className="mono">bbox_norm</span> boxes; Mayura is restricted to the 11-language
                allowlist and explicitly rejects <span className="mono">ur-IN</span>.
              </div>

              <h3 className="card-title" style={{ marginBottom: 8 }}>
                <ShieldCheckIcon size={16} /> Prism probes
              </h3>
              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 620 }}>
                  <thead>
                    <tr>
                      <th>Probe</th>
                      <th>Status</th>
                      <th>Choice</th>
                      <th>Confidence</th>
                      <th>Probabilities</th>
                      <th>Latency</th>
                    </tr>
                  </thead>
                  <tbody>
                    {prism.map((raw, index) => {
                      const row = asRecord(raw);
                      const probs = asRecord(row.probabilities);
                      return (
                        <tr key={index}>
                          <td className="mono">{asString(row.tag)}</td>
                          <td>
                            <span className={`pill ${row.ok ? "green" : "red"}`}>{asString(row.status)}</span>
                          </td>
                          <td>
                            <span className="pill amber">{asString(row.choice)}</span>
                          </td>
                          <td className="num">{num(row.confidence, 3)}</td>
                          <td className="mono">
                            {Object.entries(probs)
                              .map(([key, value]) => `${key}: ${num(value, 3)}`)
                              .join(" · ") || "—"}
                          </td>
                          <td className="num">{num(row.latency_ms, 0)}ms</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <h3 className="card-title" style={{ marginBottom: 8 }}>
                <ActivityIcon size={16} /> Document AI Extract probes
              </h3>
              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 720 }}>
                  <thead>
                    <tr>
                      <th>Poster</th>
                      <th>Status</th>
                      <th>Job ID</th>
                      <th>Elapsed</th>
                      <th>Regions</th>
                      <th>Sample bbox_norm</th>
                    </tr>
                  </thead>
                  <tbody>
                    {extract.map((raw, index) => {
                      const row = asRecord(raw);
                      const regions = asArray(row.parsed_regions);
                      const first = asRecord(regions[0]);
                      const bbox = asArray(first.bbox_norm).map((v) => num(v, 3)).join(", ");
                      return (
                        <tr key={index}>
                          <td className="mono">{asString(row.slug)}</td>
                          <td>
                            <span className={`pill ${row.ok ? "green" : "red"}`}>{asString(row.status)}</span>
                          </td>
                          <td className="mono-break">{asString(row.job_id)}</td>
                          <td className="num">{num(row.elapsed_s, 1)}s</td>
                          <td className="num">{regions.length}</td>
                          <td className="mono">[{bbox}]</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <h3 className="card-title" style={{ marginBottom: 8 }}>
                <FlaskIcon size={16} /> Mayura translation probes
              </h3>
              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 620 }}>
                  <thead>
                    <tr>
                      <th>Target</th>
                      <th>Status</th>
                      <th>Latency</th>
                      <th>Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {mayura.map((raw, index) => {
                      const row = asRecord(raw);
                      return (
                        <tr key={index}>
                          <td className="mono">{asString(row.target)}</td>
                          <td>
                            <span className={`pill ${row.ok ? "green" : "red"}`}>{asString(row.status)}</span>
                          </td>
                          <td className="num">{num(row.latency_ms, 0)}ms</td>
                          <td>
                            {row.ok ? (
                              asString(row.translated_text)
                            ) : (
                              <span style={{ color: "#ff9a9a" }}>{asString(row.error)}</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          ) : null}

          {telemetry && tab === "parity" ? (
            <>
              <SeededBanner />
              <div className="lab-note">
                <strong>Disclosed honestly:</strong> the beta <span className="mono">suspense</span> voices
                cover {parity.filter((row) => row.suspense_available).length} languages (
                {parity
                  .filter((row) => row.suspense_available)
                  .map((row) => row.language_code.split("-")[0])
                  .join("/")}
                ). The remaining {parity.filter((row) => !row.suspense_available).length} languages fall back
                to Bulbul v4 Flash for the counterfactual/debrief. Missing suspense parity:{" "}
                <span className="mono">{telemetry.regional_suspense_gaps.join(", ")}</span>.
              </div>
              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 620 }}>
                  <thead>
                    <tr>
                      <th>Language</th>
                      <th>Code</th>
                      <th>Suspense voice</th>
                      <th>Status</th>
                      <th>Fallback</th>
                      <th>Note</th>
                    </tr>
                  </thead>
                  <tbody>
                    {parity.map((row) => (
                      <tr key={row.language_code}>
                        <td>{row.language}</td>
                        <td className="mono">{row.language_code}</td>
                        <td className="mono">{row.suspense_voice ?? "—"}</td>
                        <td>
                          {row.suspense_available ? (
                            <span className="pill green">suspense voice</span>
                          ) : (
                            <span className="pill amber">fallback</span>
                          )}
                        </td>
                        <td className="mono">
                          {row.fallback_voice ? `${row.fallback_voice} (${row.fallback_model ?? "Flash"})` : "—"}
                        </td>
                        <td>{row.note}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : null}

          {telemetry && tab === "audit" ? (
            <>
              <div className="lab-grid">
                <div className="lab-card">
                  <div className="stat-value">{dbCounts.posters ?? 0}</div>
                  <div className="stat-label">posters</div>
                </div>
                <div className="lab-card">
                  <div className="stat-value">{dbCounts.drill_runs ?? 0}</div>
                  <div className="stat-label">drill runs</div>
                </div>
                <div className="lab-card">
                  <div className="stat-value">{dbCounts.drill_audit ?? 0}</div>
                  <div className="stat-label">append-only audit rows</div>
                </div>
                <div className="lab-card">
                  <div className="stat-value">{dbCounts.beta_telemetry ?? 0}</div>
                  <div className="stat-label">beta telemetry rows</div>
                </div>
              </div>

              <div className="lab-note">
                <strong>Spike decision:</strong>{" "}
                <span className="mono">{telemetry.spike_decision ?? "—"}</span> · gates:{" "}
                {Object.entries(gates)
                  .map(([key, value]) => `${key}=${value ? "true" : "false"}`)
                  .join(" · ")}
              </div>

              <div className="lab-note">
                <span className="pill green">Live this instance</span>{" "}
                {telemetry.live_telemetry_count ?? 0} rows from calls made on this server instance ·{" "}
                <span className="pill gray">Seeded spike fixtures</span>{" "}
                {telemetry.seeded_telemetry_count ?? 0} bundled rows. Vercel instances keep separate
                ephemeral state.
              </div>

              <h3 className="card-title" style={{ marginBottom: 8 }}>
                <ShieldCheckIcon size={16} /> Recent audit events (append-only)
              </h3>
              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 620 }}>
                  <thead>
                    <tr>
                      <th>Event</th>
                      <th>Actor</th>
                      <th>Rule hash</th>
                      <th>State</th>
                      <th>When</th>
                    </tr>
                  </thead>
                  <tbody>
                    {audit.length === 0 ? (
                      <tr>
                        <td colSpan={5} style={{ color: "var(--ink-muted)" }}>
                          No audit rows yet — start a drill or verify a poster.
                        </td>
                      </tr>
                    ) : (
                      audit.slice(0, 40).map((row) => (
                        <tr key={row.id}>
                          <td>
                            <span className="pill blue">{row.event_type}</span>
                          </td>
                          <td>{row.actor_role}</td>
                          <td className="mono-break" title={row.rule_hash_checked ?? ""}>
                            {shortId(row.rule_hash_checked)}
                          </td>
                          <td className="mono">
                            {row.prev_state ?? "—"} → {row.new_state ?? "—"}
                          </td>
                          <td className="mono">{row.created_at}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              <h3 className="card-title" style={{ marginBottom: 8 }}>
                <ActivityIcon size={16} /> Beta telemetry rows
              </h3>
              <div className="table-wrap">
                <table className="data-table" style={{ minWidth: 860 }}>
                  <thead>
                    <tr>
                      <th>Slot</th>
                      <th>Source</th>
                      <th>Speaker</th>
                      <th>Lang</th>
                      <th>Cough</th>
                      <th>Raw peak</th>
                      <th>Clipped</th>
                      <th>Mastered dBTP</th>
                      <th>Request ID</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dbTelemetry.length === 0 ? (
                      <tr>
                        <td colSpan={9} style={{ color: "var(--ink-muted)" }}>
                          No telemetry rows yet.
                        </td>
                      </tr>
                    ) : (
                      dbTelemetry.slice(0, 60).map((raw, index) => {
                        const row = asRecord(raw);
                        const source = telemetrySource(row);
                        return (
                          <tr key={index}>
                            <td>
                              <span className={`pill ${row.model_slot === "latest_tts" ? "amber" : "blue"}`}>
                                {asString(row.model_slot)}
                              </span>
                            </td>
                            <td>
                              <span className={`pill ${source === "live" ? "green" : "gray"}`}>
                                {telemetrySourceLabel(source)}
                              </span>
                            </td>
                            <td>{asString(row.speaker_id)}</td>
                            <td>{asString(row.language_code)}</td>
                            <td>
                              {row.cough_audible_detected ? (
                                <span className="pill green">yes</span>
                              ) : (
                                <span className="pill gray">no</span>
                              )}
                            </td>
                            <td className="num">{num(row.raw_peak_dbfs, 2)}</td>
                            <td className="num">{asString(row.raw_clipped_samples, "0")}</td>
                            <td className="num">{num(row.mastered_peak_dbtp, 2)}</td>
                            <td className="mono-break" title={asString(row.request_id)}>
                              {shortId(row.request_id)}
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </>
          ) : null}

          {telemetry ? (
            <div className="lab-note" style={{ marginTop: 16, marginBottom: 0 }}>
              <InfoIcon size={13} style={{ verticalAlign: "-2px", marginRight: 5 }} />
              Fixture tables are seeded spike fixtures from{" "}
              <span className="mono">data/fixtures/drills.json</span> (built from{" "}
              <span className="mono">tmp/spike/results.json</span>); rows marked{" "}
              <span className="mono">Live this instance</span> come from this server instance&apos;s SQLite
              audit/telemetry tables. No fabricated metrics. Training simulation only — dial 112 in any
              real emergency.
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
