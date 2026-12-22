import { Download, FileSpreadsheet, ShieldAlert } from "lucide-react";
import api from "../services/api.js";
import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import InterpretationCard from "../components/common/InterpretationCard.jsx";
import {
  StatusPieChart,
  TrafficTimelineChart,
} from "../components/charts/AnalyticsCharts.jsx";
import fr from "../i18n/fr.js";

export default function ReportsPage() {
  const { analysisId, analysis, filters } = useAnalysis();
  if (!analysis) return <EmptyAnalysisState />;

  const meta = analysis.metadata || {};
  const fmt = analysis.format_detection || {};
  const quality = analysis.data_quality || {};
  const stats = analysis.general_stats || {};
  const interp = analysis.interpretations || {};
  const charts = analysis.charts || {};
  const anomalies = analysis.traffic_analysis?.anomalies || [];

  const pdfUrl = api.getPdfExportUrl(analysisId, filters);
  const csvUrl = api.getCsvExportUrl(analysisId, filters);

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
            Synthèse analytique et exports
          </h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            Formules de calcul, interprétations détaillées, limites méthodologiques et exports CSV / PDF.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <a
            href={csvUrl}
            className="inline-flex items-center gap-2 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-4 py-2 text-xs font-semibold hover:bg-zinc-100 dark:hover:bg-zinc-800 transition"
          >
            <FileSpreadsheet className="h-4 w-4 text-emerald-500" />
            {fr.actions.exportCsv}
          </a>
          <a
            href={pdfUrl}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-semibold text-white transition"
          >
            <Download className="h-4 w-4" />
            {fr.actions.exportReportPdf}
          </a>
        </div>
      </div>

      {/* Contexte */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-4">
        <div className="text-sm font-semibold text-zinc-900 dark:text-white">
          1. Contexte du jeu de données
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
          <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
            <div className="text-zinc-500">Fichier source</div>
            <div className="font-mono font-semibold mt-0.5 truncate">{meta.original_filename}</div>
          </div>
          <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
            <div className="text-zinc-500">Provenance</div>
            <div className="font-semibold mt-0.5 truncate">
              {meta.source_origin || "Serveur HTTP / Mini-site Web"}
            </div>
          </div>
          <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
            <div className="text-zinc-500">Format retenu</div>
            <div className="font-semibold mt-0.5">
              {fmt.format_label} ({fmt.confidence} %)
            </div>
          </div>
          <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
            <div className="text-zinc-500">Plage couverte</div>
            <div className="font-semibold mt-0.5">
              {stats.time_range ? stats.time_range.duration_human : "N/D"}
            </div>
          </div>
          <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
            <div className="text-zinc-500">Taux de conservation</div>
            <div className="font-semibold mt-0.5 tabular-nums">
              {quality.valid_records} / {quality.total_original_lines} ({quality.cleaning_success_rate} %)
            </div>
          </div>
        </div>

        <div className="text-xs text-zinc-600 dark:text-zinc-300">
          <span className="font-semibold">Champs extraits : </span>
          {(analysis.extracted_fields || []).join(", ")}
        </div>
      </div>

      {/* Formules */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
        <h2 className="text-sm font-semibold text-zinc-900 dark:text-white mb-3">
          2. Définitions et formules des indicateurs
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
          {(stats.formulas || []).map((f) => (
            <div
              key={f.indicator}
              className="rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 p-3"
            >
              <div className="font-semibold text-zinc-800 dark:text-zinc-200">{f.indicator}</div>
              <div className="font-mono text-[11px] text-emerald-700 dark:text-emerald-400 mt-1">
                {f.formula}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Graphiques */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <TrafficTimelineChart chart={charts.requests_over_time} />
        <StatusPieChart chart={charts.status_distribution_pie} />
      </div>

      {/* Interprétations */}
      <div className="space-y-4">
        <h2 className="text-lg font-bold text-zinc-900 dark:text-white">
          3. Interprétations détaillées
        </h2>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {(interp.sections || []).map((sec) => (
            <InterpretationCard key={sec.id} section={sec} />
          ))}
        </div>
      </div>

      {/* Anomalies */}
      {anomalies.length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-5 space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-amber-700 dark:text-amber-300">
            <ShieldAlert className="h-4 w-4" />
            4. Anomalies relevées ({anomalies.length})
          </div>
          <ul className="space-y-1.5 text-xs text-zinc-700 dark:text-zinc-200">
            {anomalies.map((a, idx) => (
              <li key={idx}>
                • <strong>{a.title}</strong> ({a.metric}) — {a.detail}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Limites méthodologiques */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-4">
        <h2 className="text-sm font-semibold text-zinc-900 dark:text-white">
          {anomalies.length > 0 ? "5." : "4."} {interp.methodological_limitations?.title}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {(interp.methodological_limitations?.points || []).map((pt) => (
            <div
              key={pt.concept}
              className="rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 p-4 space-y-1"
            >
              <div className="font-semibold text-emerald-700 dark:text-emerald-400">{pt.concept}</div>
              <p className="text-zinc-600 dark:text-zinc-300 leading-relaxed">{pt.explanation}</p>
            </div>
          ))}
        </div>

        <div className="overflow-x-auto pt-2">
          <table className="w-full text-left text-xs border border-zinc-200 dark:border-zinc-800 rounded-lg overflow-hidden">
            <thead className="bg-zinc-100 dark:bg-zinc-950 text-zinc-600 dark:text-zinc-300 border-b border-zinc-200 dark:border-zinc-800">
              <tr>
                <th className="py-2.5 px-3.5">Informations présentes dans les logs</th>
                <th className="py-2.5 px-3.5">Limites / Données absentes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800 text-zinc-600 dark:text-zinc-300">
              <tr>
                <td className="py-2.5 px-3.5">
                  Horodatage, méthode HTTP, URL demandée, code de statut (200, 404, 500…), taille de réponse
                </td>
                <td className="py-2.5 px-3.5">
                  Clics sur la page, profondeur de défilement (scroll), interactions dans les formulaires
                </td>
              </tr>
              <tr>
                <td className="py-2.5 px-3.5">
                  Adresse IP pseudonymisée, en-têtes Referer et User-Agent (selon format)
                </td>
                <td className="py-2.5 px-3.5">
                  Identité humaine et décompte exact de visiteurs uniques (NAT/proxy, IP dynamique)
                </td>
              </tr>
              <tr>
                <td className="py-2.5 px-3.5">
                  Volume technique de requêtes et bande passante estimée côté serveur
                </td>
                <td className="py-2.5 px-3.5">
                  Temps de lecture effectif à l'écran, rendu visuel et erreurs JavaScript client
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* Conclusion */}
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 border-l-4 border-l-emerald-500 bg-white dark:bg-zinc-900 p-5 space-y-2">
        <h2 className="text-sm font-semibold text-emerald-700 dark:text-emerald-400">
          {anomalies.length > 0 ? "6." : "5."} Conclusion
        </h2>
        <p className="text-sm text-zinc-800 dark:text-zinc-200 leading-relaxed">
          {interp.conclusion}
        </p>
      </div>
    </div>
  );
}
