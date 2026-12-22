import { AlertTriangle, Bot } from "lucide-react";
import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import InterpretationCard from "../components/common/InterpretationCard.jsx";
import { SimpleBarChart } from "../components/charts/AnalyticsCharts.jsx";

export default function UserAgentPage() {
  const { analysis } = useAnalysis();
  if (!analysis) return <EmptyAnalysisState />;

  const ua = analysis.user_agent_analysis || {};
  const charts = analysis.charts || {};
  const uaInterp = (analysis.interpretations?.sections || []).find(
    (s) => s.id === "user_agents"
  );

  return (
    <div className="space-y-6 pb-10">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Analyse des User-Agents
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Signatures déclarées (navigateurs, systèmes, robots et outils HTTP)
          {ua.available && (
            <span>
              {" "}· Calculé sur {ua.total_with_ua} requête(s) renseignée(s)
              {ua.missing_ua_count > 0 ? ` (${ua.missing_ua_count} sans en-tête)` : ""}
            </span>
          )}
        </p>
      </div>

      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 flex items-start gap-3 text-xs text-amber-800 dark:text-amber-200 leading-relaxed">
        <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-500" />
        <div>
          <span className="font-semibold">Précaution méthodologique : </span>
          {ua.limitation_notice}
        </div>
      </div>

      {!ua.available ? (
        <div className="rounded-xl border border-dashed border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-10 text-center">
          <h2 className="text-base font-semibold text-zinc-900 dark:text-white mb-2">
            Champ User-Agent absent de ce fichier
          </h2>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 max-w-xl mx-auto">
            {ua.reason}
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {(ua.client_categories || []).map((cat) => (
              <div
                key={cat.category}
                className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4"
              >
                <div className="text-xs text-zinc-500 dark:text-zinc-400">{cat.category}</div>
                <div className="text-2xl font-bold mt-1 text-zinc-900 dark:text-white tabular-nums">
                  {cat.count}
                </div>
                <div className="text-xs text-emerald-600 dark:text-emerald-400 mt-0.5 tabular-nums">
                  {cat.percentage} %
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <SimpleBarChart
              chart={charts.user_agent_bar}
              dataKeyX="browser"
              dataKeyY="count"
              seriesName="Requêtes"
              color="#059669"
            />
            <SimpleBarChart
              chart={{
                title: "Systèmes d'exploitation déclarés",
                available: (ua.operating_systems || []).length > 0,
                data: ua.operating_systems || [],
              }}
              dataKeyX="os"
              dataKeyY="count"
              seriesName="Requêtes"
              color="#d97706"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
              <div className="flex items-center gap-2 text-sm font-semibold mb-3">
                <Bot className="h-4 w-4 text-emerald-500" />
                Robots et outils automatisés identifiés
              </div>
              {ua.bots?.length ? (
                <div className="space-y-2">
                  {ua.bots.map((b) => (
                    <div
                      key={b.bot}
                      className="flex items-center justify-between rounded-lg bg-zinc-50 dark:bg-zinc-950 px-3.5 py-2 text-xs"
                    >
                      <span className="font-semibold">{b.bot}</span>
                      <span className="tabular-nums">
                        {b.count} req. ({b.percentage} %)
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-zinc-500">
                  Aucun robot ou outil automatisé connu n'a été identifié dans les en-têtes User-Agent.
                </p>
              )}
            </div>

            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
              <h3 className="text-sm font-semibold mb-3">Chaînes User-Agent les plus fréquentes</h3>
              <div className="space-y-2 max-h-72 overflow-y-auto">
                {(ua.top_user_agents || []).map((row, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-2.5 text-xs space-y-1"
                  >
                    <div className="flex justify-between font-semibold text-emerald-600 dark:text-emerald-400 tabular-nums">
                      <span>{row.count} requête(s)</span>
                      <span>{row.percentage} %</span>
                    </div>
                    <div className="font-mono text-[11px] text-zinc-600 dark:text-zinc-300 break-all">
                      {row.user_agent}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}

      <InterpretationCard section={uaInterp} />
    </div>
  );
}
