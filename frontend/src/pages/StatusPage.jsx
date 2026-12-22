import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import InterpretationCard from "../components/common/InterpretationCard.jsx";
import StatusBadge from "../components/common/StatusBadge.jsx";
import MetricCard from "../components/common/MetricCard.jsx";
import {
  StatusClassBarChart,
  StatusPieChart,
  TrafficTimelineChart,
} from "../components/charts/AnalyticsCharts.jsx";

export default function StatusPage() {
  const { analysis } = useAnalysis();
  if (!analysis) return <EmptyAnalysisState />;

  const statusData = analysis.status_analysis || {};
  const charts = analysis.charts || {};
  const statusInterp = (analysis.interpretations?.sections || []).find(
    (s) => s.id === "http_status"
  );

  return (
    <div className="space-y-6 pb-10">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Codes de statut HTTP
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Distribution des codes HTTP observés, comparaison par classe (2xx–5xx) et URLs en erreur.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <MetricCard
          title="Taux d'erreurs client (4xx)"
          value={`${statusData.client_error_rate ?? 0} %`}
          tone="amber"
        />
        <MetricCard
          title="Taux d'erreurs serveur (5xx)"
          value={`${statusData.server_error_rate ?? 0} %`}
          tone="rose"
        />
        <MetricCard
          title="Taux d'erreur cumulé (4xx + 5xx)"
          value={`${statusData.total_error_rate ?? 0} %`}
          tone="neutral"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <StatusClassBarChart chart={charts.status_class_bar} />
        <StatusPieChart chart={charts.status_distribution_pie} />
      </div>

      <TrafficTimelineChart chart={charts.requests_over_time} showErrorsOnly />

      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
        <h3 className="text-sm font-semibold text-zinc-900 dark:text-white mb-1">
          Codes HTTP clés présents dans la sélection
        </h3>
        <p className="text-xs text-zinc-500 dark:text-zinc-400 mb-4">
          Seuls les codes effectivement rencontrés (parmi 200, 301, 302, 400, 401, 403, 404, 500,
          502, 503) sont listés.
        </p>

        {statusData.key_codes_present?.length ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {statusData.key_codes_present.map((item) => (
              <div
                key={item.code}
                className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950 p-4 space-y-2"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <StatusBadge code={item.code} />
                    <span className="text-sm font-semibold">{item.title}</span>
                  </div>
                  <span className="text-xs font-semibold text-zinc-600 dark:text-zinc-300 tabular-nums">
                    {item.count} req. ({item.percentage} %)
                  </span>
                </div>
                <p className="text-xs text-zinc-500 dark:text-zinc-400">{item.description}</p>
                {item.top_urls?.length > 0 && (
                  <div className="pt-1 text-[11px] text-zinc-500">
                    URLs concernées :{" "}
                    <span className="font-mono text-zinc-700 dark:text-zinc-300">
                      {item.top_urls.map((u) => `${u.url} (${u.count})`).join(", ")}
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-zinc-500">Aucun code clé observé.</p>
        )}
      </div>

      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
        <h3 className="text-sm font-semibold text-zinc-900 dark:text-white mb-4">
          URLs retournant des erreurs HTTP (4xx / 5xx)
        </h3>
        {statusData.error_urls?.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-zinc-200 dark:border-zinc-800 text-zinc-500">
                <tr>
                  <th className="py-2.5 pr-4">Ressource URL</th>
                  <th className="py-2.5 pr-4">Code HTTP</th>
                  <th className="py-2.5">Occurrences</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
                {statusData.error_urls.map((row, i) => (
                  <tr key={`${row.url}-${row.status}-${i}`}>
                    <td className="py-2.5 pr-4 font-mono text-zinc-800 dark:text-zinc-200">
                      {row.url}
                    </td>
                    <td className="py-2.5 pr-4">
                      <StatusBadge code={row.status} />
                    </td>
                    <td className="py-2.5 font-semibold tabular-nums">{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-xs text-zinc-500">Aucune URL en erreur 4xx ou 5xx dans cette sélection.</p>
        )}
      </div>

      <InterpretationCard section={statusInterp} />
    </div>
  );
}
