export type TelemetrySource = "live" | "seeded_fixture";

export function telemetrySource(row: Record<string, unknown>): TelemetrySource {
  if (row.row_source === "live") return "live";
  const extra = row.extra;
  if (extra && typeof extra === "object" && !Array.isArray(extra)) {
    if ((extra as Record<string, unknown>).source_kind === "live") return "live";
  }
  return "seeded_fixture";
}

export function telemetrySourceLabel(source: TelemetrySource): string {
  return source === "live" ? "Live this instance" : "Seeded spike fixtures";
}
