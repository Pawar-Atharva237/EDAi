import { AlertTriangle } from "lucide-react";
import { motion } from "framer-motion";

export function ContradictionAlert({ message }: { message: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      className="flex items-start gap-3 rounded-2xl border-l-4 border-uncertain bg-uncertain/10 p-4"
      role="alert"
    >
      <AlertTriangle className="mt-0.5 h-5 w-5 text-uncertain-foreground" />
      <div>
        <p className="font-display text-sm font-semibold uppercase tracking-wider text-uncertain-foreground">
          Signals Disagree
        </p>
        <p className="text-sm text-foreground/80">{message}</p>
      </div>
    </motion.div>
  );
}
