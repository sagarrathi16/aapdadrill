import type { BacktrackDiff } from "../types";

export interface DiffToken {
  kind: "equal" | "removed" | "added";
  text: string;
}

export function stripNegation(text: string): string {
  const cleaned = text
    .replace(/^\s*(do\s+not|don['’]t|never|avoid|must\s+not|should\s+not)\s+/i, "")
    .replace(/^\s*not\s+/i, "")
    .trim();
  return cleaned || text;
}

export function buildDiffTokens(
  diff: BacktrackDiff | null | undefined,
  rawFallback = "",
  cleanedFallback = "",
): DiffToken[] {
  const tokens: DiffToken[] = [];
  for (const op of diff?.ops ?? []) {
    const rawText = (op.raw ?? []).join(" ").trim();
    const cleanedText = (op.cleaned ?? []).join(" ").trim();
    if (op.type === "equal") {
      if (rawText) tokens.push({ kind: "equal", text: rawText });
    } else if (op.type === "delete") {
      if (rawText) tokens.push({ kind: "removed", text: rawText });
    } else if (op.type === "insert") {
      if (cleanedText) tokens.push({ kind: "added", text: cleanedText });
    } else {
      if (rawText) tokens.push({ kind: "removed", text: rawText });
      if (cleanedText) tokens.push({ kind: "added", text: cleanedText });
    }
  }
  if (!tokens.length) {
    const text = (cleanedFallback || rawFallback || "").trim();
    if (text) tokens.push({ kind: "equal", text });
  }
  return tokens;
}

export function splitCustomActions(
  dos: string[],
  donts: string[],
): { safe: string[]; unsafe: string[] } {
  const cleanDos = dos.map((item) => item.trim()).filter(Boolean);
  const cleanDonts = donts.map((item) => item.trim()).filter(Boolean);
  const safe: string[] = [];
  if (cleanDos.length > 1) safe.push(cleanDos.join(" and "));
  if (cleanDos.length > 2) safe.push(cleanDos.slice(0, 2).join(" and "));
  else if (cleanDos[0]) safe.push(cleanDos[0]);
  const unsafe = cleanDonts.slice(0, 2).map(stripNegation);
  return { safe, unsafe };
}
