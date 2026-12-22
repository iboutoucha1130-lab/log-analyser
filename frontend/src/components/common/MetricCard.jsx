export default function MetricCard({ title, value, subtitle, tone = "neutral" }) {
  const toneBar = {
    neutral: "bg-zinc-400 dark:bg-zinc-600",
    emerald: "bg-emerald-500",
    amber: "bg-amber-500",
    rose: "bg-rose-500",
    purple: "bg-purple-500",
  };

  return (
    <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4 flex flex-col justify-between">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
          {title}
        </p>
        <span className={`h-1.5 w-1.5 rounded-full shrink-0 ${toneBar[tone] || toneBar.neutral}`} />
      </div>
      <p className="mt-2 text-2xl font-bold tracking-tight tabular-nums text-zinc-900 dark:text-white truncate">
        {value}
      </p>
      {subtitle && (
        <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400 truncate">{subtitle}</p>
      )}
    </div>
  );
}
