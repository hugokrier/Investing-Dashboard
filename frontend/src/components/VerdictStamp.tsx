type Tone = "strong" | "moderate" | "watch" | "fail" | "neutral";

function classify(verdict: string | null | undefined): { tone: Tone; label: string } {
  if (!verdict) return { tone: "neutral", label: "UNSCORED" };
  const v = verdict.toLowerCase();
  if (v.includes("strong")) return { tone: "strong", label: "STRONG VALUE" };
  if (v.includes("critical") || v.includes("watch")) return { tone: "watch", label: "WATCH" };
  if (v.includes("moderate")) return { tone: "moderate", label: "MODERATE" };
  if (v.includes("fair") || v.includes("stretched")) return { tone: "moderate", label: "FAIR VALUE" };
  if (v.includes("fails") || v.includes("avoid")) return { tone: "fail", label: "FAILS CRITERIA" };
  return { tone: "neutral", label: verdict.replace(/[^\x20-\x7E]/g, "").trim().toUpperCase() || "UNSCORED" };
}

export default function VerdictStamp({ verdict, size = "md" }: { verdict?: string | null; size?: "sm" | "md" | "lg" }) {
  const { tone, label } = classify(verdict);
  return (
    <span className={`stamp stamp--${tone} stamp--${size}`} title={verdict ?? undefined}>
      {label}
    </span>
  );
}
