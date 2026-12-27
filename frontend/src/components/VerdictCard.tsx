import type { RespondResult } from "../types";
import {
  AlertTriangleIcon,
  CheckCircleIcon,
  ClockIcon,
  InfoIcon,
  PauseIcon,
  PlayIcon,
  VolumeIcon,
  XCircleIcon,
} from "./Icons";

interface Props {
  result: RespondResult;
  elapsedSeconds: number;
  onTryAgain: () => void;
  onNextDrill: () => void;
  onPlayDebrief: () => void;
  debriefPlaying: boolean;
  onPlayFlash: () => void;
  flashPlaying: boolean;
  onPlayPanic: () => void;
  panicPlaying: boolean;
  onOpenLab: () => void;
}

function verdictMeta(verdict: RespondResult["verdict"]) {
  switch (verdict) {
    case "SAFE_CORRECT":
      return {
        cls: "safe",
        stamp: "Safe call",
        title: "You made the safe call.",
        sub: "Your action matched the verified SOP.",
        icon: <CheckCircleIcon size={18} />,
      };
    case "PARTIAL":
      return {
        cls: "partial",
        stamp: "Almost there",
        title: "You missed a critical step.",
        sub: "You had part of the right call. Read the hint, then try again.",
        icon: <AlertTriangleIcon size={18} />,
      };
    case "CRITICAL_HAZARD":
      return {
        cls: "critical",
        stamp: "Unsafe",
        title: "That reflex can be dangerous.",
        sub: "That action is on the verified never-do list. Read the hint, then try again.",
        icon: <XCircleIcon size={18} />,
      };
    default:
      return {
        cls: "timeout",
        stamp: "Time's up",
        title: "The 60-second clock ran out.",
        sub: "Read the hint, then try again.",
        icon: <ClockIcon size={18} />,
      };
  }
}

export function VerdictCard({
  result,
  elapsedSeconds,
  onTryAgain,
  onNextDrill,
  onPlayDebrief,
  debriefPlaying,
  onPlayFlash,
  flashPlaying,
  onPlayPanic,
  panicPlaying,
  onOpenLab,
}: Props) {
  const meta = verdictMeta(result.verdict);
  const isSafe = result.verdict === "SAFE_CORRECT";
  const feedback = result.feedback;
  const spokenText = feedback?.text ?? result.debrief?.text ?? "";
  const hint = feedback?.hint ?? result.block_hits?.[0]?.hint ?? "";
  const missing = feedback?.missing_steps ?? [];
  const said = result.final_action_text || result.cleaned_text || "";

  return (
    <section className={`verdict-card ${meta.cls}`} aria-live="polite">
      <div className="verdict-stamp-row">
        <div className={`verdict-stamp ${meta.cls}`}>
          {meta.icon}
          {meta.stamp}
        </div>
        <div className="verdict-time">
          <ClockIcon size={12} />
          {elapsedSeconds.toFixed(1)}s
        </div>
      </div>

      <h3 className="verdict-title">{meta.title}</h3>
      <p className="verdict-sub">{meta.sub}</p>

      {result.verdict !== "TIMED_OUT" && said ? (
        <div className="verdict-call">
          <span>You said</span>
          <p>{said}</p>
        </div>
      ) : null}

      {spokenText ? (
        <div className="coach-box">
          <div className="coach-head">
            <span className="coach-label">
              <VolumeIcon size={14} /> Coach says
            </span>
            <button className="btn btn-secondary btn-sm" onClick={onPlayDebrief}>
              {debriefPlaying ? <PauseIcon size={13} /> : <PlayIcon size={13} />}
              {debriefPlaying ? "Stop" : "Replay"}
            </button>
          </div>
          <p>{spokenText}</p>
        </div>
      ) : null}

      {!isSafe && (missing.length || hint) ? (
        <div className="hint-box">
          <div className="hint-head">
            <InfoIcon size={14} /> Hint
          </div>
          {missing.length ? (
            <p className="hint-missing">
              <strong>You missed:</strong> {missing.join("; ")}
            </p>
          ) : null}
          {hint ? <p className="hint-text">{hint}</p> : null}
        </div>
      ) : null}

      {isSafe ? (
        <div className="session-complete">
          <CheckCircleIcon size={16} />
          <span>Session complete — you made the safe call.</span>
        </div>
      ) : null}

      <div className="compare-voices">
        <span className="compare-label">Compare voices</span>
        <button className="btn btn-secondary btn-sm" onClick={onPlayFlash}>
          {flashPlaying ? <PauseIcon size={13} /> : <PlayIcon size={13} />}
          {flashPlaying ? "Stop calm voice" : "Calm Flash voice"}
        </button>
        <button className="btn btn-secondary btn-sm" onClick={onPlayPanic}>
          {panicPlaying ? <PauseIcon size={13} /> : <PlayIcon size={13} />}
          {panicPlaying ? "Stop panic alert" : "Panic alert"}
        </button>
      </div>

      <div className="verdict-actions">
        {isSafe ? (
          <button className="btn btn-primary" onClick={onNextDrill}>
            Next drill
          </button>
        ) : (
          <>
            <button className="btn btn-primary" onClick={onTryAgain}>
              Try again
            </button>
            <button className="btn btn-secondary" onClick={onNextDrill}>
              Back to drills
            </button>
          </>
        )}
        <button className="btn btn-ghost btn-sm" onClick={onOpenLab}>
          Details for judges
        </button>
      </div>
    </section>
  );
}
