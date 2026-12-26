import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ApiError, respondJson, respondMultipart, timeoutDrill } from "../api";
import type { Drill, Poster, PublicConfig, RespondResult } from "../types";
import {
  AlertTriangleIcon,
  ArrowRightIcon,
  CheckIcon,
  ChevronLeftIcon,
  ClockIcon,
  FlaskIcon,
  InfoIcon,
  ListChecksIcon,
  LockIcon,
  MessageIcon,
  MicIcon,
  PauseIcon,
  PlayIcon,
  RefreshIcon,
  SendIcon,
  ShieldCheckIcon,
  ShieldIcon,
  SparklesIcon,
  VolumeIcon,
  XCircleIcon,
} from "./Icons";
import { VerdictCard } from "./VerdictCard";
import { Waveform } from "./Waveform";

export interface CustomAudio {
  panic_url?: string | null;
  dispatcher_url?: string | null;
  panic_text?: string;
  dispatcher_text?: string;
  source?: string;
}

interface Props {
  config: PublicConfig | null;
  drill: Drill | null;
  poster: Poster | null;
  posterAudio: CustomAudio | null;
  runId: string;
  ruleHash: string;
  runToken?: string | null;
  posterToken?: string | null;
  sessionId: string | null;
  panicText: string;
  dispatcherText: string;
  debriefLanguage: string;
  onExit: () => void;
  onNewDrill: () => void;
  onOpenLab: () => void;
  onRestart: () => void;
  onToast: (message: string) => void;
}

type Phase = "ready" | "running" | "submitting" | "result";
type PlayingKind = "panic" | "flash" | "dispatcher" | "debrief" | null;

type SpeechRecognitionLike = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>>; resultIndex: number }) => void) | null;
  onerror: ((event: { error?: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
};

const DRILL_SECONDS = 60;
const MAX_CLIP_MS = 30_000;

function stripNegation(text: string): string {
  const cleaned = text
    .replace(/^\s*(do\s+not|don['’]t|never|avoid|must\s+not|should\s+not)\s+/i, "")
    .replace(/^\s*not\s+/i, "")
    .trim();
  return cleaned || text;
}

function shortHash(hash: string | null | undefined): string {
  if (!hash) return "—";
  return `${hash.slice(0, 12)}…`;
}

function pickMimeType(): string | undefined {
  if (typeof MediaRecorder === "undefined") return undefined;
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
  return candidates.find((type) => MediaRecorder.isTypeSupported(type));
}

export function ActiveDrill({
  config,
  drill,
  poster,
  posterAudio,
  runId,
  ruleHash,
  runToken,
  posterToken,
  sessionId,
  panicText,
  dispatcherText,
  debriefLanguage,
  onExit,
  onNewDrill,
  onOpenLab,
  onRestart,
  onToast,
}: Props) {
  const isCustom = Boolean(poster);
  const languages = drill?.languages ?? (poster ? [poster.language_code] : ["en-IN"]);
  const [drillLang, setDrillLang] = useState<string>(() =>
    languages.includes(debriefLanguage) ? debriefLanguage : languages[0] ?? "en-IN",
  );
  const [phase, setPhase] = useState<Phase>("ready");
  const [needsStart, setNeedsStart] = useState(false);
  const [remainingMs, setRemainingMs] = useState(DRILL_SECONDS * 1000);
  const [elapsedMs, setElapsedMs] = useState(0);
  const [playing, setPlaying] = useState<PlayingKind>(null);
  const [recording, setRecording] = useState(false);
  const [recElapsedMs, setRecElapsedMs] = useState(0);
  const [micLevel, setMicLevel] = useState(0);
  const [micError, setMicError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [result, setResult] = useState<RespondResult | null>(null);
  const [resultElapsed, setResultElapsed] = useState(0);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const playTokenRef = useRef(0);
  const audioTokenRef = useRef(0);
  const phaseRef = useRef<Phase>("ready");
  const beginClockRef = useRef<() => void>(() => undefined);
  const startedAtRef = useRef<number>(0);
  const timerRef = useRef<number | null>(null);
  const submittedRef = useRef(false);
  const pressedRef = useRef(false);
  const mountedRef = useRef(true);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const rafRef = useRef<number | null>(null);
  const recStartRef = useRef<number>(0);
  const recTimerRef = useRef<number | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const speechFinalRef = useRef("");
  const speechInterimRef = useRef("");
  const speechModeRef = useRef(false);

  useEffect(() => {
    phaseRef.current = phase;
  }, [phase]);

  const labels = config?.language_labels ?? {};
  const liveEnabled = Boolean(config?.live_enabled);

  const clips = useMemo(() => {
    if (drill) {
      const entry = drill.audio?.[drillLang] ?? {};
      return {
        panic: entry.panic?.url ?? null,
        flash: entry.flash?.url ?? null,
        dispatcher: entry.dispatcher?.url ?? null,
        panicSource: entry.panic?.source ?? null,
        flashSource: entry.flash?.source ?? null,
      };
    }
    return {
      panic: posterAudio?.panic_url ?? null,
      flash: null,
      dispatcher: posterAudio?.dispatcher_url ?? null,
      panicSource: posterAudio?.source ?? null,
      flashSource: null,
    };
  }, [drill, drillLang, posterAudio]);

  const flashFallback = Boolean(drill && clips.panicSource === "bulbul_v4_flash");

  const currentPanicText = useMemo(() => {
    if (drill) return drill.panic_prompts?.[drillLang] ?? "";
    return panicText || posterAudio?.panic_text || "";
  }, [drill, drillLang, panicText, posterAudio]);

  const currentDispatcherText = useMemo(() => {
    if (drill) return drill.dispatcher_cues?.[drillLang] ?? "";
    return dispatcherText || posterAudio?.dispatcher_text || "";
  }, [drill, drillLang, dispatcherText, posterAudio]);

  const sop = useMemo(() => {
    if (drill) {
      return {
        title: drill.title,
        hazards: drill.hazards,
        dos: drill.critical_dos,
        secondary: drill.secondary_dos ?? [],
        donts: drill.critical_donts,
        verifiedLabel: "Pre-audited SOP",
      };
    }
    return {
      title: poster?.title ?? "Custom poster drill",
      hazards: poster?.hazards ?? [],
      dos: poster?.critical_dos ?? [],
      secondary: [],
      donts: poster?.critical_donts ?? [],
      verifiedLabel: poster?.verified_by === "coordinator" ? "Coordinator-verified SOP" : "Trainee-verified SOP",
    };
  }, [drill, poster]);

  const actions = useMemo(() => {
    if (drill) return drill.actions;
    if (!poster) return [];
    const dos = poster.critical_dos ?? [];
    const donts = poster.critical_donts ?? [];
    const list: string[] = [];
    if (dos.length > 1) list.push(dos.join(" and "));
    if (dos.length > 2) list.push(dos.slice(0, 2).join(" and "));
    else if (dos[0]) list.push(dos[0]);
    donts.slice(0, 2).forEach((d) => list.push(stripNegation(d)));
    return list;
  }, [drill, poster]);

  const pauseAllAudio = useCallback(() => {
    playTokenRef.current += 1;
    const audio = audioRef.current;
    if (audio) {
      audio.pause();
      try {
        audio.currentTime = 0;
      } catch {
        // ignore
      }
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setPlaying(null);
  }, []);

  const speakText = useCallback((text: string, lang: string, kind: PlayingKind) => {
    if (!text || typeof window === "undefined" || !("speechSynthesis" in window)) {
      onToast("Browser speech is unavailable — read the cue on screen.");
      return false;
    }
    window.speechSynthesis.cancel();
    const token = ++playTokenRef.current;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = 0.98;
    utterance.onend = () => {
      if (playTokenRef.current === token) setPlaying(null);
    };
    utterance.onerror = () => {
      if (playTokenRef.current === token) setPlaying(null);
    };
    window.speechSynthesis.speak(utterance);
    setPlaying(kind);
    return true;
  }, [onToast]);

  const playClip = useCallback(
    (url: string | null, kind: PlayingKind, fallbackText?: string, fallbackLang?: string) => {
      if (phaseRef.current === "ready") beginClockRef.current();
      if (playing === kind) {
        pauseAllAudio();
        return;
      }
      pauseAllAudio();
      if (!url) {
        if (fallbackText) {
          speakText(fallbackText, fallbackLang ?? drillLang, kind);
        } else {
          onToast("This audio clip is not available.");
        }
        return;
      }
      const audio = audioRef.current;
      if (!audio) return;
      const token = ++playTokenRef.current;
      audioTokenRef.current = token;
      audio.src = url;
      audio.currentTime = 0;
      setPlaying(kind);
      audio
        .play()
        .then(() => {
          if (mountedRef.current && playTokenRef.current === token) setPlaying(kind);
        })
        .catch(() => {
          if (!mountedRef.current || playTokenRef.current !== token) return;
          setPlaying(null);
          if (fallbackText) {
            speakText(fallbackText, fallbackLang ?? drillLang, kind);
          } else {
            onToast("Audio could not play — tap again or check the clip.");
          }
        });
    },
    [drillLang, onToast, pauseAllAudio, playing, speakText],
  );

  const stopMeter = useCallback(() => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => undefined);
      audioCtxRef.current = null;
    }
    analyserRef.current = null;
    setMicLevel(0);
  }, []);

  const stopRecTimer = useCallback(() => {
    if (recTimerRef.current !== null) {
      window.clearInterval(recTimerRef.current);
      recTimerRef.current = null;
    }
  }, []);

  const cleanupCapture = useCallback(() => {
    stopRecTimer();
    stopMeter();
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onend = null;
        recognitionRef.current.onerror = null;
        recognitionRef.current.onresult = null;
        recognitionRef.current.abort();
      } catch {
        // ignore
      }
      recognitionRef.current = null;
    }
    speechModeRef.current = false;
    recorderRef.current = null;
    chunksRef.current = [];
    setRecording(false);
  }, [stopMeter, stopRecTimer]);

  const finishWithResult = useCallback((res: RespondResult, elapsed: number) => {
    submittedRef.current = true;
    setResult(res);
    setResultElapsed(elapsed);
    setPhase("result");
    setError(null);
    setMicError(null);
  }, []);

  const submitJson = useCallback(
    async (text: string, mode: string) => {
      if (submittedRef.current) return;
      if (phaseRef.current === "ready") beginClockRef.current();
      if (phaseRef.current !== "running") return;
      submittedRef.current = true;
      setPhase("submitting");
      setError(null);
      const elapsed = Math.min(DRILL_SECONDS * 1000, Math.max(0, performance.now() - startedAtRef.current));
      try {
        const res = await respondJson(runId, {
          rule_hash: ruleHash,
          action_text: text,
          raw_transcript: text,
          response_time_ms: Math.round(elapsed),
          language_code: isCustom ? poster?.language_code ?? debriefLanguage : drillLang,
          mode,
          run_token: runToken ?? undefined,
          poster_token: posterToken ?? undefined,
        });
        if (!mountedRef.current) return;
        finishWithResult(res, elapsed / 1000);
      } catch (err) {
        if (!mountedRef.current) return;
        submittedRef.current = false;
        setPhase("running");
        const message =
          err instanceof ApiError
            ? err.status === 409
              ? "This drill turn was already submitted or the SOP changed. Start a new drill."
              : err.detail
            : "Could not reach the server. Check your connection and try again.";
        setError(message);
      }
    },
    [
      debriefLanguage,
      drillLang,
      finishWithResult,
      isCustom,
      poster?.language_code,
      posterToken,
      ruleHash,
      runId,
      runToken,
    ],
  );

  const finishCapture = useCallback(
    async (blob: Blob | null, durationMs: number, transcript?: string) => {
      cleanupCapture();
      if (submittedRef.current || phaseRef.current !== "running") return;
      const elapsed = Math.min(DRILL_SECONDS * 1000, Math.max(0, performance.now() - startedAtRef.current));
      const lang = isCustom ? poster?.language_code ?? debriefLanguage : drillLang;
      if (blob && blob.size > 0 && liveEnabled) {
        submittedRef.current = true;
        setPhase("submitting");
        setError(null);
        try {
          const res = await respondMultipart(runId, {
            rule_hash: ruleHash,
            audio: blob,
            filename: blob.type.includes("mp4") ? "call.mp4" : "call.webm",
            response_time_ms: Math.round(elapsed),
            language_code: lang,
            duration_ms: Math.round(durationMs),
            raw_transcript: transcript || undefined,
            run_token: runToken ?? undefined,
            poster_token: posterToken ?? undefined,
          });
          if (!mountedRef.current) return;
          finishWithResult(res, elapsed / 1000);
        } catch (err) {
          if (!mountedRef.current) return;
          submittedRef.current = false;
          setPhase("running");
          const message =
            err instanceof ApiError
              ? err.status === 413
                ? "That clip was too long — keep your call under 30 seconds."
                : err.status === 409
                  ? "This drill turn was already submitted or the SOP changed. Start a new drill."
                  : err.detail
              : "Could not send the recording. Tap an action or type your call instead.";
          setError(message);
        }
        return;
      }
      if (transcript && transcript.trim()) {
        await submitJson(transcript.trim(), "web_speech");
        return;
      }
      setMicError("Didn't catch that. Hold the button and speak clearly, or tap a SOP action below.");
    },
    [
      cleanupCapture,
      debriefLanguage,
      drillLang,
      finishWithResult,
      isCustom,
      liveEnabled,
      poster?.language_code,
      posterToken,
      ruleHash,
      runId,
      runToken,
      submitJson,
    ],
  );

  const stopCapture = useCallback(
    (discard = false) => {
      pressedRef.current = false;
      const recorder = recorderRef.current;
      if (recorder && recorder.state !== "inactive") {
        if (discard) {
          recorder.onstop = null;
          try {
            recorder.stop();
          } catch {
            // ignore
          }
          cleanupCapture();
        } else {
          try {
            recorder.stop();
          } catch {
            cleanupCapture();
          }
        }
        return;
      }
      if (speechModeRef.current && recognitionRef.current) {
        const recognition = recognitionRef.current;
        if (discard) {
          cleanupCapture();
        } else {
          try {
            recognition.stop();
          } catch {
            cleanupCapture();
          }
        }
        return;
      }
      if (discard) cleanupCapture();
    },
    [cleanupCapture],
  );

  const startWebSpeech = useCallback(() => {
    const w = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionLike;
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
    };
    const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Ctor) {
      setMicError("Voice capture is unavailable in this browser. Tap a SOP action or type your call.");
      setRecording(false);
      return;
    }
    try {
      const recognition = new Ctor();
      recognition.lang = isCustom ? poster?.language_code ?? debriefLanguage : drillLang;
      recognition.continuous = true;
      recognition.interimResults = true;
      speechFinalRef.current = "";
      speechInterimRef.current = "";
      speechModeRef.current = true;
      recognition.onresult = (event) => {
        let interim = "";
        for (let i = event.resultIndex; i < event.results.length; i += 1) {
          const item = event.results[i];
          const text = item?.[0]?.transcript ?? "";
          if ((item as unknown as { isFinal?: boolean }).isFinal) {
            speechFinalRef.current += ` ${text}`;
          } else {
            interim += ` ${text}`;
          }
        }
        speechInterimRef.current = interim;
      };
      recognition.onerror = (event) => {
        const code = event?.error ?? "unknown";
        if (code === "no-speech" || code === "aborted") return;
        setMicError(
          code === "not-allowed" || code === "service-not-allowed"
            ? "Microphone permission was blocked. Tap a SOP action or type your call."
            : "Browser speech could not hear you. Tap a SOP action or type your call.",
        );
        cleanupCapture();
      };
      recognition.onend = () => {
        if (!speechModeRef.current) return;
        const transcript = `${speechFinalRef.current} ${speechInterimRef.current}`.trim();
        const duration = performance.now() - recStartRef.current;
        if (transcript) {
          finishCapture(null, duration, transcript);
        } else {
          cleanupCapture();
          setMicError("Didn't catch that. Hold the button and speak clearly, or tap a SOP action below.");
        }
      };
      recognitionRef.current = recognition;
      recognition.start();
      recStartRef.current = performance.now();
      setRecording(true);
      setMicError(null);
      setRecElapsedMs(0);
      stopRecTimer();
      recTimerRef.current = window.setInterval(() => {
        const elapsed = performance.now() - recStartRef.current;
        setRecElapsedMs(elapsed);
        if (elapsed >= MAX_CLIP_MS) stopCapture(false);
      }, 100);
    } catch {
      setMicError("Voice capture could not start. Tap a SOP action or type your call.");
      cleanupCapture();
    }
  }, [
    cleanupCapture,
    debriefLanguage,
    drillLang,
    finishCapture,
    isCustom,
    poster?.language_code,
    stopCapture,
    stopRecTimer,
  ]);

  const startCapture = useCallback(async () => {
    if (phaseRef.current !== "running" || submittedRef.current || recording) return;
    pauseAllAudio();
    setError(null);
    setMicError(null);
    pressedRef.current = true;

    if (!liveEnabled) {
      startWebSpeech();
      return;
    }

    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      startWebSpeech();
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      if (!pressedRef.current || phaseRef.current !== "running") {
        stream.getTracks().forEach((track) => track.stop());
        if (!pressedRef.current) {
          setMicError("Microphone is ready — hold the button again to record.");
        }
        return;
      }
      streamRef.current = stream;
      const mimeType = pickMimeType();
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      recorderRef.current = recorder;
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onerror = () => {
        cleanupCapture();
        setMicError("Recording failed. Tap a SOP action or type your call.");
      };
      recorder.onstop = () => {
        const duration = performance.now() - recStartRef.current;
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        if (blob.size > 0) {
          finishCapture(blob, duration);
        } else {
          cleanupCapture();
          setMicError("No audio was captured. Hold the button and speak, or tap a SOP action.");
        }
      };
      recorder.start();
      recStartRef.current = performance.now();
      setRecording(true);
      setRecElapsedMs(0);
      stopRecTimer();
      recTimerRef.current = window.setInterval(() => {
        const elapsed = performance.now() - recStartRef.current;
        setRecElapsedMs(elapsed);
        if (elapsed >= MAX_CLIP_MS) stopCapture(false);
      }, 100);

      try {
        const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
        if (AudioCtx) {
          const ctx = new AudioCtx();
          audioCtxRef.current = ctx;
          const source = ctx.createMediaStreamSource(stream);
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 512;
          source.connect(analyser);
          analyserRef.current = analyser;
          const data = new Uint8Array(analyser.fftSize);
          const tick = () => {
            if (!analyserRef.current) return;
            analyserRef.current.getByteTimeDomainData(data);
            let sum = 0;
            for (let i = 0; i < data.length; i += 1) {
              const v = (data[i] - 128) / 128;
              sum += v * v;
            }
            const rms = Math.sqrt(sum / data.length);
            setMicLevel(Math.min(1, rms * 4.5));
            rafRef.current = requestAnimationFrame(tick);
          };
          rafRef.current = requestAnimationFrame(tick);
        }
      } catch {
        // level meter is optional
      }
    } catch {
      if (!pressedRef.current) return;
      setRecording(false);
      setMicError("Microphone permission was blocked or no mic was found. Tap a SOP action or type your call.");
    }
  }, [cleanupCapture, finishCapture, liveEnabled, pauseAllAudio, recording, startWebSpeech, stopCapture, stopRecTimer]);

  const handlePointerDown = useCallback(
    (event: React.PointerEvent<HTMLButtonElement>) => {
      event.preventDefault();
      if (submittedRef.current) return;
      if (phaseRef.current === "ready") {
        beginClockRef.current();
      }
      if (phaseRef.current !== "running") return;
      try {
        event.currentTarget.setPointerCapture(event.pointerId);
      } catch {
        // ignore
      }
      void startCapture();
    },
    [startCapture],
  );

  const handlePointerUp = useCallback(
    (event: React.PointerEvent<HTMLButtonElement>) => {
      event.preventDefault();
      if (!pressedRef.current) return;
      pressedRef.current = false;
      if (recorderRef.current || speechModeRef.current) {
        stopCapture(false);
      }
    },
    [stopCapture],
  );

  useEffect(() => {
    if (!recording) return;
    const endHold = () => {
      if (!pressedRef.current) return;
      pressedRef.current = false;
      stopCapture(false);
    };
    window.addEventListener("pointerup", endHold);
    window.addEventListener("pointercancel", endHold);
    window.addEventListener("blur", endHold);
    return () => {
      window.removeEventListener("pointerup", endHold);
      window.removeEventListener("pointercancel", endHold);
      window.removeEventListener("blur", endHold);
    };
  }, [recording, stopCapture]);

  const handleTimeout = useCallback(async () => {
    if (submittedRef.current || phaseRef.current !== "running") return;
    submittedRef.current = true;
    setPhase("submitting");
    pauseAllAudio();
    stopCapture(true);
    try {
      const res = await timeoutDrill(runId, ruleHash, runToken, posterToken);
      if (!mountedRef.current) return;
      const timeoutResult: RespondResult = {
        run_id: runId,
        verdict: "TIMED_OUT",
        choice: "timed_out",
        prob: 0,
        source: "timeout",
        deterministic_block_hit: false,
        block_hits: [],
        raw_transcript: "",
        cleaned_text: "",
        final_action_text: "",
        backtrack_diff: {
          raw_transcript: "",
          cleaned_text: "",
          ops: [],
          removed_words: [],
          added_words: [],
          removed_count: 0,
          added_count: 0,
          changed: false,
          summary: "",
        },
        debrief: { text: res.debrief.text, audio_url: res.debrief.audio_url, translated: false, ttfa_ms: null },
        prism: { choice: null, prob: null, latency_ms: null, request_id: null, overridden_choice: null, error: null },
        dictate: null,
        rule_hash: ruleHash,
        mode_used: config?.mode ?? "OFFLINE_FALLBACK",
        disclaimer: config?.disclaimer ?? "",
      };
      finishWithResult(timeoutResult, DRILL_SECONDS);
    } catch (err) {
      if (!mountedRef.current) return;
      const message = err instanceof ApiError ? err.detail : "Time ran out, but the server could not record it.";
      setError(message);
      setPhase("result");
      setResult({
        run_id: runId,
        verdict: "TIMED_OUT",
        choice: "timed_out",
        prob: 0,
        source: "timeout",
        deterministic_block_hit: false,
        block_hits: [],
        raw_transcript: "",
        cleaned_text: "",
        final_action_text: "",
        backtrack_diff: {
          raw_transcript: "",
          cleaned_text: "",
          ops: [],
          removed_words: [],
          added_words: [],
          removed_count: 0,
          added_count: 0,
          changed: false,
          summary: "",
        },
        debrief: { text: "Time ran out. Say the first critical action out loud next time.", audio_url: null, translated: false, ttfa_ms: null },
        prism: { choice: null, prob: null, latency_ms: null, request_id: null, overridden_choice: null, error: null },
        dictate: null,
        rule_hash: ruleHash,
        mode_used: config?.mode ?? "OFFLINE_FALLBACK",
        disclaimer: config?.disclaimer ?? "",
      });
      setResultElapsed(DRILL_SECONDS);
    }
  }, [
    config?.disclaimer,
    config?.mode,
    finishWithResult,
    pauseAllAudio,
    posterToken,
    ruleHash,
    runId,
    runToken,
    stopCapture,
  ]);

  const beginClock = useCallback(() => {
    if (phaseRef.current !== "ready") return;
    startedAtRef.current = performance.now();
    setPhase("running");
    phaseRef.current = "running";
    setNeedsStart(false);
    setRemainingMs(DRILL_SECONDS * 1000);
    setElapsedMs(0);
    if (timerRef.current !== null) window.clearInterval(timerRef.current);
    timerRef.current = window.setInterval(() => {
      const elapsed = performance.now() - startedAtRef.current;
      const remaining = Math.max(0, DRILL_SECONDS * 1000 - elapsed);
      setElapsedMs(elapsed);
      setRemainingMs(remaining);
      if (remaining <= 0) {
        if (timerRef.current !== null) {
          window.clearInterval(timerRef.current);
          timerRef.current = null;
        }
        void handleTimeout();
      }
    }, 100);
  }, [handleTimeout]);

  beginClockRef.current = beginClock;

  const attemptStart = useCallback(() => {
    pauseAllAudio();
    setError(null);
    setMicError(null);
    const audio = audioRef.current;
    if (clips.panic && audio) {
      const token = ++playTokenRef.current;
      audioTokenRef.current = token;
      audio.src = clips.panic;
      audio.currentTime = 0;
      setPlaying("panic");
      audio
        .play()
        .then(() => {
          if (!mountedRef.current || playTokenRef.current !== token) return;
          beginClock();
        })
        .catch(() => {
          if (!mountedRef.current || playTokenRef.current !== token) return;
          setPlaying(null);
          if (phaseRef.current === "ready") setNeedsStart(true);
        });
      return;
    }
    beginClock();
    if (currentPanicText) {
      speakText(currentPanicText, drillLang, "panic");
    }
  }, [beginClock, clips.panic, currentPanicText, drillLang, pauseAllAudio, speakText]);

  useEffect(() => {
    mountedRef.current = true;
    const audio = new Audio();
    audio.preload = "auto";
    audio.onended = () => {
      if (audioTokenRef.current === playTokenRef.current) setPlaying(null);
    };
    audio.onerror = () => {
      if (audioTokenRef.current === playTokenRef.current) setPlaying(null);
    };
    audioRef.current = audio;
    return () => {
      mountedRef.current = false;
      if (timerRef.current !== null) window.clearInterval(timerRef.current);
      audio.pause();
      audio.src = "";
      if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
      cleanupCapture();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    attemptStart();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (phase === "running") {
      setNeedsStart(false);
    }
  }, [phase]);

  const handleLanguageChange = (code: string) => {
    pauseAllAudio();
    setDrillLang(code);
  };

  const handleAction = (text: string) => {
    if (phaseRef.current === "ready") beginClockRef.current();
    pauseAllAudio();
    void submitJson(text, "one_tap");
  };

  const handleTypedSubmit = () => {
    const text = typed.trim();
    if (!text) return;
    if (phaseRef.current === "ready") beginClockRef.current();
    pauseAllAudio();
    setTyped("");
    void submitJson(text, "typed");
  };

  const handlePlayDebrief = () => {
    if (!result) return;
    if (playing === "debrief") {
      pauseAllAudio();
      return;
    }
    if (result.debrief?.audio_url) {
      playClip(result.debrief.audio_url, "debrief");
    } else if (result.debrief?.text) {
      speakText(result.debrief.text, isCustom ? debriefLanguage : drillLang, "debrief");
    }
  };

  const remainingSeconds = Math.ceil(remainingMs / 1000);
  const progress = Math.max(0, Math.min(100, (remainingMs / (DRILL_SECONDS * 1000)) * 100));
  const timerClass = phase === "result" || remainingMs <= 0 ? "timer-ring done" : remainingMs <= 10_000 ? "timer-ring warn" : "timer-ring";
  const waveMode = recording ? "recording" : playing === "flash" ? "flash" : "panic";
  const waveActive = playing !== null && !recording;
  const canCall = (phase === "running" || phase === "ready") && !submittedRef.current;
  const isSubmitting = phase === "submitting";
  const modeLabel = config?.mode === "LIVE" ? "Live Sarvam APIs" : "Offline demo";
  const langLabel = labels[drillLang] ?? drillLang;
  const debriefLabel = labels[debriefLanguage] ?? debriefLanguage;

  return (
    <>
      <div className="drill-top">
        <div className="drill-top-left">
          <button className="icon-btn back-btn" onClick={onExit} aria-label="Back to drills">
            <ChevronLeftIcon size={18} />
          </button>
          <div className="drill-title-block">
            <h2>{sop.title}</h2>
            <p>
              {isCustom
                ? "Custom poster drill · verified SOP locked · 60 seconds on the clock"
                : `${drill?.subtitle ?? ""} · 60 seconds on the clock`}
            </p>
          </div>
        </div>
        <div className="drill-top-right">
          {languages.length > 1 ? (
            <div className="lang-pills" role="group" aria-label="Drill language">
              {languages.map((code) => (
                <button
                  key={code}
                  className={`lang-pill ${code === drillLang ? "active" : ""}`}
                  onClick={() => handleLanguageChange(code)}
                >
                  {labels[code] ?? code}
                </button>
              ))}
            </div>
          ) : (
            <span className="lang-chip">{langLabel}</span>
          )}
          <button className="btn btn-secondary btn-sm" onClick={onOpenLab}>
            <FlaskIcon size={14} />
            <span className="btn-label">Beta Lab</span>
          </button>
          <button className="btn btn-secondary btn-sm" onClick={onNewDrill}>
            <RefreshIcon size={14} />
            <span className="btn-label">New Drill</span>
          </button>
        </div>
      </div>

      <div className="drill-grid-main">
        <div className="stack">
          <section className="card stage-card">
            <div className="stage-head">
              <div className="stage-status">
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <span className={`status-pill ${liveEnabled ? "live" : "offline"}`}>{modeLabel}</span>
                  {recording ? <span className="status-pill recording">● Recording</span> : null}
                  {phase === "result" ? <span className="status-pill">Drill complete</span> : null}
                </div>
                <div className="stage-title">
                  {phase === "result" ? "Verdict is in" : needsStart ? "Ready when you are" : "Hear the panic. Make the call."}
                </div>
                <div className="stage-sub">
                  {phase === "result"
                    ? "Replay the panic and Flash Mode clips to hear the difference."
                    : needsStart
                      ? "Tap below to play the panic clip and start the 60-second clock."
                      : "The clock is running. Hold Push-to-Call and say exactly what you would do."}
                </div>
              </div>
              <div className={timerClass} style={{ "--progress": progress } as React.CSSProperties}>
                <div className="timer-inner">
                  <div className="timer-value">{phase === "result" ? "0" : remainingSeconds}</div>
                  <div className="timer-label">{phase === "result" ? "time up" : "sec left"}</div>
                </div>
              </div>
            </div>

            <Waveform active={waveActive} mode={waveMode} level={micLevel} bars={44} seed={drillLang.length + 5} />

            {needsStart ? (
              <div style={{ marginBottom: 14 }}>
                <button className="btn btn-primary btn-block" onClick={attemptStart}>
                  <PlayIcon size={15} />
                  Play panic &amp; start 60s clock
                </button>
              </div>
            ) : null}

            <div className="stage-controls">
              <button
                className={`play-btn ${playing === "panic" ? "playing" : ""}`}
                onClick={() => playClip(clips.panic, "panic", currentPanicText, drillLang)}
                disabled={phase === "ready" && needsStart}
              >
                {playing === "panic" ? <PauseIcon size={14} /> : <PlayIcon size={14} />}
                {playing === "panic" ? "Pause panic clip" : "Play panic clip"}
              </button>
              <button
                className={`play-btn ${playing === "dispatcher" ? "playing" : ""}`}
                onClick={() => playClip(clips.dispatcher, "dispatcher", currentDispatcherText, drillLang)}
                disabled={phase === "ready" && needsStart}
              >
                {playing === "dispatcher" ? <PauseIcon size={14} /> : <VolumeIcon size={14} />}
                {playing === "dispatcher" ? "Pause dispatcher cue" : "Play dispatcher cue"}
              </button>
              <span className="pill gray" style={{ alignSelf: "center" }}>
                <ClockIcon size={11} /> 60s drill · {langLabel}
              </span>
            </div>

            <div className="voice-contrast">
              <div className={`voice-card ${playing === "flash" ? "flash-active" : ""}`}>
                <div className="voice-card-head">
                  <h4>Flash Mode</h4>
                  <span className="voice-badge cool">Calm baseline</span>
                </div>
                <p>
                  Bulbul v4 Flash reads the cue evenly — no shouting, no coughs. Compare it with the panic
                  clip.
                </p>
                <button
                  className={`play-btn ${playing === "flash" ? "playing" : ""}`}
                  onClick={() => playClip(clips.flash, "flash", currentDispatcherText, drillLang)}
                  disabled={phase === "ready" && needsStart}
                >
                  {playing === "flash" ? <PauseIcon size={13} /> : <PlayIcon size={13} />}
                  {playing === "flash" ? "Pause Flash Mode" : "Play Flash Mode"}
                </button>
              </div>
              <div className={`voice-card ${playing === "panic" ? "active" : ""}`}>
                <div className="voice-card-head">
                  <h4>Latest TTS model</h4>
                  <span className="voice-badge hot">Shouted panic</span>
                </div>
                <p>
                  Shouted panic, smoke coughs, and fear — the way a real emergency sounds. Pre-audited clip.
                </p>
                <button
                  className={`play-btn ${playing === "panic" ? "playing" : ""}`}
                  onClick={() => playClip(clips.panic, "panic", currentPanicText, drillLang)}
                  disabled={phase === "ready" && needsStart}
                >
                  {playing === "panic" ? <PauseIcon size={13} /> : <PlayIcon size={13} />}
                  {playing === "panic" ? "Pause panic clip" : "Play panic clip"}
                </button>
              </div>
            </div>
            {flashFallback ? (
              <div className="info-banner" style={{ marginTop: 10 }}>
                <InfoIcon size={14} />
                <span>
                  No suspense voice for {langLabel} yet — this drill uses Bulbul v4 Flash as a calm
                  fallback voice.
                </span>
              </div>
            ) : null}
          </section>

          {result ? (
            <VerdictCard
              result={result}
              elapsedSeconds={resultElapsed}
              onTryAgain={onRestart}
              onNextDrill={onExit}
              onPlayDebrief={handlePlayDebrief}
              debriefPlaying={playing === "debrief"}
              onOpenLab={onOpenLab}
            />
          ) : (
            <section className="card call-card">
              <div className="call-head">
                <div>
                  <h3>Your turn — make the call</h3>
                  <p>
                    Hold Push-to-Call and say exactly what you would do. All drill audio pauses the moment
                    you press, so the mic stays echo-free.
                  </p>
                </div>
                <span className="pill amber">
                  <ClockIcon size={11} /> {remainingSeconds}s left
                </span>
              </div>

              <div className="ptt-wrap">
                <button
                  className={`ptt-btn ${recording ? "recording" : ""}`}
                  onPointerDown={handlePointerDown}
                  onPointerUp={handlePointerUp}
                  onPointerCancel={handlePointerUp}
                  onLostPointerCapture={(event) => {
                    if (pressedRef.current) handlePointerUp(event);
                  }}
                  onContextMenu={(event) => event.preventDefault()}
                  disabled={!canCall || isSubmitting}
                  aria-label="Hold to call"
                >
                  <span className="ptt-icon">
                    {isSubmitting ? <span className="spinner" /> : <MicIcon size={24} />}
                  </span>
                  <span className="ptt-text">
                    <strong>
                      {isSubmitting
                        ? "Checking your call…"
                        : recording
                          ? "Listening… release to send"
                          : "Hold to Call"}
                    </strong>
                    <span>
                      {recording
                        ? `${(recElapsedMs / 1000).toFixed(1)}s · max 30s · all audio paused`
                        : isSubmitting
                          ? "Checking against the verified SOP and safety blocklist."
                          : "Pauses all drill audio before the mic opens."}
                    </span>
                  </span>
                </button>

                {recording ? (
                  <div className="ptt-meter" aria-hidden="true">
                    {Array.from({ length: 18 }).map((_, index) => (
                      <span
                        key={index}
                        className="mbar"
                        style={{
                          height: `${Math.max(4, Math.min(22, micLevel * 22 * (0.55 + ((index * 7) % 10) / 14)))}px`,
                        }}
                      />
                    ))}
                  </div>
                ) : null}

                <div className="ptt-hint">
                  {liveEnabled ? (
                    <>
                      <strong>Live voice capture:</strong> release to send your call to Sarvam Dictate. Mic
                      blocked? Tap a SOP action or type your call — the clock keeps running.
                    </>
                  ) : (
                    <>
                      <strong>Offline demo:</strong> voice uses your browser&apos;s speech engine. Mic
                      blocked? Tap a SOP action or type your call — the clock keeps running.
                    </>
                  )}
                </div>
              </div>

              {micError ? (
                <div className="error-banner" role="alert">
                  <AlertTriangleIcon size={16} />
                  <span>{micError}</span>
                </div>
              ) : null}
              {error ? (
                <div className="error-banner" role="alert">
                  <AlertTriangleIcon size={16} />
                  <span>{error}</span>
                </div>
              ) : null}
              {isSubmitting ? (
                <div className="info-banner">
                  <span className="spinner" />
                  <span>Checking your call against the verified SOP…</span>
                </div>
              ) : null}

              <div className="divider-label">Or tap a SOP action</div>
              <div className="action-grid">
                {actions.map((action, index) => (
                  <button
                    key={`${index}-${action}`}
                    className="action-btn"
                    onClick={() => handleAction(action)}
                    disabled={!canCall || isSubmitting}
                  >
                    <MessageIcon size={15} className="ab-icon" />
                    <span>{action}</span>
                  </button>
                ))}
              </div>

              <div className="divider-label">Or type your call</div>
              <div className="type-row">
                <input
                  className="text-input"
                  value={typed}
                  onChange={(event) => setTyped(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") handleTypedSubmit();
                  }}
                  placeholder="e.g. Turn off the stove and cover the pan with a metal lid"
                  disabled={!canCall || isSubmitting}
                  aria-label="Type your emergency action"
                />
                <button
                  className="btn btn-primary"
                  onClick={handleTypedSubmit}
                  disabled={!canCall || isSubmitting || !typed.trim()}
                >
                  <SendIcon size={15} />
                  Send call
                </button>
              </div>
            </section>
          )}
        </div>

        <div className="stack">
          {result ? (
            <section className="card">
              <div className="card-head">
                <div className="card-title">
                  <ListChecksIcon size={17} />
                  {sop.verifiedLabel}
                </div>
                <span className="verified-badge">
                  <ShieldCheckIcon size={12} /> Unlocked
                </span>
              </div>

              {sop.hazards.length ? (
                <div className="hazard-list">
                  {sop.hazards.map((hazard, index) => (
                    <span className="hazard-chip" key={`${index}-${hazard}`}>
                      <AlertTriangleIcon size={12} />
                      {hazard}
                    </span>
                  ))}
                </div>
              ) : null}

              <div className="sop-section">
                <div className="sop-section-title do">
                  <CheckIcon size={13} /> Do this
                </div>
                <ul className="sop-list">
                  {sop.dos.map((item, index) => (
                    <li className="sop-item do" key={`${index}-${item}`}>
                      <CheckIcon size={14} className="sop-icon" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {sop.secondary.length ? (
                <div className="sop-section">
                  <div className="sop-section-title">
                    <SparklesIcon size={13} /> Also good
                  </div>
                  <ul className="sop-list">
                    {sop.secondary.map((item, index) => (
                      <li className="sop-item secondary" key={`${index}-${item}`}>
                        <CheckIcon size={13} className="sop-icon" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}

              <div className="sop-section">
                <div className="sop-section-title dont">
                  <XCircleIcon size={13} /> Never do this
                </div>
                <ul className="sop-list">
                  {sop.donts.map((item, index) => (
                    <li className="sop-item dont" key={`${index}-${item}`}>
                      <XCircleIcon size={14} className="sop-icon" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </section>
          ) : (
            <section className="card">
              <div className="card-head">
                <div className="card-title">
                  <LockIcon size={17} />
                  Verified SOP
                </div>
                <span className="pill amber">
                  <LockIcon size={11} /> Locked
                </span>
              </div>

              {sop.hazards.length ? (
                <>
                  <div className="sop-section-title" style={{ marginBottom: 7 }}>
                    Situation
                  </div>
                  <div className="hazard-list">
                    {sop.hazards.map((hazard, index) => (
                      <span className="hazard-chip" key={`${index}-${hazard}`}>
                        <AlertTriangleIcon size={12} />
                        {hazard}
                      </span>
                    ))}
                  </div>
                </>
              ) : null}

              <div className="sim-note" style={{ marginTop: 0, paddingTop: 0, borderTop: 0 }}>
                <LockIcon size={14} />
                <span>
                  The Do&apos;s and Don&apos;ts stay hidden while the clock runs. Make your call first — the
                  verified SOP unlocks with your verdict.
                </span>
              </div>
            </section>
          )}

          <section className="card session-card">
            <div className="card-head">
              <div className="card-title">
                <ShieldIcon size={17} />
                Drill session
              </div>
              <span className="rule-hash" title={ruleHash}>
                {shortHash(ruleHash)}
              </span>
            </div>
            <div className="kv">
              <div className="kv-row">
                <span className="k">Mode</span>
                <span className="v">{modeLabel}</span>
              </div>
              <div className="kv-row">
                <span className="k">Debrief language</span>
                <span className="v">{debriefLabel}</span>
              </div>
              <div className="kv-row">
                <span className="k">Session</span>
                <span className="v">{sessionId ? `${sessionId.slice(0, 8)}…` : "—"}</span>
              </div>
              <div className="kv-row">
                <span className="k">Run</span>
                <span className="v">{runId.slice(0, 8)}…</span>
              </div>
            </div>
            <div className="sim-note">
              <InfoIcon size={14} />
              <span>
                Training simulation only — follow certified local emergency protocols &amp; dial 112 in any
                real emergency.
              </span>
            </div>
            <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
              <button className="btn btn-secondary btn-sm" onClick={onOpenLab}>
                <FlaskIcon size={14} />
                Beta Lab
              </button>
              <button className="btn btn-ghost btn-sm" onClick={onExit}>
                All drills
                <ArrowRightIcon size={14} />
              </button>
            </div>
          </section>
        </div>
      </div>
    </>
  );
}
