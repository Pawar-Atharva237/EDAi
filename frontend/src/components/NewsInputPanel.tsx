import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { motion } from "framer-motion";
import { Sparkles, X, ArrowRight } from "lucide-react";

const schema = z.object({
  text: z
    .string()
    .trim()
    .min(10, "Add at least 10 characters")
    .max(2000, "Keep it under 2000 characters"),
});

type FormValues = z.infer<typeof schema>;

const examples = [
  "Scientists confirm the moon is gradually drifting away from Earth at 3.8 cm per year.",
  "Breaking: Government bans all coffee imports starting next Monday.",
  "A new study links daily 10-minute walks to a 30% reduction in heart disease risk.",
];

interface Props {
  loading: boolean;
  onSubmit: (text: string) => void;
}

export function NewsInputPanel({ loading, onSubmit }: Props) {
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { text: "" },
  });

  const value = watch("text") ?? "";

  return (
    <motion.form
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, delay: 0.1 }}
      onSubmit={handleSubmit((v) => onSubmit(v.text))}
      className="relative rounded-3xl border bg-card p-2 shadow-[var(--shadow-editorial)]"
    >
      <div className="rounded-[20px] border border-dashed bg-background p-5">
        <div className="mb-3 flex items-center justify-between">
          <span className="inline-flex items-center gap-2 rounded-full bg-muted px-3 py-1 text-[10px] font-bold uppercase tracking-[0.2em] text-muted-foreground">
            <Sparkles className="h-3 w-3" />
            Claim Inspector
          </span>
          <span
            className={`font-mono text-[11px] ${
              value.length > 1900 ? "text-fake" : "text-muted-foreground"
            }`}
          >
            {value.length} / 2000
          </span>
        </div>

        <textarea
          {...register("text")}
          rows={5}
          placeholder="Paste a news headline, claim, or paragraph you want to verify…"
          aria-label="News claim input"
          className="w-full resize-none border-none bg-transparent font-display text-2xl leading-snug tracking-tight outline-none placeholder:text-muted-foreground/60 md:text-3xl"
        />

        {errors.text && (
          <p className="mt-1 text-xs text-fake">{errors.text.message}</p>
        )}

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
            Try:
          </span>
          {examples.map((ex, i) => (
            <button
              key={i}
              type="button"
              onClick={() => setValue("text", ex, { shouldValidate: true })}
              className="rounded-full border bg-card px-3 py-1 text-xs text-muted-foreground transition hover:border-foreground hover:text-foreground"
            >
              {ex.slice(0, 40)}…
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 px-3 py-3">
        <button
          type="button"
          onClick={() => reset({ text: "" })}
          disabled={!value.length || loading}
          className="inline-flex items-center gap-1.5 rounded-full px-3 py-2 text-xs font-medium text-muted-foreground transition hover:text-foreground disabled:opacity-40"
        >
          <X className="h-3.5 w-3.5" />
          Clear
        </button>
        <button
          type="submit"
          disabled={loading}
          className="group inline-flex items-center gap-2 rounded-full bg-foreground px-6 py-3 text-sm font-semibold text-background transition hover:bg-foreground/90 disabled:opacity-60"
        >
          {loading ? "Analyzing…" : "Analyze claim"}
          <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" />
        </button>
      </div>
    </motion.form>
  );
}
