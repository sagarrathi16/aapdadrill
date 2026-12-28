import { useEffect, useMemo, useState } from "react";
import { ApiError, updatePosterRules, verifyPoster } from "../api";
import type { BBoxRegion, Poster, PublicConfig } from "../types";
import {
  AlertTriangleIcon,
  CheckCircleIcon,
  CheckIcon,
  ChevronLeftIcon,
  InfoIcon,
  LockIcon,
  PlayIcon,
  PlusIcon,
  ShieldCheckIcon,
  TrashIcon,
  XCircleIcon,
} from "./Icons";

interface Props {
  config: PublicConfig | null;
  poster: Poster;
  posterToken?: string | null;
  imageSrc?: string | null;
  sessionId: string | null;
  onPosterUpdated: (poster: Poster, token?: string) => void;
  onStartDrill: () => void;
  onBack: () => void;
  onToast: (message: string) => void;
  starting: boolean;
  startError: string | null;
}

const NEGATION_RE = /\b(not|never|don['’]?t|do not|avoid|must not|should not)\b/i;

function fieldLabel(field: string): string {
  if (field === "hazards") return "Hazard";
  if (field === "critical_dos") return "Do";
  if (field === "critical_donts") return "Don't";
  return field;
}

function fieldClass(field: string): string {
  if (field === "hazards") return "hazard";
  if (field === "critical_dos") return "do";
  if (field === "critical_donts") return "dont";
  return "hazard";
}

function regionIndex(region: BBoxRegion, fallback: number): number {
  const match = region.path?.match(/\[(\d+)\]/);
  if (match) return Number(match[1]);
  if (typeof region.index === "number") return region.index;
  return fallback;
}

export function PosterVerify({
  config,
  poster,
  posterToken,
  imageSrc,
  sessionId,
  onPosterUpdated,
  onStartDrill,
  onBack,
  onToast,
  starting,
  startError,
}: Props) {
  const [hazards, setHazards] = useState<string[]>(poster.hazards ?? []);
  const [dos, setDos] = useState<string[]>(poster.critical_dos ?? []);
  const [donts, setDonts] = useState<string[]>(poster.critical_donts ?? []);
  const [confirmed, setConfirmed] = useState(false);
  const [verifiedBy, setVerifiedBy] = useState<"trainee" | "coordinator">("trainee");
  const [pin, setPin] = useState("");
  const [activeRegion, setActiveRegion] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    setHazards(poster.hazards ?? []);
    setDos(poster.critical_dos ?? []);
    setDonts(poster.critical_donts ?? []);
    setConfirmed(false);
    setError(null);
    setDirty(false);
  }, [poster.id, poster.updated_at]);

  useEffect(() => {
    setSuccess(null);
  }, [poster.id]);

  const boxes = useMemo(() => {
    const counts: Record<string, number> = {};
    return (poster.bbox_regions ?? []).map((region, position) => {
      const fallback = counts[region.field] ?? 0;
      const idx = regionIndex(region, fallback);
      counts[region.field] = Math.max(fallback, idx + 1);
      return {
        region,
        idx,
        key: `${region.field}-${idx}`,
        position,
      };
    });
  }, [poster.bbox_regions]);

  const confidenceFor = (field: string, index: number): number | null => {
    const match = boxes.find((box) => box.region.field === field && box.idx === index);
    const conf = match?.region.confidence;
    return typeof conf === "number" ? conf : null;
  };

  const liveWarnings = useMemo(() => {
    const list: string[] = [];
    donts.forEach((item, index) => {
      const text = item.trim();
      if (text && !NEGATION_RE.test(text)) {
        list.push(`Don't #${index + 1} has no clear negation: “${text}”. Add “Do NOT” so the safety blocklist can catch it.`);
      }
    });
    dos.forEach((item, index) => {
      const text = item.trim();
      if (text && NEGATION_RE.test(text)) {
        list.push(`Do #${index + 1} reads like a prohibition: “${text}”. Move it to Don'ts.`);
      }
    });
    return list;
  }, [dos, donts]);

  const posterWarnings = poster.negation_warnings ?? [];
  const allWarnings = [
    ...posterWarnings.map((warning) => `${warning.field} #${warning.index + 1}: ${warning.reason}`),
    ...liveWarnings,
  ];

  const updateItem = (setter: React.Dispatch<React.SetStateAction<string[]>>, index: number, value: string) => {
    setter((prev) => prev.map((item, i) => (i === index ? value : item)));
    setSuccess(null);
    setDirty(true);
    setConfirmed(false);
  };

  const addItem = (setter: React.Dispatch<React.SetStateAction<string[]>>) => {
    setter((prev) => [...prev, ""]);
    setSuccess(null);
    setDirty(true);
    setConfirmed(false);
  };

  const removeItem = (setter: React.Dispatch<React.SetStateAction<string[]>>, index: number) => {
    setter((prev) => prev.filter((_, i) => i !== index));
    setSuccess(null);
    setDirty(true);
    setConfirmed(false);
  };

  const focusRegion = (field: string, index: number) => {
    const key = `${field}-${index}`;
    setActiveRegion(key);
    const el = document.getElementById(`rule-${key}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
  };

  const handleVerify = async () => {
    setError(null);
    setSuccess(null);
    if (!confirmed) {
      setError("Tick the confirmation box to confirm you have read and verified these rules.");
      return;
    }
    const cleanHazards = hazards.map((s) => s.trim()).filter(Boolean);
    const cleanDos = dos.map((s) => s.trim()).filter(Boolean);
    const cleanDonts = donts.map((s) => s.trim()).filter(Boolean);
    if (!cleanDos.length || !cleanDonts.length) {
      setError("At least one critical Do and one critical Don't are required before verifying.");
      return;
    }
    if (verifiedBy === "coordinator" && !pin.trim()) {
      setError("Enter the coordinator PIN to verify as coordinator.");
      return;
    }
    setVerifying(true);
    try {
      const res = await verifyPoster(poster.id, {
        hazards: cleanHazards,
        critical_dos: cleanDos,
        critical_donts: cleanDonts,
        verified_by: verifiedBy,
        coordinator_pin: verifiedBy === "coordinator" ? pin.trim() : undefined,
        confirmed: true,
        language_code: poster.language_code,
        poster_token: posterToken ?? undefined,
      });
      onPosterUpdated(res.poster, res.poster_token);
      setDirty(false);
      setSuccess("SOP verified. The 60-second drill is unlocked.");
      onToast("SOP verified — drill unlocked.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not verify the poster. Try again.");
    } finally {
      setVerifying(false);
    }
  };

  const handleCoordinatorSave = async () => {
    setError(null);
    setSuccess(null);
    if (!pin.trim()) {
      setError("Enter the coordinator PIN to save edits.");
      return;
    }
    const cleanHazards = hazards.map((s) => s.trim()).filter(Boolean);
    const cleanDos = dos.map((s) => s.trim()).filter(Boolean);
    const cleanDonts = donts.map((s) => s.trim()).filter(Boolean);
    if (!cleanDos.length || !cleanDonts.length) {
      setError("At least one critical Do and one critical Don't are required.");
      return;
    }
    setSaving(true);
    try {
      const res = await updatePosterRules(poster.id, {
        hazards: cleanHazards,
        critical_dos: cleanDos,
        critical_donts: cleanDonts,
        coordinator_pin: pin.trim(),
        poster_token: posterToken ?? undefined,
      });
      onPosterUpdated(res.poster, res.poster_token);
      setDirty(false);
      setSuccess("Coordinator edits saved, SOP re-verified with a new rule hash, and custom audio refreshed.");
      onToast("Coordinator edits saved — new rule hash and fresh audio issued.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save coordinator edits.");
    } finally {
      setSaving(false);
    }
  };

  const storedVerified = poster.status === "VERIFIED" && Boolean(poster.rule_hash);
  const isVerified = storedVerified && !dirty;
  const reasoned = poster.reasoned_rules ?? null;
  const langLabel = config?.language_labels?.[poster.language_code] ?? poster.language_code;
  const extractMeta = poster.extract_meta ?? {};
  const offlineFixture = extractMeta.source === "offline_fixture";
  const imageMatchesFixture = extractMeta.image_matches_fixture !== false;
  const showBoxes = boxes.length > 0 && (!offlineFixture || imageMatchesFixture);

  const renderRuleSection = (
    title: string,
    field: string,
    cls: string,
    items: string[],
    setter: React.Dispatch<React.SetStateAction<string[]>>,
    icon: React.ReactNode,
    isDont = false,
  ) => (
    <div className="verify-section">
      <div className="verify-section-head">
        <div className={`verify-section-title ${cls}`}>
          {icon}
          {title}
        </div>
        <button className="add-btn" onClick={() => addItem(setter)} type="button">
          <PlusIcon size={13} /> Add
        </button>
      </div>
      {items.length === 0 ? (
        <div className="empty-state" style={{ padding: "10px 0" }}>
          No rules yet — add at least one.
        </div>
      ) : null}
      {items.map((item, index) => {
        const key = `${field}-${index}`;
        const conf = confidenceFor(field, index);
        const hasNegation = NEGATION_RE.test(item);
        return (
          <div
            key={key}
            id={`rule-${key}`}
            className={`rule-row ${activeRegion === key ? "highlight" : ""}`}
            onFocus={() => setActiveRegion(key)}
          >
            <span className="rule-index">{index + 1}</span>
            <div className="rule-main">
              <input
                className="rule-input"
                value={item}
                onChange={(event) => updateItem(setter, index, event.target.value)}
                placeholder={isDont ? "Do NOT …" : "Describe the action…"}
                aria-label={`${title} rule ${index + 1}`}
              />
              <div className="rule-meta">
                {conf !== null ? <span className="conf-pill">Extract confidence {Math.round(conf * 100)}%</span> : null}
                {isDont ? (
                  hasNegation ? (
                    <span className="neg-pill ok">
                      <CheckIcon size={11} /> Negation present
                    </span>
                  ) : (
                    <span className="neg-pill warn">
                      <AlertTriangleIcon size={11} /> Needs a clear “Do NOT”
                    </span>
                  )
                ) : hasNegation ? (
                  <span className="neg-pill warn">
                    <AlertTriangleIcon size={11} /> Reads like a Don&apos;t
                  </span>
                ) : null}
              </div>
            </div>
            <div className="row-actions">
              <button
                className="icon-btn tiny danger"
                onClick={() => removeItem(setter, index)}
                aria-label={`Remove ${title} rule ${index + 1}`}
                type="button"
              >
                <TrashIcon size={13} />
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );

  return (
    <>
      <div className="drill-top">
        <div className="drill-top-left">
          <button className="icon-btn back-btn" onClick={onBack} aria-label="Back to drills">
            <ChevronLeftIcon size={18} />
          </button>
          <div className="drill-title-block">
            <h2>Verify the poster SOP</h2>
            <p>
              {poster.title} · {langLabel} · {poster.source_filename ?? "uploaded poster"}
            </p>
          </div>
        </div>
        <div className="drill-top-right">
          <span className={`status-pill ${isVerified ? "live" : "offline"}`}>
            {isVerified ? "Verified" : "Unverified"}
          </span>
          {isVerified ? (
            <button className="btn btn-primary btn-sm" onClick={onStartDrill} disabled={starting}>
              {starting ? <span className="spinner" /> : <PlayIcon size={13} />}
              {starting ? "Preparing drill…" : "Start 60s Drill"}
            </button>
          ) : null}
        </div>
      </div>

      <div className="poster-layout">
        <div className="stack">
          <section className="card poster-panel">
            <div className="card-head">
              <div className="card-title">
                <ShieldCheckIcon size={17} />
                Extracted poster regions
              </div>
              {offlineFixture && !imageMatchesFixture ? (
                <span className="pill amber">Offline demo rules</span>
              ) : (
                <span className="pill blue">{boxes.length} regions</span>
              )}
            </div>
            {imageSrc || poster.image_data_url || poster.image_url ? (
              <div className="poster-frame">
                <img
                  className="poster-img"
                  src={imageSrc ?? poster.image_data_url ?? poster.image_url ?? undefined}
                  alt={`Safety poster: ${poster.title}`}
                />
                {showBoxes
                  ? boxes.map(({ region, idx, key }) => {
                      const [x0, y0, x1, y1] = region.bbox_norm;
                      const cls = fieldClass(region.field);
                      return (
                        <button
                          key={key}
                          type="button"
                          className={`bbox ${cls} ${activeRegion === key ? "active" : ""}`}
                          style={{
                            left: `${x0 * 100}%`,
                            top: `${y0 * 100}%`,
                            width: `${Math.max(0.5, (x1 - x0) * 100)}%`,
                            height: `${Math.max(0.5, (y1 - y0) * 100)}%`,
                          }}
                          onClick={() => focusRegion(region.field, idx)}
                          title={region.text || `${fieldLabel(region.field)} ${idx + 1}`}
                          aria-label={`${fieldLabel(region.field)} ${idx + 1}: ${region.text}`}
                        >
                          <span className="bbox-label">
                            {fieldLabel(region.field)} {idx + 1}
                          </span>
                        </button>
                      );
                    })
                  : null}
              </div>
            ) : (
              <div className="empty-state">No poster image stored for this upload.</div>
            )}
            <div className="poster-legend">
              <span className="legend-item">
                <span className="legend-swatch" /> Hazards
              </span>
              <span className="legend-item">
                <span className="legend-swatch do" /> Critical Do&apos;s
              </span>
              <span className="legend-item">
                <span className="legend-swatch dont" /> Critical Don&apos;ts
              </span>
            </div>
            <div className="sim-note">
              <InfoIcon size={14} />
              <span>
                {offlineFixture && !imageMatchesFixture
                  ? "Offline demo: pre-audited rules for this poster type. Highlight boxes are hidden because the uploaded image differs from the bundled sample — check every rule against your printed poster."
                  : "Highlight boxes come from Sarvam Document AI Extract. Click a box to jump to the matching rule. Always check negations like “Do NOT pour water” against the printed poster."}
              </span>
            </div>
          </section>
        </div>

        <div className="stack">
          {isVerified ? (
            <div className="success-banner">
              <CheckCircleIcon size={17} />
              <div>
                <strong>SOP verified.</strong> The 60-second drill is unlocked.
                {startError ? <div style={{ marginTop: 6, color: "#ffc2c2" }}>{startError}</div> : null}
              </div>
            </div>
          ) : storedVerified && dirty ? (
            <div className="warning-banner">
              <AlertTriangleIcon size={17} />
              <div>
                <strong>Rules changed — re-verify to unlock Start Drill.</strong> The verified rule hash no
                longer matches your edited rules. Confirm the changes and verify again (or save as
                coordinator) before starting.
              </div>
            </div>
          ) : (
            <div className="warning-banner">
              <LockIcon size={17} />
              <div>
                <strong>This poster is UNVERIFIED.</strong> Start Drill stays locked until you confirm the
                extracted hazards, critical Do&apos;s, and critical Don&apos;ts below.
              </div>
            </div>
          )}

          {reasoned && !isVerified ? (
            <div className="warning-banner">
              <AlertTriangleIcon size={17} />
              <div>
                <strong>AI-suggested rules:</strong> the poster did not clearly list Do&apos;s and
                Don&apos;ts, so Sarvam&apos;s vision model read the image and Sarvam 105B reasoned
                the rules and hints. Check every rule against the poster before confirming.
              </div>
            </div>
          ) : null}

          {allWarnings.length ? (
            <div className="warning-banner">
              <AlertTriangleIcon size={17} />
              <div>
                <strong>Negation check — read carefully:</strong>
                <ul>
                  {allWarnings.map((warning, index) => (
                    <li key={index}>{warning}</li>
                  ))}
                </ul>
              </div>
            </div>
          ) : null}

          {renderRuleSection(
            "Hazards",
            "hazards",
            "hazard",
            hazards,
            setHazards,
            <AlertTriangleIcon size={13} />,
          )}
          {renderRuleSection(
            "Critical Do's",
            "critical_dos",
            "do",
            dos,
            setDos,
            <CheckCircleIcon size={13} />,
          )}
          {renderRuleSection(
            "Critical Don'ts",
            "critical_donts",
            "dont",
            donts,
            setDonts,
            <XCircleIcon size={13} />,
            true,
          )}

          {reasoned?.hints?.length ? (
            <details className="coordinator-details">
              <summary>AI-suggested hints ({reasoned.hints.length})</summary>
              <ul className="reasoned-hints">
                {reasoned.hints.map((item, index) => (
                  <li key={`${item.rule}-${index}`}>
                    <strong>{item.rule}</strong>
                    <span>{item.hint}</span>
                  </li>
                ))}
              </ul>
            </details>
          ) : null}

          <div className="confirm-box">
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(event) => setConfirmed(event.target.checked)}
              />
              <span>
                {reasoned
                  ? "I have read this poster and verified that these AI-suggested hazards, Do's, and Don'ts are safe and appropriate for this poster. I understand this is a training simulation only."
                  : "I have read this poster and verified that these hazards, Do's, and Don'ts match what is printed. I understand this is a training simulation only."}
              </span>
            </label>

            {error ? (
              <div className="error-banner" role="alert">
                <AlertTriangleIcon size={16} />
                <span>{error}</span>
              </div>
            ) : null}
            {success ? (
              <div className="success-banner" style={{ marginTop: 12 }}>
                <CheckCircleIcon size={16} />
                <span>{success}</span>
              </div>
            ) : null}

            <div className="verify-actions">
              <button
                className="btn btn-primary"
                onClick={handleVerify}
                disabled={verifying || saving || !confirmed}
              >
                {verifying ? <span className="spinner" /> : <ShieldCheckIcon size={15} />}
                {verifying ? "Verifying SOP…" : "Confirm & Verify SOP"}
              </button>
            </div>

            <details className="coordinator-details">
              <summary>Coordinator details</summary>
              <div className="verify-mode" role="group" aria-label="Verification role">
                <button
                  type="button"
                  className={`mode-option ${verifiedBy === "trainee" ? "active" : ""}`}
                  onClick={() => setVerifiedBy("trainee")}
                >
                  Verify as trainee
                </button>
                <button
                  type="button"
                  className={`mode-option ${verifiedBy === "coordinator" ? "active" : ""}`}
                  onClick={() => setVerifiedBy("coordinator")}
                >
                  Verify as coordinator
                </button>
              </div>
              {verifiedBy === "coordinator" ? (
                <div className="pin-row">
                  <label htmlFor="coordinator-pin">Coordinator PIN</label>
                  <input
                    id="coordinator-pin"
                    className="text-input"
                    type="password"
                    value={pin}
                    onChange={(event) => setPin(event.target.value)}
                    placeholder="Enter coordinator PIN"
                    autoComplete="off"
                  />
                </div>
              ) : null}
              <button
                className="btn btn-secondary btn-sm"
                onClick={handleCoordinatorSave}
                disabled={saving || verifying || !pin.trim()}
                title="Requires coordinator PIN"
              >
                {saving ? <span className="spinner" /> : <LockIcon size={15} />}
                {saving ? "Saving…" : "Coordinator: save edits"}
              </button>
              <div className="ptt-hint" style={{ textAlign: "left", marginTop: 10 }}>
                <strong>Gate:</strong> verifying hashes the final rules (SHA-256). If the rules change after
                a drill starts, the old run is rejected with a conflict.
              </div>
            </details>
          </div>
        </div>
      </div>
    </>
  );
}
