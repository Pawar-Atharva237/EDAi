import { motion, useMotionValue, useTransform, animate } from "framer-motion";
import { useEffect } from "react";

interface SpeedometerProps {
  value: number; // 0..100
  label: string;
  variant: "truth" | "fake";
  size?: number;
  unknown?: boolean;
}

const qualitative = (v: number) =>
  v <= 35 ? "Low" : v <= 70 ? "Medium" : "High";

export function Speedometer({
  value,
  label,
  variant,
  size = 240,
  unknown = false,
}: SpeedometerProps) {
  const target = Math.max(0, Math.min(100, value));
  const motionVal = useMotionValue(0);
  const angle = useTransform(motionVal, [0, 100], [-90, 90]);
  const display = useTransform(motionVal, (v) => Math.round(v));

  useEffect(() => {
    const controls = animate(motionVal, target, {
      duration: 1.5,
      ease: [0.16, 1, 0.3, 1],
    });
    return controls.stop;
  }, [target, motionVal]);

  const radius = size / 2;
  const cx = radius;
  const cy = radius;
  const stroke = 14;
  const arcR = radius - stroke;

  // semicircle path
  const arc = (start: number, end: number) => {
    const s = ((start - 90) * Math.PI) / 180;
    const e = ((end - 90) * Math.PI) / 180;
    const x1 = cx + arcR * Math.cos(s);
    const y1 = cy + arcR * Math.sin(s);
    const x2 = cx + arcR * Math.cos(e);
    const y2 = cy + arcR * Math.sin(e);
    const large = end - start > 180 ? 1 : 0;
    return `M ${x1} ${y1} A ${arcR} ${arcR} 0 ${large} 1 ${x2} ${y2}`;
  };

  const gradId = `g-${variant}`;
  const colors =
    variant === "truth"
      ? ["oklch(0.85 0.13 165)", "oklch(0.65 0.16 165)", "oklch(0.5 0.18 165)"]
      : ["oklch(0.82 0.14 60)", "oklch(0.7 0.2 40)", "oklch(0.58 0.24 28)"];

  // ticks
  const ticks = Array.from({ length: 11 }, (_, i) => {
    const a = -90 + (i / 10) * 180;
    const rad = (a * Math.PI) / 180;
    const r1 = arcR + 6;
    const r2 = arcR + (i % 5 === 0 ? 16 : 11);
    return {
      x1: cx + r1 * Math.cos(rad),
      y1: cy + r1 * Math.sin(rad),
      x2: cx + r2 * Math.cos(rad),
      y2: cy + r2 * Math.sin(rad),
      major: i % 5 === 0,
      v: i * 10,
    };
  });

  return (
    <div className="flex flex-col items-center gap-3">
      <div
        className="relative"
        style={{ width: size, height: size / 2 + 36 }}
      >
        <svg
          width={size}
          height={size / 2 + 36}
          viewBox={`0 0 ${size} ${size / 2 + 36}`}
          aria-label={`${label} ${unknown ? "unknown" : Math.round(target)}`}
          role="img"
        >
          <defs>
            <linearGradient id={gradId} x1="0" x2="1">
              <stop offset="0%" stopColor={colors[0]} />
              <stop offset="55%" stopColor={colors[1]} />
              <stop offset="100%" stopColor={colors[2]} />
            </linearGradient>
          </defs>

          {/* track */}
          <path
            d={arc(-90, 90)}
            stroke="var(--color-border)"
            strokeWidth={stroke}
            fill="none"
            strokeLinecap="round"
          />
          {/* value arc */}
          {!unknown && (
            <motion.path
              d={arc(-90, 90)}
              stroke={`url(#${gradId})`}
              strokeWidth={stroke}
              fill="none"
              strokeLinecap="round"
              style={{
                pathLength: useTransform(motionVal, [0, 100], [0, 1]),
              }}
            />
          )}

          {/* ticks */}
          {ticks.map((t, i) => (
            <line
              key={i}
              x1={t.x1}
              y1={t.y1}
              x2={t.x2}
              y2={t.y2}
              stroke="var(--color-muted-foreground)"
              strokeWidth={t.major ? 1.5 : 1}
              opacity={t.major ? 0.7 : 0.35}
            />
          ))}

          {/* needle */}
          <motion.g style={{ rotate: angle, originX: `${cx}px`, originY: `${cy}px` }}>
            <line
              x1={cx}
              y1={cy}
              x2={cx}
              y2={cy - arcR + 8}
              stroke="var(--color-ink)"
              strokeWidth={3}
              strokeLinecap="round"
            />
            <circle cx={cx} cy={cy} r={8} fill="var(--color-ink)" />
            <circle cx={cx} cy={cy} r={3} fill="var(--color-background)" />
          </motion.g>
        </svg>
      </div>

      <div className="text-center">
        <div className="font-display text-5xl font-bold tabular-nums leading-none">
          {unknown ? (
            <span className="text-muted-foreground">—</span>
          ) : (
            <motion.span>{display}</motion.span>
          )}
        </div>
        <div className="mt-2 flex items-center justify-center gap-2">
          <span className="text-xs uppercase tracking-[0.2em] text-muted-foreground">
            {label}
          </span>
          <span
            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${
              variant === "truth"
                ? "bg-truth/15 text-truth-foreground"
                : "bg-fake/15 text-fake"
            }`}
          >
            {unknown ? "Unknown" : qualitative(target)}
          </span>
        </div>
      </div>
    </div>
  );
}
