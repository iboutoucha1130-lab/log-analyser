export default function InterpretationCard({ section }) {
  if (!section) return null;
  return (
    <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-3">
      <h3 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
        {section.title}
      </h3>

      <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 border-l-2 border-emerald-500 px-3.5 py-2.5">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400 mb-1">
          Faits observés
        </div>
        <p className="text-sm text-zinc-700 dark:text-zinc-300 leading-relaxed">
          {section.observed_facts}
        </p>
      </div>

      {section.possible_explanations && (
        <div className="text-sm text-zinc-600 dark:text-zinc-300 leading-relaxed">
          <span className="font-semibold text-zinc-800 dark:text-zinc-200">
            Interprétations possibles :{" "}
          </span>
          {section.possible_explanations}
        </div>
      )}

      {section.limitations && (
        <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 px-3 py-2.5 text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
          <span className="font-semibold">Limites : </span>
          {section.limitations}
        </div>
      )}
    </div>
  );
}
