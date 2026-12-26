import { useMemo } from "react";

interface WaveformProps {
  active?: boolean;
  mode?: "panic" | "flash" | "recording" | "idle";
  level?: number;
  bars?: number;
  seed?: number;
}

export function Waveform({ active = false, mode = "panic", level = 0, bars = 36, seed = 7 }: WaveformProps) {
  const heights = useMemo(() => {
    let s = seed;
    return Array.from({ length: bars }, (_, i) => {
      s = (s * 9301 + 49297) % 233280;
      const r = s / 233280;
      const base = 0.22 + r * 0.72;
      const env = 0.55 + 0.45 * Math.sin((i / Math.max(1, bars - 1)) * Math.PI);
      return Math.min(1, base * env + 0.12);
    });
  }, [bars, seed]);

  const cls = [
    "waveform",
    active ? "playing" : "",
    mode === "flash" ? "flash" : "",
    mode === "recording" ? "recording" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={cls} aria-hidden="true">
      {heights.map((h, i) => {
        const style =
          active && mode !== "recording"
            ? {
                animationDelay: `${(i % 9) * 0.07}s`,
                animationDuration: `${0.72 + (i % 5) * 0.09}s`,
              }
            : mode === "recording"
              ? { transform: `scaleY(${Math.max(0.12, Math.min(1, level * (0.45 + h * 0.75)))})` }
              : { transform: `scaleY(${Math.max(0.12, h * 0.55)})` };
        return <span key={i} className="wave-bar" style={style} />;
      })}
    </div>
  );
}
