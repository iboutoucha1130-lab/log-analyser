import { Link } from "react-router-dom";
import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import MetricCard from "../components/common/MetricCard.jsx";
import {
  StatusPieChart,
  TopResourcesBarChart,
  TrafficTimelineChart,
} from "../components/charts/AnalyticsCharts.jsx";

export default function OverviewPage() {
  const { analysis, hasActiveFilters } = useAnalysis();
  if (!analysis) return <EmptyAnalysisState />;

  const stats = analysis.general_stats || {};
  const quality = analysis.data_quality || {};
  const charts = analysis.charts || {};
  const interp = analysis.interpretations || {};
  const unfilteredTotal = analysis.unfiltered_total_requests;

  return (
    <div className="space-y-6 pb-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
            Vue d'ensemble
          </h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-0.5">
            Fichier : <span className="font-mono">{analysis.metadata?.original_filename}</span> ·{" "}
            {stats.time_range
              ? `Plage couverte : ${stats.time_range.duration_human}`
              : "Plage temporelle non disponible"}
            {hasActiveFilters && unfilteredTotal != null && (
              <span> · Périmètre filtré ({stats.total_requests} / {unfilteredTotal} req.)</span>
            )}
          </p>
        </div>
        <Link
          to="/rapports"
          className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-semibold text-white transition"
        >
          Synthèse et exports
        </Link>
      </div>

      {/* Indicateurs principaux */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <MetricCard
          title="Requêtes HTTP analysées"
          value={stats.total_requests ?? 0}
          subtitle={stats.interval_label ? `Moyenne : ${stats.average_requests_per_interval} ${stats.interval_label}` : undefined}
          tone="emerald"
        />
        <MetricCard
          title="Réponses réussies (2xx)"
          value={stats.successful_requests ?? 0}
          subtitle={`${stats.success_rate ?? 0} % de la sélection`}
          tone="emerald"
        />
        <MetricCard
          title="Erreurs client (4xx)"
          value={stats.client_error_requests ?? 0}
          subtitle={`${stats.client_error_rate ?? 0} % de la sélection`}
          tone="amber"
        />
        <MetricCard
          title="Erreurs serveur (5xx)"
          value={stats.server_error_requests ?? 0}
          subtitle={`${stats.server_error_rate ?? 0} % de la sélection`}
          tone="rose"
        />
        <MetricCard
          title="Taux de succès (2xx)"
          value={`${stats.success_rate ?? 0} %`}
          subtitle={`Redirections 3xx : ${stats.redirect_rate ?? 0} %`}
          tone="purple"
        />
        <MetricCard
          title="Volume transféré"
          value={stats.total_transferred_human || "N/D"}
          subtitle={
            stats.size_available
              ? `Moyenne : ${stats.average_response_size_human}`
              : "Tailles absentes"
          }
          tone="neutral"
        />
        <MetricCard
          title="Ressources distinctes"
          value={stats.unique_resources ?? 0}
          subtitle="URLs uniques demandées"
          tone="neutral"
        />
        <MetricCard
          title="Qualité du fichier brut"
          value={`${quality.valid_records ?? 0} / ${quality.total_original_lines ?? 0}`}
          subtitle={`Taux de conservation : ${quality.cleaning_success_rate ?? 0} %`}
          tone="emerald"
        />
      </div>

      {/* Synthèse */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 border-l-4 border-l-emerald-500 bg-white dark:bg-zinc-900 p-5">
        <div className="text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400 mb-1.5">
          Synthèse analytique
        </div>
        <p className="text-sm text-zinc-800 dark:text-zinc-200 leading-relaxed">
          {interp.executive_summary}
        </p>
      </div>

      {/* Graphiques principaux */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <TrafficTimelineChart chart={charts.requests_over_time} />
        <StatusPieChart chart={charts.status_distribution_pie} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <TopResourcesBarChart chart={charts.top_resources_bar} />
        </div>

        {/* Résumé qualité des données */}
        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-semibold text-zinc-900 dark:text-white mb-3">
              Nettoyage du jeu source
            </h3>
            <dl className="space-y-2.5 text-sm">
              <div className="flex justify-between border-b border-zinc-100 dark:border-zinc-800 pb-2">
                <dt className="text-zinc-500 dark:text-zinc-400">Lignes lues</dt>
                <dd className="font-semibold tabular-nums">{quality.total_original_lines}</dd>
              </div>
              <div className="flex justify-between border-b border-zinc-100 dark:border-zinc-800 pb-2">
                <dt className="text-zinc-500 dark:text-zinc-400">Entrées valides</dt>
                <dd className="font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
                  {quality.valid_records}
                </dd>
              </div>
              <div className="flex justify-between border-b border-zinc-100 dark:border-zinc-800 pb-2">
                <dt className="text-zinc-500 dark:text-zinc-400">Lignes écartées</dt>
                <dd className="font-semibold tabular-nums text-amber-600 dark:text-amber-400">
                  {quality.discarded_records}
                </dd>
              </div>
              <div className="flex justify-between border-b border-zinc-100 dark:border-zinc-800 pb-2">
                <dt className="text-zinc-500 dark:text-zinc-400">Doublons exacts</dt>
                <dd className="font-semibold tabular-nums">{quality.duplicates_detected}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-zinc-500 dark:text-zinc-400">Champs optionnels absents</dt>
                <dd className="font-semibold tabular-nums">{quality.records_with_missing_fields}</dd>
              </div>
            </dl>
          </div>
          <Link
            to="/qualite"
            className="mt-5 inline-flex justify-center rounded-lg border border-zinc-300 dark:border-zinc-700 py-2 text-xs font-semibold hover:bg-zinc-100 dark:hover:bg-zinc-800 transition"
          >
            Détails du contrôle qualité
          </Link>
        </div>
      </div>
    </div>
  );
}
