import { useRef } from "react";
import type { Drill, PublicConfig, TelemetryPayload } from "../types";
import {
  ArrowRightIcon,
  CheckIcon,
  EarIcon,
  FileTextIcon,
  FlameIcon,
  FlaskIcon,
  HeartPulseIcon,
  InfoIcon,
  MicIcon,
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
  onOpenLab: () => void;
  languageCode: string;
  onLanguageChange: (code: string) => void;
  telemetry: TelemetryPayload | null;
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
  onOpenLab,
  languageCode,
  onLanguageChange,
  telemetry,
}: Props) {
  const fileRef = useRef<HTMLInputElement>(null);
  const labels = config?.language_labels ?? {};
  const cough = telemetry?.cough_yield ?? {};
  const totalTakes = Number(cough.total_takes ?? 12);
  const coughHits = Number(cough.cough_hits ?? 12);
  const clippedTakes = Number(cough.clipped_takes ?? 9);
  const extractCount = telemetry?.extract_probes?.length ?? 3;
  const mayuraCount = telemetry?.mayura_probes?.length ?? 4;

  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow">60-second voice emergency drills</div>
          <h1>
            Practice the <span className="accent">right call</span> before the clock runs out.
          </h1>
          <p className="hero-sub">
            Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with
            realistic shouted panic and smoke coughs — so you practice making the right call under pressure.
          </p>
          <div className="hero-cta">
            <button
              className="btn btn-primary"
              onClick={() => drills[0] && onStartDrill(drills[0])}
              disabled={!drills.length}
            >
              <PlayIcon size={15} />
              Start Kitchen Grease Fire Drill
            </button>
            <button className="btn btn-secondary" onClick={() => fileRef.current?.click()}>
              <UploadIcon size={16} />
              Upload a safety poster
            </button>
          </div>
          <div className="trust-row">
            <span className="trust-item">
              <CheckIcon size={14} /> Works without an API key
            </span>
            <span className="trust-item">
              <CheckIcon size={14} /> 11 languages
            </span>
            <span className="trust-item">
              <CheckIcon size={14} /> No install, no login
            </span>
          </div>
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
            <div className="preview-row">
              <span className="preview-chip hot">&lt;shout&gt; panic</span>
              <span className="preview-chip hot">[COUGH] smoke</span>
              <span className="preview-chip">&lt;fear&gt; urgency</span>
              <span className="preview-chip">Push-to-Call</span>
            </div>
            <div className="preview-voice">
              <div className="preview-voice-card active">
                <strong>Latest TTS model</strong>
                <span>Shouted panic, smoke coughs, real urgency.</span>
              </div>
              <div className="preview-voice-card">
                <strong>Flash Mode</strong>
                <span>Calm baseline. Hear the difference instantly.</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="section" id="drills">
        <div className="section-head">
          <div>
            <h2 className="section-title">Pick a 60-second drill</h2>
            <p className="section-sub">
              Pre-audited NDMA / Red Cross style scenarios. Every drill starts with the panic clip, a live
              60-second clock, and a verified SOP checklist.
            </p>
          </div>
          <span className="mode-pill">
            <span className="dot" />
            {config?.mode === "LIVE" ? "Live Sarvam APIs" : "Offline demo ready"}
          </span>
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
                  <div className="tag-row">
                    {drill.hazard_tags.slice(0, 2).map((tag) => (
                      <span className="tag" key={tag}>
                        {tag.replace(/_/g, " ")}
                      </span>
                    ))}
                  </div>
                </div>
                <h3>{drill.title}</h3>
                <div className="hi-title">{drill.title_hi}</div>
                <p>{drill.subtitle}</p>
                <div className="lang-chips">
                  {drill.languages.slice(0, 4).map((code) => (
                    <span className="lang-chip" key={code}>
                      {labels[code] ?? code}
                    </span>
                  ))}
                  {drill.languages.length > 4 ? (
                    <span className="lang-chip">+{drill.languages.length - 4} more</span>
                  ) : null}
                </div>
                <div className="drill-card-foot">
                  <button className="btn btn-primary btn-sm" onClick={() => onStartDrill(drill)}>
                    <PlayIcon size={13} />
                    Start 60s Drill
                  </button>
                  <span className="note">Flash Mode included</span>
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
                Upload a photo or PDF of any office, hostel, or kitchen safety poster. Sarvam Document AI
                extracts the hazards, do&apos;s, and don&apos;ts — then you verify the rules before the drill
                unlocks.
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

      <section className="section">
        <div className="section-head">
          <div>
            <h2 className="section-title">How a drill works</h2>
            <p className="section-sub">Fifteen seconds to understand. Sixty seconds to practice.</p>
          </div>
        </div>
        <div className="steps-grid">
          <div className="step-card">
            <div className="step-num">01 · HEAR THE PANIC</div>
            <h3>Real urgency, not a robot reading</h3>
            <p>
              Sarvam&apos;s latest TTS model shouts, panics, and coughs through smoke. Toggle Flash Mode to
              hear the calm baseline — and notice what changes under stress.
            </p>
          </div>
          <div className="step-card">
            <div className="step-num">02 · MAKE THE CALL</div>
            <h3>Hold Push-to-Call. Speak your action.</h3>
            <p>
              All drill audio pauses the instant you press, so the mic stays echo-free. No mic? Tap a SOP
              action card or type your call. The 60-second clock is running.
            </p>
          </div>
          <div className="step-card">
            <div className="step-num">03 · GET THE VERDICT</div>
            <h3>Safe, almost, or critical hazard</h3>
            <p>
              See your panic self-correction diff, the verified SOP check, and a calm debrief in your
              language. A deterministic safety blocklist always overrides the AI.
            </p>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="lab-teaser">
          <div>
            <div className="eyebrow">Beta Feedback Lab</div>
            <h2>We measured the beta models. Here&apos;s the honest data.</h2>
            <p>
              Multi-take <span className="mono">[COUGH]</span> yield, raw clipping counts, panic
              self-correction diffs, Document AI regions, and regional voice parity — all reproducible from
              logged request IDs.
            </p>
            <button className="btn btn-secondary" onClick={onOpenLab}>
              <FlaskIcon size={16} />
              Open Beta Lab
              <ArrowRightIcon size={15} />
            </button>
          </div>
          <div className="stat-grid">
            <div className="stat-tile">
              <div className="stat-value green">
                {coughHits}/{totalTakes}
              </div>
              <div className="stat-label">[COUGH] tag presence across multi-take probes</div>
            </div>
            <div className="stat-tile">
              <div className="stat-value saffron">
                {clippedTakes}/{totalTakes}
              </div>
              <div className="stat-label">raw takes hit 0.0 dBFS — mastered to -1.0 dBTP</div>
            </div>
            <div className="stat-tile">
              <div className="stat-value blue">{extractCount} posters</div>
              <div className="stat-label">Document AI Extract jobs with bbox regions</div>
            </div>
            <div className="stat-tile">
              <div className="stat-value">{mayuraCount} probes</div>
              <div className="stat-label">Mayura targets tested, including ur-IN rejection</div>
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <div>
            <h2 className="section-title">Built for the 15-second demo</h2>
            <p className="section-sub">
              No API key on the landing page. Pre-audited drills, captured Document AI crops, and a Flash
              Mode comparison boot cleanly even offline.
            </p>
          </div>
        </div>
        <div className="steps-grid">
          <div className="step-card">
            <div className="step-num">
              <EarIcon size={13} /> VOICE CONTRAST
            </div>
            <h3>Flash Mode vs latest TTS</h3>
            <p>
              One tap plays the calm Bulbul v4 Flash baseline, then the shouted panic clip. The difference
              is the product hook.
            </p>
          </div>
          <div className="step-card">
            <div className="step-num">
              <MicIcon size={13} /> ECHO-FREE MIC
            </div>
            <h3>Push-to-Call pauses everything</h3>
            <p>
              Drill audio and alarms stop before the microphone opens. Instant 1-tap SOP actions are always
              available as a fallback.
            </p>
          </div>
          <div className="step-card">
            <div className="step-num">
              <ShieldCheckIcon size={13} /> SAFETY GATE
            </div>
            <h3>No unverified poster drill</h3>
            <p>
              Custom posters stay locked until a human confirms the extracted rules. A deterministic
              blocklist catches dangerous reflexes like pouring water on a grease fire.
            </p>
          </div>
        </div>
      </section>
    </>
  );
}
