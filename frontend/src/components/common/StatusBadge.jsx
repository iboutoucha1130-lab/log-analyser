export default function StatusBadge({ code }) {
  if (code === null || code === undefined) {
    return <span className="text-xs text-zinc-400">—</span>;
  }
  const num = Number(code);
  let cls = "bg-zinc-500/15 text-zinc-600 dark:text-zinc-400 border-zinc-500/30";
  if (num >= 200 && num < 300) {
    cls = "bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border-emerald-500/30";
  } else if (num >= 300 && num < 400) {
    cls = "bg-purple-500/15 text-purple-700 dark:text-purple-400 border-purple-500/30";
  } else if (num >= 400 && num < 500) {
    cls = "bg-amber-500/15 text-amber-700 dark:text-amber-400 border-amber-500/30";
  } else if (num >= 500) {
    cls = "bg-rose-500/15 text-rose-700 dark:text-rose-400 border-rose-500/30";
  }
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md border text-xs font-mono font-semibold ${cls}`}>
      {num}
    </span>
  );
}
