import { motion } from "framer-motion";
import type { AnalysisResult } from "@/lib/types";
import { ExternalLink, Globe, BookOpen, Cpu, Sparkles } from "lucide-react";

function Card({
  icon,
  title,
  tone = "default",
  children,
  delay = 0,
}: {
  icon: React.ReactNode;
  title: string;
  tone?: "default" | "weak";
  children: React.ReactNode;
  delay?: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay, ease: [0.16, 1, 0.3, 1] }}
      className={`rounded-2xl border bg-card p-5 transition-colors ${
        tone === "weak" ? "border-dashed opacity-80" : ""
      }`}
    >
      <div className="mb-3 flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-muted">
          {icon}
        </div>
        <h3 className="font-display text-sm font-bold uppercase tracking-wider">
          {title}
        </h3>
      </div>
      <div className="space-y-2 text-sm">{children}</div>
    </motion.div>
  );
}

export function EvidenceSummaryCards({ result }: { result: AnalysisResult }) {
  const r = result.reasoning;
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      <Card icon={<Globe className="h-4 w-4" />} title="News API" delay={0}>
        <div className="flex items-center justify-between">
          <span className="text-muted-foreground">Verdict</span>
          <span className="font-mono text-xs">{result.apiVerdict}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-muted-foreground">Evidence</span>
          <span className="font-display text-lg font-semibold">
            {result.apiEvidenceScore.toFixed(0)}%
          </span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-muted">
          <div
            className="h-full bg-foreground"
            style={{ width: `${result.apiEvidenceScore}%` }}
          />
        </div>
      </Card>

      <Card
        icon={<BookOpen className="h-4 w-4" />}
        title="Wikipedia"
        tone={result.wiki ? "default" : "weak"}
        delay={0.06}
      >
        {result.wiki ? (
          <>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Credibility</span>
              <span className="font-semibold">
                {String(result.wiki.credibility ?? "—")}
              </span>
            </div>
            <p className="line-clamp-4 text-foreground/80">
              {result.wiki.summary ?? "No summary."}
            </p>
          </>
        ) : (
          <p className="text-muted-foreground">No Wikipedia context found.</p>
        )}
      </Card>

      <Card
        icon={<Cpu className="h-4 w-4" />}
        title="mBERT Model"
        tone={result.mbert ? "default" : "weak"}
        delay={0.12}
      >
        {result.mbert ? (
          <>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Label</span>
              <span className="font-mono text-xs uppercase">
                {result.mbert.effective_label ?? result.mbert.label ?? "—"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Calibrated</span>
              <span className="font-display text-lg font-semibold">
                {(
                  ((result.mbert.calibrated_confidence ?? 0) > 1
                    ? result.mbert.calibrated_confidence!
                    : (result.mbert.calibrated_confidence ?? 0) * 100) || 0
                ).toFixed(0)}
                %
              </span>
            </div>
          </>
        ) : (
          <p className="text-muted-foreground">No model output available.</p>
        )}
      </Card>

      <Card
        icon={<Sparkles className="h-4 w-4" />}
        title="LLM Reasoning"
        delay={0.18}
      >
        <div className="flex flex-wrap gap-1.5">
          {r.tone && <Tag k="Tone" v={r.tone} />}
          {r.sensationalism && <Tag k="Sensational" v={r.sensationalism} />}
          {r.bias && <Tag k="Bias" v={r.bias} />}
        </div>
        {r.explanation && (
          <p className="line-clamp-4 text-foreground/80">{r.explanation}</p>
        )}
      </Card>
    </div>
  );
}

function Tag({ k, v }: { k: string; v: string }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2 py-0.5 font-mono text-[10px]">
      <span className="text-muted-foreground">{k}:</span>
      <span className="font-semibold">{v}</span>
    </span>
  );
}

export function HeadlineList({ result }: { result: AnalysisResult }) {
  if (!result.articles.length) {
    return (
      <div className="rounded-2xl border border-dashed p-6 text-center">
        <p className="text-sm text-muted-foreground">
          No related headlines found.
        </p>
      </div>
    );
  }
  return (
    <div className="overflow-hidden rounded-2xl border bg-card">
      <div className="border-b px-5 py-3">
        <h3 className="font-display text-sm font-bold uppercase tracking-wider">
          Source Headlines
        </h3>
      </div>
      <ul className="divide-y">
        {result.articles.map((a, i) => (
          <motion.li
            key={i}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.05 * i, duration: 0.4 }}
            className="flex items-start justify-between gap-4 px-5 py-4 hover:bg-muted/40"
          >
            <div className="min-w-0">
              <p className="truncate font-medium">{a.title}</p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                {a.source ?? "Unknown source"}
                {a.overlap_score !== undefined &&
                  ` · overlap ${(a.overlap_score > 1
                    ? a.overlap_score
                    : a.overlap_score * 100
                  ).toFixed(0)}%`}
              </p>
            </div>
            {a.url && (
              <a
                href={a.url}
                target="_blank"
                rel="noreferrer noopener"
                className="inline-flex shrink-0 items-center gap-1 rounded-full border px-3 py-1 text-xs hover:bg-foreground hover:text-background"
              >
                Open <ExternalLink className="h-3 w-3" />
              </a>
            )}
          </motion.li>
        ))}
      </ul>
    </div>
  );
}
