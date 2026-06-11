import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Moon, Sun, ToggleLeft, ToggleRight, AlertCircle } from "lucide-react";
import { useApp } from "@/lib/store";
import { analyzeClaim } from "@/lib/api";
import { NewsInputPanel } from "@/components/NewsInputPanel";
import { LoadingOverlay } from "@/components/LoadingOverlay";
import { VerdictCard } from "@/components/VerdictCard";
import { Speedometer } from "@/components/Speedometer";
import { ContradictionAlert } from "@/components/ContradictionAlert";
import {
  EvidenceSummaryCards,
  HeadlineList,
} from "@/components/EvidenceCards";
import { RecentAnalyses } from "@/components/RecentAnalyses";
import { ExportActions } from "@/components/ExportActions";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Fake News Intelligence — Verify Any Claim" },
      {
        name: "description",
        content:
          "Analyze news claims with AI: animated truth and fake gauges, evidence cards, and source headlines.",
      },
      { property: "og:title", content: "Fake News Intelligence" },
      {
        property: "og:description",
        content:
          "Editorial-grade AI fake news detector with animated speedometers and evidence breakdown.",
      },
    ],
  }),
  component: HomePage,
});

function HomePage() {
  const {
    current,
    status,
    error,
    recent,
    mockMode,
    darkMode,
    setStatus,
    setError,
    setCurrent,
    pushRecent,
    clearRecent,
    toggleMock,
    toggleDark,
  } = useApp();

  const [lastQuery, setLastQuery] = useState<string>("");

  useEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.classList.toggle("dark", darkMode);
    }
  }, [darkMode]);

  const run = async (text: string) => {
    setLastQuery(text);
    setStatus("loading");
    setError(null);
    try {
      const r = await analyzeClaim(text, mockMode);
      setCurrent(r);
      pushRecent(r);
      setStatus("success");
    } catch (e: any) {
      setError(e?.message ?? "Something went wrong");
      setStatus("error");
    }
  };

  const reset = () => {
    setCurrent(null);
    setStatus("idle");
    setError(null);
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-background">
      {/* Background atmosphere */}
      <div className="pointer-events-none absolute inset-0 -z-10">
        <div
          className="blob"
          style={{
            background: "oklch(0.78 0.18 30)",
            width: 520,
            height: 520,
            top: -120,
            right: -120,
          }}
        />
        <div
          className="blob"
          style={{
            background: "oklch(0.78 0.16 165)",
            width: 460,
            height: 460,
            bottom: -160,
            left: -120,
            animationDelay: "-6s",
          }}
        />
        <div className="absolute inset-0 grain opacity-40" />
      </div>

      {/* Top nav */}
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-foreground text-background">
            <span className="font-display text-lg font-black">F</span>
          </div>
          <div className="leading-tight">
            <p className="font-display text-sm font-bold tracking-tight">
              Fake News Intelligence
            </p>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
              v1 · editorial
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleMock}
            className="hidden items-center gap-1.5 rounded-full border bg-card px-3 py-1.5 text-xs font-medium text-muted-foreground transition hover:text-foreground sm:inline-flex"
            aria-label="Toggle mock mode"
          >
            {mockMode ? (
              <ToggleRight className="h-4 w-4" />
            ) : (
              <ToggleLeft className="h-4 w-4" />
            )}
            {mockMode ? "Mock data" : "Live API"}
          </button>
          <button
            onClick={toggleDark}
            className="rounded-full border bg-card p-2 transition hover:bg-foreground hover:text-background"
            aria-label="Toggle theme"
          >
            {darkMode ? (
              <Sun className="h-4 w-4" />
            ) : (
              <Moon className="h-4 w-4" />
            )}
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 pb-24">
        {/* Hero */}
        <section className="grid gap-10 py-10 lg:grid-cols-12 lg:py-16">
          <div className="lg:col-span-7">
            <motion.span
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="inline-flex items-center gap-2 rounded-full border bg-card px-3 py-1 text-[10px] font-bold uppercase tracking-[0.25em] text-muted-foreground"
            >
              <span className="h-1.5 w-1.5 rounded-full bg-fake" />
              Misinformation defense, in seconds
            </motion.span>
            <motion.h1
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05, duration: 0.7 }}
              className="mt-5 font-display text-5xl font-black leading-[0.95] tracking-tight text-balance md:text-7xl"
            >
              Verify the headline
              <span className="block italic font-light text-muted-foreground">
                before it spreads.
              </span>
            </motion.h1>
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.2 }}
              className="mt-5 max-w-xl text-lg text-muted-foreground text-balance"
            >
              Paste any claim and get a multi-signal verdict — news APIs,
              Wikipedia context, transformer classification, and reasoning,
              all rendered as one editorial dashboard.
            </motion.p>
            <motion.ul
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 }}
              className="mt-6 flex flex-wrap gap-x-5 gap-y-2 font-mono text-[11px] uppercase tracking-wider text-muted-foreground"
            >
              <li>· 4-source signal fusion</li>
              <li>· animated gauges</li>
              <li>· exportable reports</li>
            </motion.ul>
          </div>

          <div className="lg:col-span-5">
            <NewsInputPanel
              loading={status === "loading"}
              onSubmit={run}
            />
          </div>
        </section>

        {/* Status / error */}
        <AnimatePresence mode="wait">
          {status === "loading" && (
            <div className="mb-8">
              <LoadingOverlay active />
            </div>
          )}
          {status === "error" && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="mb-8 flex items-start gap-3 rounded-2xl border border-fake/40 bg-fake/10 p-4"
            >
              <AlertCircle className="mt-0.5 h-5 w-5 text-fake" />
              <div className="flex-1">
                <p className="font-display text-sm font-bold text-fake">
                  Analysis failed
                </p>
                <p className="text-sm text-foreground/80">{error}</p>
              </div>
              <button
                onClick={() => run(lastQuery)}
                className="rounded-full bg-fake px-3 py-1.5 text-xs font-semibold text-fake-foreground"
              >
                Retry
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Result dashboard */}
        <AnimatePresence>
          {current && status === "success" && (
            <motion.section
              key={current.id}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="space-y-8"
            >
              <VerdictCard result={current} />

              {current.contradiction && (
                <ContradictionAlert
                  message={`The news API reports "${current.apiVerdict}" while the model verdict is "${current.authenticity}" with ${current.confidence.toLowerCase()} confidence. Treat with caution.`}
                />
              )}

              <div className="grid gap-6 rounded-3xl border bg-card p-6 md:grid-cols-2">
                <div className="flex flex-col items-center justify-center rounded-2xl bg-truth/5 p-4">
                  <Speedometer
                    value={current.truthScore}
                    label="Truth score"
                    variant="truth"
                  />
                </div>
                <div className="flex flex-col items-center justify-center rounded-2xl bg-fake/5 p-4">
                  <Speedometer
                    value={current.fakeScore}
                    label="Fake score"
                    variant="fake"
                  />
                </div>
              </div>

              <EvidenceSummaryCards result={current} />
              <HeadlineList result={current} />

              <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-6">
                <p className="font-mono text-xs uppercase tracking-wider text-muted-foreground">
                  Analysis · {new Date(current.createdAt).toLocaleString()}
                </p>
                <ExportActions result={current} onReset={reset} />
              </div>
            </motion.section>
          )}
        </AnimatePresence>

        {/* Recent */}
        {recent.length > 0 && (
          <div className="mt-12">
            <RecentAnalyses
              items={recent}
              onClear={clearRecent}
              onSelect={(r) => {
                setCurrent(r);
                setStatus("success");
              }}
            />
          </div>
        )}

        {/* Footer */}
        <footer className="mt-20 border-t pt-8">
          <div className="flex flex-wrap items-center justify-between gap-4 text-xs text-muted-foreground">
            <p className="font-mono uppercase tracking-wider">
              © Fake News Intelligence — {mockMode ? "mock mode" : "live"}
            </p>
            <p>
              Set <code className="rounded bg-muted px-1">VITE_API_BASE_URL</code> to
              point at your backend.
            </p>
          </div>
        </footer>
      </main>
    </div>
  );
}
