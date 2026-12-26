import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  createSession,
  getAudit,
  getConfig,
  getDrills,
  getTelemetry,
  startDrill,
  startPosterDrill,
  uploadPoster,
} from "./api";
import { ActiveDrill, type CustomAudio } from "./components/ActiveDrill";
import { BetaLab } from "./components/BetaLab";
import { DrillSelector } from "./components/DrillSelector";
import { FlaskIcon, FlameIcon, RefreshIcon } from "./components/Icons";
import { PosterVerify } from "./components/PosterVerify";
import type { AuditRow, Drill, Poster, PublicConfig, TelemetryPayload } from "./types";

type View = "home" | "drill" | "verify";

interface ActiveSession {
  kind: "drill" | "poster";
  runId: string;
  ruleHash: string;
  drill: Drill | null;
  poster: Poster | null;
  posterAudio: CustomAudio | null;
  panicText: string;
  dispatcherText: string;
  runToken?: string;
  posterToken?: string;
}

const SESSION_KEY = "aapdadrill_session_id";
const LANG_KEY = "aapdadrill_language";

function readStorage(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // storage may be blocked
  }
}

export default function App() {
  const [config, setConfig] = useState<PublicConfig | null>(null);
  const [drills, setDrills] = useState<Drill[]>([]);
  const [loading, setLoading] = useState(true);
  const [sessionId, setSessionId] = useState<string | null>(() => readStorage(SESSION_KEY));
  const [debriefLanguage, setDebriefLanguage] = useState<string>(() => readStorage(LANG_KEY) ?? "en-IN");
  const [view, setView] = useState<View>("home");
  const [active, setActive] = useState<ActiveSession | null>(null);
  const [poster, setPoster] = useState<Poster | null>(null);
  const [posterToken, setPosterToken] = useState<string | null>(null);
  const [posterImageUrl, setPosterImageUrl] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [startingPoster, setStartingPoster] = useState(false);
  const [posterStartError, setPosterStartError] = useState<string | null>(null);
  const [startingDrillId, setStartingDrillId] = useState<string | null>(null);
  const [betaOpen, setBetaOpen] = useState(false);
  const [telemetry, setTelemetry] = useState<TelemetryPayload | null>(null);
  const [audit, setAudit] = useState<AuditRow[]>([]);
  const [labLoading, setLabLoading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const toastTimer = useRef<number | null>(null);

  const showToast = useCallback((message: string) => {
    setToast(message);
    if (toastTimer.current !== null) window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 3400);
  }, []);

  const refreshLab = useCallback(async () => {
    setLabLoading(true);
    try {
      const [telemetryRes, auditRes] = await Promise.allSettled([getTelemetry(), getAudit()]);
      if (telemetryRes.status === "fulfilled") setTelemetry(telemetryRes.value);
      if (auditRes.status === "fulfilled") setAudit(auditRes.value.rows);
    } finally {
      setLabLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function boot() {
      setLoading(true);
      const [configRes, drillsRes, telemetryRes, auditRes] = await Promise.allSettled([
        getConfig(),
        getDrills(),
        getTelemetry(),
        getAudit(),
      ]);
      if (cancelled) return;
      if (configRes.status === "fulfilled") setConfig(configRes.value);
      if (drillsRes.status === "fulfilled") setDrills(drillsRes.value.drills);
      if (telemetryRes.status === "fulfilled") setTelemetry(telemetryRes.value);
      if (auditRes.status === "fulfilled") setAudit(auditRes.value.rows);
      setLoading(false);

      const stored = readStorage(SESSION_KEY);
      if (!stored) {
        try {
          const session = await createSession(null);
          if (cancelled) return;
          setSessionId(session.session_id);
          writeStorage(SESSION_KEY, session.session_id);
        } catch {
          // session is created lazily on first drill start
        }
      }
    }
    void boot();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    return () => {
      if (toastTimer.current !== null) window.clearTimeout(toastTimer.current);
    };
  }, []);

  const persistSession = (id: string) => {
    setSessionId(id);
    writeStorage(SESSION_KEY, id);
  };

  const handleLanguageChange = (code: string) => {
    setDebriefLanguage(code);
    writeStorage(LANG_KEY, code);
  };

  const handleStartDrill = async (drill: Drill) => {
    if (startingDrillId) return;
    setStartingDrillId(drill.id);
    try {
      const res = await startDrill(drill.id, sessionId);
      persistSession(res.session_id);
      setActive({
        kind: "drill",
        runId: res.run_id,
        ruleHash: res.rule_hash,
        drill: res.drill,
        poster: null,
        posterAudio: null,
        panicText: "",
        dispatcherText: "",
        runToken: res.run_token,
      });
      setView("drill");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : "Could not start the drill. Is the server running?");
    } finally {
      setStartingDrillId(null);
    }
  };

  const handleUploadPoster = async (file: File) => {
    setUploading(true);
    setUploadError(null);
    try {
      const res = await uploadPoster(file, sessionId, debriefLanguage);
      persistSession(res.session_id);
      setPoster(res.poster);
      setPosterToken(res.poster_token ?? null);
      setPosterImageUrl((previous) => {
        if (previous) URL.revokeObjectURL(previous);
        return URL.createObjectURL(file);
      });
      setPosterStartError(null);
      setView("verify");
      window.scrollTo({ top: 0, behavior: "smooth" });
      showToast("Poster extracted — verify the rules before starting.");
    } catch (err) {
      setUploadError(
        err instanceof ApiError
          ? err.message
          : "Could not upload the poster. Check the file type (PNG, JPEG, WebP, or PDF) and try again.",
      );
    } finally {
      setUploading(false);
    }
  };

  const handlePosterUpdated = (updated: Poster, token?: string) => {
    setPoster(updated);
    if (token) setPosterToken(token);
    setPosterStartError(null);
  };

  const handleStartPosterDrill = async () => {
    if (!poster || startingPoster) return;
    setStartingPoster(true);
    setPosterStartError(null);
    try {
      const res = await startPosterDrill(poster.id, sessionId, posterToken);
      persistSession(res.session_id);
      if (res.poster_token) setPosterToken(res.poster_token);
      setActive({
        kind: "poster",
        runId: res.run_id,
        ruleHash: res.rule_hash,
        drill: null,
        poster: res.poster,
        posterAudio: res.audio as CustomAudio,
        panicText: res.panic_text,
        dispatcherText: res.dispatcher_text,
        runToken: res.run_token,
        posterToken: res.poster_token ?? posterToken ?? undefined,
      });
      setView("drill");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setPosterStartError(err instanceof ApiError ? err.message : "Could not start the poster drill.");
    } finally {
      setStartingPoster(false);
    }
  };

  const handleRestart = async () => {
    if (!active) return;
    if (active.kind === "drill" && active.drill) {
      await handleStartDrill(active.drill);
      return;
    }
    if (active.kind === "poster" && active.poster) {
      setStartingPoster(true);
      try {
        const res = await startPosterDrill(active.poster.id, sessionId, active.posterToken ?? posterToken);
        persistSession(res.session_id);
        if (res.poster_token) setPosterToken(res.poster_token);
        setActive({
          kind: "poster",
          runId: res.run_id,
          ruleHash: res.rule_hash,
          drill: null,
          poster: res.poster,
          posterAudio: res.audio as CustomAudio,
          panicText: res.panic_text,
          dispatcherText: res.dispatcher_text,
          runToken: res.run_token,
          posterToken: res.poster_token ?? active.posterToken ?? posterToken ?? undefined,
        });
        setView("drill");
      } catch (err) {
        showToast(err instanceof ApiError ? err.message : "Could not restart the poster drill.");
      } finally {
        setStartingPoster(false);
      }
    }
  };

  const handleExit = () => {
    setView("home");
    setActive(null);
    void refreshLab();
  };

  const handleNewDrill = async () => {
    try {
      const res = await createSession(sessionId);
      persistSession(res.session_id);
      setActive(null);
      setPoster(null);
      setPosterStartError(null);
      setView("home");
      showToast("New session started — audit log preserved.");
      void refreshLab();
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : "Could not rotate the session.");
    }
  };

  const handleOpenLab = () => {
    setBetaOpen(true);
    void refreshLab();
  };

  const handleBrandClick = () => {
    if (view !== "home") {
      setView("home");
      setActive(null);
    }
  };

  const labels = config?.language_labels ?? {};
  const modeLabel = config?.mode === "LIVE" ? "Live APIs" : "Offline demo";

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <button className="brand" onClick={handleBrandClick} aria-label="AapdaDrill home">
            <span className="brand-mark">
              <FlameIcon size={21} style={{ color: "var(--saffron-bright)" }} />
            </span>
            <span className="brand-text">
              <span className="brand-name">AapdaDrill</span>
              <span className="brand-hi">आपदा ड्रिल · practice the right call</span>
            </span>
          </button>

          <div className="topbar-actions">
            <span className={`mode-pill topbar-mode ${config?.mode === "LIVE" ? "" : "offline"}`} title={config?.model_label}>
              <span className="dot" />
              {modeLabel}
            </span>
            <select
              className="lang-select"
              value={debriefLanguage}
              onChange={(event) => handleLanguageChange(event.target.value)}
              aria-label="Language"
            >
              {Object.entries(labels).map(([code, label]) => (
                <option key={code} value={code} style={{ color: "#111" }}>
                  {label}
                </option>
              ))}
            </select>
            <button className="btn btn-secondary btn-sm" onClick={handleOpenLab}>
              <FlaskIcon size={14} />
              <span className="btn-label">Beta Lab</span>
            </button>
            <button className="btn btn-secondary btn-sm topbar-new-drill" onClick={handleNewDrill}>
              <RefreshIcon size={14} />
              <span className="btn-label">New Drill</span>
            </button>
          </div>
        </div>
      </header>

      <div className="disclaimer-bar">
        <strong>Training simulation only</strong> — follow certified local emergency protocols &amp; dial 112
        in any real emergency.
      </div>

      <main className="page">
        {view === "drill" && active ? (
          <ActiveDrill
            key={active.runId}
            config={config}
            drill={active.drill}
            poster={active.poster}
            posterAudio={active.posterAudio}
            runId={active.runId}
            ruleHash={active.ruleHash}
            runToken={active.runToken}
            posterToken={active.posterToken}
            sessionId={sessionId}
            panicText={active.panicText}
            dispatcherText={active.dispatcherText}
            debriefLanguage={debriefLanguage}
            onExit={handleExit}
            onNewDrill={handleNewDrill}
            onOpenLab={handleOpenLab}
            onRestart={handleRestart}
            onToast={showToast}
          />
        ) : view === "verify" && poster ? (
          <PosterVerify
            config={config}
            poster={poster}
            posterToken={posterToken}
            imageSrc={posterImageUrl}
            sessionId={sessionId}
            onPosterUpdated={handlePosterUpdated}
            onStartDrill={handleStartPosterDrill}
            onBack={handleExit}
            onToast={showToast}
            starting={startingPoster}
            startError={posterStartError}
          />
        ) : (
          <DrillSelector
            config={config}
            drills={drills}
            loading={loading}
            onStartDrill={handleStartDrill}
            onUploadPoster={handleUploadPoster}
            uploading={uploading}
            uploadError={uploadError}
            onOpenLab={handleOpenLab}
            languageCode={debriefLanguage}
            onLanguageChange={handleLanguageChange}
            telemetry={telemetry}
          />
        )}
      </main>

      <footer className="footer">
        <div className="footer-inner">
          <span>
            <strong>AapdaDrill (आपदा ड्रिल)</strong> · Sarvam Year-End Hackathon 2026 · Track 09 Beta Testers
          </span>
          <span>
            Training simulation only — dial 112 in any real emergency. Metrics come from logged request IDs.
          </span>
        </div>
      </footer>

      <BetaLab
        open={betaOpen}
        onClose={() => setBetaOpen(false)}
        telemetry={telemetry}
        audit={audit}
        loading={labLoading}
        onRefresh={() => void refreshLab()}
        onToast={showToast}
      />

      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
    </div>
  );
}
