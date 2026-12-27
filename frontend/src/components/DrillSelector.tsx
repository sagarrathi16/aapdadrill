import { useRef } from "react";
import type { Drill, PublicConfig } from "../types";
import {
  FileTextIcon,
  FlameIcon,
  HeartPulseIcon,
  InfoIcon,
  PlayIcon,
  ShieldCheckIcon,
  UploadIcon,
  ZapIcon,
} from "./Icons";
import { Waveform } from "./Waveform";

interface Props {
  config: PublicConfig | null;
  drills: Drill[];
  loading: boolean;
  onStartDrill: (drill: Drill) => void;
  onUploadPoster: (file: File) => void;
  uploading: boolean;
  uploadError: string | null;
  languageCode: string;
  onLanguageChange: (code: string) => void;
}

function drillIcon(id: string) {
  if (id === "grease-fire") return <FlameIcon size={22} />;
  if (id === "choking") return <HeartPulseIcon size={22} />;
  return <ZapIcon size={22} />;
}

function drillIconClass(id: string) {
  if (id === "grease-fire") return "drill-icon grease";
  if (id === "choking") return "drill-icon choking";
  return "drill-icon electrical";
}

export function DrillSelector({
  config,
  drills,
  loading,
  onStartDrill,
  onUploadPoster,
  uploading,
  uploadError,
  languageCode,
  onLanguageChange,
}: Props) {
  const fileRef = useRef<HTMLInputElement>(null);
  const labels = config?.language_labels ?? {};

  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <h1>The first 60 seconds are the ones that matter.</h1>
          <p className="hero-sub">
            Hear a real emergency, say what you would do, and get a calm coach in your language.
          </p>
          <div className="hero-cta">
            <button
              className="btn btn-primary"
              onClick={() => drills[0] && onStartDrill(drills[0])}
              disabled={!drills.length}
            >
              <PlayIcon size={15} />
              Start a drill
            </button>
            <button className="btn btn-secondary" onClick={() => fileRef.current?.click()}>
              <UploadIcon size={16} />
              Upload a safety poster
            </button>
          </div>
          <p className="hero-note">Free, no login, 11 languages.</p>
        </div>

        <div className="hero-visual">
          <div className="preview-card">
            <div className="preview-top">
              <span className="preview-hazard">
                <FlameIcon size={14} /> Kitchen grease fire
              </span>
              <div className="preview-ring">
                <span>60</span>
                <small>sec</small>
              </div>
            </div>
            <Waveform active bars={34} seed={11} />
            <div className="preview-steps">
              <span>Alert</span>
              <span>Your call</span>
              <span>Coach</span>
            </div>
          </div>
        </div>
      </section>

      <section className="section" id="drills">
        <div className="section-head">
          <div>
            <h2 className="section-title">Pick a 60-second drill</h2>
            <p className="section-sub">
              Hear the alert, make the call, and get a spoken verdict. The rules stay locked until you
              answer.
            </p>
          </div>
        </div>

        {loading ? (
          <div className="loading-block">
            <span className="spinner" /> Loading drills…
          </div>
        ) : (
          <div className="drill-grid">
            {drills.map((drill) => (
              <article className="drill-card" key={drill.id}>
                <div className="drill-card-top">
                  <div className={drillIconClass(drill.id)}>{drillIcon(drill.id)}</div>
                  <span className="lang-chip">{drill.languages.length} languages</span>
                </div>
                <h3>{drill.title}</h3>
                <div className="hi-title">{drill.title_hi}</div>
                <p>{drill.subtitle}</p>
                <div className="drill-card-foot">
                  <button className="btn btn-primary btn-sm" onClick={() => onStartDrill(drill)}>
                    <PlayIcon size={13} />
                    Start 60s Drill
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}

        <div className="upload-card">
          <div className="upload-inner">
            <div className="upload-icon">
              <FileTextIcon size={24} />
            </div>
            <div className="upload-copy">
              <h3>Have a safety poster? Turn it into a drill.</h3>
              <p>
                Upload a photo or PDF. Sarvam Document AI reads the hazards, do&apos;s, and don&apos;ts —
                you confirm them before the drill unlocks.
              </p>
            </div>
            <div className="upload-actions">
              <label className="lang-select" aria-label="Poster language">
                <select
                  value={languageCode}
                  onChange={(event) => onLanguageChange(event.target.value)}
                  style={{ background: "transparent", border: 0, padding: 0, color: "inherit", outline: "none" }}
                >
                  {Object.entries(labels).map(([code, label]) => (
                    <option key={code} value={code} style={{ color: "#111" }}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="btn btn-secondary file-btn"
                onClick={() => fileRef.current?.click()}
                disabled={uploading}
              >
                {uploading ? <span className="spinner" /> : <UploadIcon size={16} />}
                {uploading ? "Reading poster…" : "Choose poster"}
                <input
                  ref={fileRef}
                  type="file"
                  accept="image/png,image/jpeg,image/webp,application/pdf"
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (file) onUploadPoster(file);
                    event.target.value = "";
                  }}
                  disabled={uploading}
                />
              </button>
            </div>
          </div>
          {uploadError ? (
            <div className="error-banner" role="alert">
              <InfoIcon size={16} />
              <span>{uploadError}</span>
            </div>
          ) : null}
          <div className="upload-note">
            <ShieldCheckIcon size={15} />
            <span>
              Custom posters start <strong>UNVERIFIED</strong>. You confirm the extracted rules (and any
              negations like &ldquo;Do NOT pour water&rdquo;) before Start Drill unlocks.
            </span>
          </div>
        </div>
      </section>
    </>
  );
}
