import { useMemo, useState } from "react";
import { ArrowUpDown, Search } from "lucide-react";
import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import InterpretationCard from "../components/common/InterpretationCard.jsx";
import {
  SimpleBarChart,
  TopResourcesBarChart,
} from "../components/charts/AnalyticsCharts.jsx";

export default function ResourcesPage() {
  const { analysis } = useAnalysis();
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("requests");
  const [sortDir, setSortDir] = useState("desc");
  const [activeTab, setActiveTab] = useState("all");

  const resources = analysis?.resource_analysis || {};
  const charts = analysis?.charts || {};
  const sections = analysis?.interpretations?.sections || [];
  const resInterp = sections.find((s) => s.id === "top_resources");
  const sizeInterp = sections.find((s) => s.id === "response_size");

  const sourceList = useMemo(() => {
    if (activeTab === "least") return resources.least_requested_urls || [];
    if (activeTab === "errors") return resources.error_resources || [];
    if (activeTab === "bandwidth") return resources.top_bandwidth_urls || [];
    return resources.all_resources || [];
  }, [activeTab, resources]);

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = q
      ? sourceList.filter((r) => r.url.toLowerCase().includes(q))
      : [...sourceList];

    list.sort((a, b) => {
      const av = a[sortBy] ?? 0;
      const bv = b[sortBy] ?? 0;
      if (typeof av === "string") {
        return sortDir === "asc" ? av.localeCompare(bv) : bv.localeCompare(av);
      }
      return sortDir === "asc" ? av - bv : bv - av;
    });
    return list;
  }, [sourceList, search, sortBy, sortDir]);

  if (!analysis) return <EmptyAnalysisState />;

  const toggleSort = (col) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortDir("desc");
    }
  };

  return (
    <div className="space-y-6 pb-10">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Ressources et URLs demandées
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Volume par URL, méthodes HTTP, distribution des tailles de réponse et bande passante.
        </p>
      </div>

      <TopResourcesBarChart chart={charts.top_resources_bar} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SimpleBarChart
          chart={charts.http_methods_bar}
          dataKeyX="method"
          dataKeyY="count"
          seriesName="Requêtes"
          color="#059669"
        />
        <SimpleBarChart
          chart={charts.response_size_histogram}
          dataKeyX="bucket"
          dataKeyY="count"
          seriesName="Réponses"
          color="#d97706"
        />
      </div>

      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {[
              { id: "all", label: `Toutes (${resources.unique_urls || 0})` },
              { id: "errors", label: "En erreur" },
              { id: "bandwidth", label: "Plus gros volumes" },
              { id: "least", label: "Moins demandées" },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  activeTab === tab.id
                    ? "bg-emerald-600 text-white"
                    : "bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-200 dark:hover:bg-zinc-700"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-64">
            <Search className="h-4 w-4 text-zinc-400 absolute left-3 top-2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Rechercher une URL…"
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 pl-9 pr-3 py-1.5 text-xs"
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-zinc-200 dark:border-zinc-800 text-zinc-500">
              <tr>
                <th className="py-2.5 pr-4">
                  <button type="button" onClick={() => toggleSort("url")} className="inline-flex items-center gap-1">
                    Ressource URL <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-2.5 pr-4">
                  <button type="button" onClick={() => toggleSort("requests")} className="inline-flex items-center gap-1">
                    Requêtes <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-2.5 pr-4">Part</th>
                <th className="py-2.5 pr-4">
                  <button type="button" onClick={() => toggleSort("errors")} className="inline-flex items-center gap-1">
                    Erreurs <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-2.5 pr-4">Taux d'erreur</th>
                <th className="py-2.5">
                  <button type="button" onClick={() => toggleSort("total_bytes")} className="inline-flex items-center gap-1">
                    Volume transféré <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
              {filteredRows.slice(0, 60).map((row) => (
                <tr key={row.url}>
                  <td className="py-2.5 pr-4 font-mono text-zinc-800 dark:text-zinc-200 max-w-md truncate">
                    {row.url}
                  </td>
                  <td className="py-2.5 pr-4 font-semibold tabular-nums">{row.requests}</td>
                  <td className="py-2.5 pr-4 tabular-nums">{row.percentage} %</td>
                  <td className="py-2.5 pr-4 text-amber-600 dark:text-amber-400 font-semibold tabular-nums">
                    {row.errors}
                  </td>
                  <td className="py-2.5 pr-4 tabular-nums">{row.error_rate} %</td>
                  <td className="py-2.5 tabular-nums">{row.total_bytes_human}</td>
                </tr>
              ))}
              {filteredRows.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-zinc-500">
                    Aucune ressource ne correspond à ce critère.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <InterpretationCard section={resInterp} />
        <InterpretationCard section={sizeInterp} />
      </div>
    </div>
  );
}
