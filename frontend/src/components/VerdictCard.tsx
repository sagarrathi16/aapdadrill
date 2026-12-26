import type { BacktrackDiff, RespondResult } from "../types";
import {
  AlertTriangleIcon,
  CheckCircleIcon,
  ClockIcon,
  FlaskIcon,
  InfoIcon,
  PauseIcon,
  PlayIcon,
  RefreshIcon,
  ShieldCheckIcon,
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
  onOpenLab: () => void;
}

function verdictMeta(verdict: RespondResult["verdict"]) {
  switch (verdict) {
    case "SAFE_CORRECT":
      return {
        cls: "safe",
        badge: "Safe call",
        title: "You made the safe call.",
        sub: "Your action matched the verified SOP. Under real panic, that is the call that saves lives.",
        icon: <CheckCircleIcon size={15} />,
      };
    case "PARTIAL":
      return {
        cls: "partial",
        badge: "Almost there",
        title: "Close — a critical step is missing.",
        sub: "You had part of the SOP, but missed a critical step. In a real emergency, say every critical action out loud.",
        icon: <AlertTriangleIcon size={15} />,
      };
    case "CRITICAL_HAZARD":
      return {
        cls: "critical",
        badge: "Critical hazard",
        title: "Stop — that reflex can be fatal.",
        sub: "That action is on the verified “never do” list. The deterministic safety blocklist caught it before the AI could miss it.",
        icon: <XCircleIcon size={15} />,
      };
    default:
      return {
        cls: "timeout",
        badge: "Time's up",
        title: "The 60-second clock ran out.",
        sub: "In a real emergency, hesitation costs lives. Practice saying the first critical action out loud.",
        icon: <ClockIcon size={15} />,
      };
  }
}

function DiffView({ diff }: { diff: BacktrackDiff }) {
  if (!diff.changed) {
    return (
      <div className="diff-block">
        <div className="diff-label">
          <VolumeIcon size={12} /> Your call
        </div>
        <div className="diff-text">{diff.cleaned_text || diff.raw_transcript || "—"}</div>
      </div>
    );
  }
  return (
    <div className="diff-block">
      <div className="diff-label">
        <RefreshIcon size={12} /> Panic self-correction · raw → cleaned
      </div>
      <div className="diff-text">
        {diff.ops.map((op, index) => {
          if (op.type === "equal") {
            return <span key={index}>{op.raw.join(" ")} </span>;
          }
          if (op.type === "delete") {
            return (
              <span key={index} className="diff-del">
                {op.raw.join(" ")}{" "}
              </span>
            );
          }
          if (op.type === "insert") {
            return (
              <span key={index} className="diff-ins">
                {op.cleaned.join(" ")}{" "}
              </span>
            );
          }
          return (
            <span key={index}>
              <span className="diff-del">{op.raw.join(" ")}</span>{" "}
              <span className="diff-ins">{op.cleaned.join(" ")}</span>{" "}
            </span>
          );
        })}
      </div>
    </div>
  );
}

export function VerdictCard({
  result,
  elapsedSeconds,
  onTryAgain,
  onNextDrill,
  onPlayDebrief,
  debriefPlaying,
  onOpenLab,
}: Props) {
  const meta = verdictMeta(result.verdict);
  const hasDebriefAudio = Boolean(result.debrief?.audio_url);
  const canSpeak = typeof window !== "undefined" && "speechSynthesis" in window;
  const prismProb = typeof result.prism?.prob === "number" ? Math.round(result.prism.prob * 100) : null;

  return (
    <section className={`verdict-card ${meta.cls}`} aria-live="polite">
      <div className="verdict-head">
        <div>
          <span className={`verdict-badge ${meta.cls}`}>
            {meta.icon}
            {meta.badge}
          </span>
          <h3 className="verdict-title" style={{ marginTop: 10 }}>
            {meta.title}
          </h3>
          <p className="verdict-sub">{meta.sub}</p>
        </div>
        <div className="verdict-time">
          <ClockIcon size={12} style={{ verticalAlign: "-2px", marginRight: 4 }} />
          {elapsedSeconds.toFixed(1)}s
        </div>
      </div>

      {result.block_hits?.length ? (
        <div className="error-banner" role="alert">
          <ShieldCheckIcon size={16} />
          <div>
            {result.block_hits.map((hit) => (
              <div key={hit.rule_id}>
                <strong>Safety blocklist:</strong> {hit.explanation}
                {hit.matched_text ? (
                  <span className="mono" style={{ opacity: 0.8 }}>
                    {" "}
                    (“{hit.matched_text}”)
                  </span>
                ) : null}
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {result.verdict !== "TIMED_OUT" ? (
        <>
          <DiffView diff={result.backtrack_diff} />

          <div className="final-call">
            <div className="diff-label">
              <CheckCircleIcon size={12} /> Final call checked against the SOP
            </div>
            <p>{result.final_action_text || result.cleaned_text || "—"}</p>
          </div>
        </>
      ) : null}

      {result.debrief?.text ? (
        <div className="debrief-box">
          <div className="diff-label">
            <VolumeIcon size={12} /> Debrief
          </div>
          <p>{result.debrief.text}</p>
          <div className="debrief-actions">
            {hasDebriefAudio || canSpeak ? (
              <button className="btn btn-secondary btn-sm" onClick={onPlayDebrief}>
                {debriefPlaying ? <PauseIcon size={13} /> : <PlayIcon size={13} />}
                {debriefPlaying ? "Stop debrief" : "Play debrief"}
              </button>
            ) : null}
            <span className="pill gray">
              {result.debrief.translated ? "Translated with Mayura" : "Debrief in drill language"}
            </span>
          </div>
        </div>
      ) : null}

      <div className="why-line">
        <span>
          <ShieldCheckIcon size={13} /> Checked against verified SOP
        </span>
        <span>
          <ShieldCheckIcon size={13} /> Deterministic blocklist active
        </span>
        {result.prism?.choice ? (
          <span>
            <InfoIcon size={13} /> Safety check: {result.prism.choice.replace(/_/g, " ")}
            {prismProb !== null ? ` (${prismProb}%)` : ""}
          </span>
        ) : result.prism?.error ? (
          <span>
            <InfoIcon size={13} /> AI check unavailable — deterministic SOP used
          </span>
        ) : null}
      </div>

      <div className="verdict-actions">
        <button className="btn btn-primary" onClick={onNextDrill}>
          Back to drills
        </button>
        <button className="btn btn-secondary" onClick={onTryAgain}>
          <RefreshIcon size={15} />
          Try again
        </button>
        <button className="btn btn-ghost" onClick={onOpenLab}>
          <FlaskIcon size={15} />
          Open Beta Lab
        </button>
      </div>
    </section>
  );
}
