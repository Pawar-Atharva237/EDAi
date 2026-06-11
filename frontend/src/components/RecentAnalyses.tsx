import type { AnalysisResult } from "@/lib/types";
import { Clock, Trash2 } from "lucide-react";
import { motion } from "framer-motion";

interface Props {
  items: AnalysisResult[];
  onSelect: (r: AnalysisResult) => void;
  onClear?: () => void;
}

const verdictColor = {
  REAL: "bg-truth",
  FAKE: "bg-fake",
  UNCERTAIN: "bg-uncertain",
} as const;

export function RecentAnalyses({ items, onSelect, onClear }: Props) {
  if (!items.length) return null;
  return (
    <section className="rounded-3xl border bg-card p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="font-display text-sm font-bold uppercase tracking-wider">
            Analysis History
          </h3>
          <p className="mt-1 text-xs text-muted-foreground">
            Stored in this browser with news text, date, verdict, and confidence.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {onClear && (
            <button
              onClick={onClear}
              className="rounded-full border p-2 text-muted-foreground transition hover:text-foreground"
              aria-label="Clear analysis history"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          )}
          <Clock className="h-4 w-4 text-muted-foreground" />
        </div>
      </div>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {items.map((r, i) => (
          <motion.button
            key={r.id}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
            onClick={() => onSelect(r)}
            className="group rounded-2xl border bg-background p-3 text-left transition hover:border-foreground"
          >
            <div className="mb-2 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <span
                  className={`h-2 w-2 rounded-full ${verdictColor[r.authenticity]}`}
                />
                <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                  {r.authenticity}
                </span>
              </div>
              <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                {r.confidence}
              </span>
            </div>
            <p className="line-clamp-2 text-xs text-foreground/80">
              {r.query}
            </p>
            <div className="mt-2 flex items-center justify-between text-[10px] text-muted-foreground">
              <span>{new Date(r.createdAt).toLocaleDateString()}</span>
              <span>{new Date(r.createdAt).toLocaleTimeString()}</span>
            </div>
          </motion.button>
        ))}
      </div>
    </section>
  );
}
