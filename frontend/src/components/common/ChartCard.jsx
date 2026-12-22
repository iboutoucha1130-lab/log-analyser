export default function ChartCard({ title, subtitle, available = true, emptyReason, children, rightSlot }) {
  return (
    <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 flex flex-col">
      <div className="flex flex-wrap items-start justify-between gap-2 mb-4">
        <div>
          <h3 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">{title}</h3>
          {subtitle && (
            <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5">{subtitle}</p>
          )}
        </div>
        {rightSlot}
      </div>

      {available ? (
        <div className="flex-1 min-h-[260px] w-full">{children}</div>
      ) : (
        <div className="flex-1 min-h-[220px] rounded-lg border border-dashed border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 flex items-center justify-center p-6 text-center">
          <p className="text-sm text-zinc-600 dark:text-zinc-400 max-w-md">
            {emptyReason || "Données insuffisantes pour afficher ce graphique."}
          </p>
        </div>
      )}
    </div>
  );
}
