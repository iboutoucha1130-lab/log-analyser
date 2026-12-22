import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import MetricCard from "../components/common/MetricCard.jsx";
import InterpretationCard from "../components/common/InterpretationCard.jsx";

export default function DataQualityPage() {
  const { analysis } = useAnalysis();
  if (!analysis) return <EmptyAnalysisState />;

  const q = analysis.data_quality || {};
  const rejectedSamples = analysis.rejected_samples || [];
  const qualityInterp = (analysis.interpretations?.sections || []).find(
    (s) => s.id === "data_quality"
  );

  return (
    <div className="space-y-6 pb-10">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Qualité des données et nettoyage
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Traçabilité des lignes conservées, doublons écartés, motifs de rejet et valeurs manquantes.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="Lignes originales lues" value={q.total_original_lines ?? 0} tone="neutral" />
        <MetricCard
          title="Enregistrements valides"
          value={q.valid_records ?? 0}
          subtitle={`Taux de conservation : ${q.cleaning_success_rate ?? 0} %`}
          tone="emerald"
        />
        <MetricCard
          title="Lignes invalides / écartées"
          value={`${q.invalid_records ?? 0} / ${q.discarded_records ?? 0}`}
          subtitle="Invalides / Total écarté"
          tone="amber"
        />
        <MetricCard
          title="Doublons exacts détectés"
          value={q.duplicates_detected ?? 0}
          subtitle={`Champs manquants : ${q.records_with_missing_fields ?? 0} lignes`}
          tone="purple"
        />
      </div>

      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-3">
        <h3 className="text-sm font-semibold text-zinc-900 dark:text-white">
          Opérations appliquées lors du nettoyage
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {(q.cleaning_operations || []).map((op) => (
            <div
              key={op.step}
              className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950 p-4 text-xs space-y-1"
            >
              <div className="font-semibold text-emerald-700 dark:text-emerald-400">{op.step}</div>
              <p className="text-zinc-600 dark:text-zinc-300 leading-relaxed">{op.description}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <h3 className="text-sm font-semibold mb-3">Motifs de rejet</h3>
          {q.rejection_reasons?.length ? (
            <div className="space-y-2">
              {q.rejection_reasons.map((r) => (
                <div
                  key={r.reason}
                  className="flex items-center justify-between rounded-lg bg-zinc-50 dark:bg-zinc-950 px-3.5 py-2.5 text-xs"
                >
                  <span className="text-zinc-700 dark:text-zinc-200 pr-3">{r.reason}</span>
                  <span className="font-semibold text-rose-600 dark:text-rose-400 shrink-0 tabular-nums">
                    {r.count} ({r.percentage} %)
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-emerald-600 dark:text-emerald-400 font-medium">
              Aucune ligne n'a été rejetée dans ce fichier.
            </p>
          )}
        </div>

        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <h3 className="text-sm font-semibold mb-3">Valeurs manquantes par champ</h3>
          {Object.keys(q.missing_fields_breakdown || {}).length ? (
            <div className="space-y-2">
              {Object.entries(q.missing_fields_breakdown).map(([field, count]) => (
                <div
                  key={field}
                  className="flex items-center justify-between rounded-lg bg-zinc-50 dark:bg-zinc-950 px-3.5 py-2.5 text-xs"
                >
                  <span className="font-mono font-semibold text-emerald-700 dark:text-emerald-400">
                    {field}
                  </span>
                  <span className="tabular-nums">{count} valeur(s) manquante(s)</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-zinc-500">Aucune valeur manquante relevée sur les champs extraits.</p>
          )}
        </div>
      </div>

      {rejectedSamples.length > 0 && (
        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <h3 className="text-sm font-semibold mb-3">
            Extrait des lignes écartées ({rejectedSamples.length} affichées)
          </h3>
          <div className="overflow-x-auto max-h-80">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-zinc-200 dark:border-zinc-800 text-zinc-500">
                <tr>
                  <th className="py-2 pr-4">Ligne</th>
                  <th className="py-2 pr-4">Motif</th>
                  <th className="py-2">Contenu brut</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
                {rejectedSamples.map((row, idx) => (
                  <tr key={`${row.line_number}-${idx}`}>
                    <td className="py-2 pr-4 font-mono">{row.line_number}</td>
                    <td className="py-2 pr-4 text-amber-600 dark:text-amber-400">{row.reason}</td>
                    <td className="py-2 font-mono text-[11px] text-zinc-500 break-all">
                      {row.raw_line || "(ligne vide)"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <InterpretationCard section={qualityInterp} />
    </div>
  );
}
