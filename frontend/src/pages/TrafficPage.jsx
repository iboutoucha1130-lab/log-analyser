import { AlertTriangle, TrendingDown, TrendingUp } from "lucide-react";
import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import InterpretationCard from "../components/common/InterpretationCard.jsx";
import {
  DayHourHeatmapCard,
  SimpleBarChart,
  TrafficTimelineChart,
} from "../components/charts/AnalyticsCharts.jsx";

export default function TrafficPage() {
  const { analysis } = useAnalysis();
  if (!analysis) return <EmptyAnalysisState />;

  const traffic = analysis.traffic_analysis || {};
  const charts = analysis.charts || {};
  const sections = analysis.interpretations?.sections || [];
  const evolInterp = sections.find((s) => s.id === "traffic_evolution");
  const peaksInterp = sections.find((s) => s.id === "traffic_peaks");
  const anomInterp = sections.find((s) => s.id === "anomalies");

  return (
    <div className="space-y-6 pb-10">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Analyse temporelle du trafic
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Évolution chronologique, répartition horaire et hebdomadaire, pics de charge et anomalies.
        </p>
      </div>

      <TrafficTimelineChart chart={charts.requests_over_time} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SimpleBarChart
          chart={charts.hourly_traffic}
          dataKeyX="label"
          dataKeyY="requests"
          seriesName="Requêtes"
          color="#059669"
        />
        <SimpleBarChart
          chart={charts.daily_traffic}
          dataKeyX="day"
          dataKeyY="requests"
          seriesName="Requêtes"
          color="#d97706"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-zinc-900 dark:text-white mb-3">
            <TrendingUp className="h-4 w-4 text-emerald-500" />
            Pics de trafic observés
          </div>
          {traffic.peaks?.length ? (
            <div className="space-y-2">
              {traffic.peaks.map((p) => (
                <div
                  key={p.timestamp}
                  className="flex items-center justify-between rounded-lg bg-zinc-50 dark:bg-zinc-950 px-3.5 py-2 text-xs"
                >
                  <span className="font-mono text-zinc-700 dark:text-zinc-300">{p.label}</span>
                  <span className="font-semibold text-emerald-600 dark:text-emerald-400 tabular-nums">
                    {p.requests} req. ({p.ratio_vs_mean}× moy.)
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-zinc-500">Aucun pic calculable.</p>
          )}
        </div>

        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-zinc-900 dark:text-white mb-3">
            <TrendingDown className="h-4 w-4 text-purple-500" />
            Intervalles actifs les plus calmes
          </div>
          {traffic.low_periods?.length ? (
            <div className="space-y-2">
              {traffic.low_periods.map((l) => (
                <div
                  key={l.timestamp}
                  className="flex items-center justify-between rounded-lg bg-zinc-50 dark:bg-zinc-950 px-3.5 py-2 text-xs"
                >
                  <span className="font-mono text-zinc-700 dark:text-zinc-300">{l.label}</span>
                  <span className="font-semibold text-purple-600 dark:text-purple-400 tabular-nums">
                    {l.requests} req.
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-zinc-500">
              Aucune période active distincte des pics sur cette sélection.
            </p>
          )}
        </div>
      </div>

      <DayHourHeatmapCard chart={charts.day_hour_heatmap} />

      {traffic.anomalies?.length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-amber-700 dark:text-amber-300">
            <AlertTriangle className="h-4 w-4" />
            Anomalies statistiques relevées ({traffic.anomalies.length})
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {traffic.anomalies.map((a, idx) => (
              <div
                key={idx}
                className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-3.5 text-xs space-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-zinc-900 dark:text-white">{a.title}</span>
                  <span className="font-mono font-semibold text-amber-600 dark:text-amber-400">
                    {a.metric}
                  </span>
                </div>
                <p className="text-zinc-600 dark:text-zinc-400 leading-relaxed">{a.detail}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <InterpretationCard section={evolInterp} />
        <InterpretationCard section={peaksInterp} />
      </div>
      <InterpretationCard section={anomInterp} />
    </div>
  );
}
