import { motion, AnimatePresence } from "framer-motion";

const steps = [
  "Checking sources",
  "Validating context",
  "Querying Wikipedia",
  "Running classifier",
  "Scoring evidence",
];

export function LoadingOverlay({ active }: { active: boolean }) {
  return (
    <AnimatePresence>
      {active && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -10 }}
          className="rounded-3xl border bg-card p-6"
        >
          <div className="mb-4 h-1 overflow-hidden rounded-full bg-muted">
            <motion.div
              className="h-full bg-foreground"
              initial={{ x: "-100%" }}
              animate={{ x: "100%" }}
              transition={{ duration: 1.4, repeat: Infinity, ease: "linear" }}
              style={{ width: "40%" }}
            />
          </div>
          <ul className="grid gap-2 sm:grid-cols-2 md:grid-cols-5">
            {steps.map((s, i) => (
              <motion.li
                key={s}
                initial={{ opacity: 0.3 }}
                animate={{ opacity: [0.3, 1, 0.3] }}
                transition={{
                  duration: 1.6,
                  repeat: Infinity,
                  delay: i * 0.15,
                }}
                className="flex items-center gap-2 text-xs"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-foreground" />
                <span className="font-mono uppercase tracking-wider">{s}</span>
              </motion.li>
            ))}
          </ul>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
