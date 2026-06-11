import { motion } from "framer-motion";
import type { AnalysisResult } from "@/lib/types";

const verdictStyles: Record<
  AnalysisResult["authenticity"],
  { bg: string; ring: string; text: string; label: string; emoji: string }
> = {
  REAL: {
    bg: "bg-truth/10",
    ring: "ring-truth/30",
    text: "text-truth-foreground",
    label: "Likely Real",
    emoji: "✓",
  },
  FAKE: {
    bg: "bg-fake/10",
    ring: "ring-fake/30",
    text: "text-fake",
    label: "Likely Fake",
    emoji: "✕",
  },
  UNCERTAIN: {
    bg: "bg-uncertain/15",
    ring: "ring-uncertain/40",
    text: "text-uncertain-foreground",
    label: "Uncertain",
    emoji: "?",
  },
};

export function VerdictCard({ result }: { result: AnalysisResult }) {
  const v = verdictStyles[result.authenticity];
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
      className={`relative overflow-hidden rounded-3xl border p-8 ring-1 ${v.bg} ${v.ring}`}
    >
      <div className="absolute -right-10 -top-10 h-48 w-48 rounded-full bg-current opacity-5" />
      <div className="flex flex-wrap items-start justify-between gap-6">
        <div>
          <div className="mb-3 flex items-center gap-3">
            <span
              className={`flex h-12 w-12 items-center justify-center rounded-2xl text-2xl font-bold ${v.text} bg-background/60 backdrop-blur`}
            >
              {v.emoji}
            </span>
            <div>
              <p className="text-xs uppercase tracking-[0.25em] text-muted-foreground">
                Final Verdict
              </p>
              <h2 className="font-display text-4xl font-bold tracking-tight md:text-5xl">
                {result.authenticity}
              </h2>
            </div>
          </div>
          <p className={`text-base ${v.text} max-w-xl text-balance`}>
            {v.label}. {result.finalReason}
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            {result.signalsUsed.map((signal) => (
              <span
                key={signal}
                className="rounded-full border bg-background/70 px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider text-muted-foreground"
              >
                {signal}
              </span>
            ))}
          </div>
        </div>
        <div className="flex flex-col items-end gap-2">
          <ConfidencePill level={result.confidence} />
          <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            lang · {result.language}
          </span>
        </div>
      </div>
    </motion.div>
  );
}

export function ConfidencePill({
  level,
}: {
  level: AnalysisResult["confidence"];
}) {
  const map = {
    High: "bg-ink text-background",
    Medium: "bg-muted text-foreground border",
    Low: "bg-background text-muted-foreground border border-dashed",
  } as const;
  const dot = {
    High: "bg-truth",
    Medium: "bg-uncertain",
    Low: "bg-fake",
  } as const;
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold uppercase tracking-wider ${map[level]}`}
    >
      <span className={`h-2 w-2 rounded-full ${dot[level]}`} />
      {level} Confidence
    </span>
  );
}
