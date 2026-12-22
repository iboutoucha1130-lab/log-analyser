import { useCallback, useEffect, useState } from "react";
import {
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  Search,
  X,
} from "lucide-react";
import api, { buildFilterParams } from "../services/api.js";
import { useAnalysis } from "../context/AnalysisContext.jsx";
import EmptyAnalysisState from "../components/common/EmptyAnalysisState.jsx";
import StatusBadge from "../components/common/StatusBadge.jsx";
import fr from "../i18n/fr.js";

export default function LogsExplorerPage() {
  const { analysisId, analysis, filters } = useAnalysis();

  const [records, setRecords] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, page_size: 25, total_items: 0, total_pages: 1 });
  const [searchQ, setSearchQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [sortBy, setSortBy] = useState("timestamp");
  const [sortDir, setSortDir] = useState("asc");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [loadingRows, setLoadingRows] = useState(false);
  const [selectedRecord, setSelectedRecord] = useState(null);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQ(searchQ);
    }, 250);
    return () => clearTimeout(timer);
  }, [searchQ]);

  const loadRows = useCallback(async () => {
    if (!analysisId) return;
    setLoadingRows(true);
    try {
      const params = {
        ...buildFilterParams(filters),
        q: debouncedQ || undefined,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: pageSize,
      };
      const res = await api.exploreLogs(analysisId, params);
      setRecords(res.records || []);
      setPagination(res.pagination || { page: 1, page_size: 25, total_items: 0, total_pages: 1 });
    } catch {
      setRecords([]);
    } finally {
      setLoadingRows(false);
    }
  }, [analysisId, filters, debouncedQ, sortBy, sortDir, page, pageSize]);

  useEffect(() => {
    loadRows();
  }, [loadRows]);

  useEffect(() => {
    setPage(1);
  }, [filters, debouncedQ, pageSize]);

  if (!analysis) return <EmptyAnalysisState />;

  const toggleSort = (col) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortDir("asc");
    }
  };

  const csvUrl = api.getCsvExportUrl(analysisId, { ...filters, q: debouncedQ });

  return (
    <div className="space-y-5 pb-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
            Explorateur de logs anonymisés
          </h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            {pagination.total_items} entrée(s) valide(s) correspondant aux filtres.
          </p>
        </div>

        <a
          href={csvUrl}
          className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-semibold text-white transition"
        >
          <Download className="h-4 w-4" />
          {fr.actions.exportCsv}
        </a>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4">
        <div className="relative flex-1 min-w-[240px]">
          <Search className="h-4 w-4 text-zinc-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchQ}
            onChange={(e) => setSearchQ(e.target.value)}
            placeholder="Rechercher dans URL, client, méthode, statut ou User-Agent…"
            className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 pl-9 pr-3 py-2 text-xs"
          />
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span className="text-zinc-500">Lignes par page :</span>
          <select
            value={pageSize}
            onChange={(e) => setPageSize(Number(e.target.value))}
            className="rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-2.5 py-1.5"
          >
            {[25, 50, 100].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-zinc-100 dark:bg-zinc-950 border-b border-zinc-200 dark:border-zinc-800 text-zinc-500">
              <tr>
                <th className="py-3 px-4">
                  <button type="button" onClick={() => toggleSort("timestamp")} className="inline-flex items-center gap-1">
                    Horodatage (UTC) <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button type="button" onClick={() => toggleSort("client_id")} className="inline-flex items-center gap-1">
                    Client anonymisé <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button type="button" onClick={() => toggleSort("method")} className="inline-flex items-center gap-1">
                    Méthode <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button type="button" onClick={() => toggleSort("url")} className="inline-flex items-center gap-1">
                    Ressource demandée <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button type="button" onClick={() => toggleSort("status")} className="inline-flex items-center gap-1">
                    Statut <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button type="button" onClick={() => toggleSort("size")} className="inline-flex items-center gap-1">
                    Taille <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="py-3 px-4">User-Agent</th>
                <th className="py-3 px-4 text-right">Détail</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
              {loadingRows ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-zinc-500">
                    Chargement des entrées…
                  </td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-zinc-500">
                    Aucune entrée trouvée avec ces filtres.
                  </td>
                </tr>
              ) : (
                records.map((rec, i) => (
                  <tr
                    key={`${rec.line_number}-${i}`}
                    className="hover:bg-zinc-50 dark:hover:bg-zinc-800/50 transition"
                  >
                    <td className="py-2.5 px-4 font-mono whitespace-nowrap">
                      {rec.timestamp ? rec.timestamp.replace("T", " ").slice(0, 19) : "—"}
                    </td>
                    <td className="py-2.5 px-4 font-mono text-emerald-700 dark:text-emerald-400">
                      {rec.client_id || "—"}
                    </td>
                    <td className="py-2.5 px-4 font-semibold">{rec.method || "—"}</td>
                    <td className="py-2.5 px-4 font-mono max-w-[240px] truncate">{rec.url}</td>
                    <td className="py-2.5 px-4">
                      <StatusBadge code={rec.status} />
                    </td>
                    <td className="py-2.5 px-4 whitespace-nowrap tabular-nums">
                      {rec.size !== null && rec.size !== undefined ? `${rec.size} o` : "—"}
                    </td>
                    <td className="py-2.5 px-4 max-w-[180px] truncate text-zinc-500">
                      {rec.user_agent || "Non disponible"}
                    </td>
                    <td className="py-2.5 px-4 text-right">
                      <button
                        type="button"
                        onClick={() => setSelectedRecord(rec)}
                        className="inline-flex items-center gap-1 rounded-md border border-zinc-300 dark:border-zinc-700 px-2.5 py-1 text-[11px] hover:bg-zinc-100 dark:hover:bg-zinc-800"
                      >
                        <Eye className="h-3 w-3" />
                        {fr.actions.inspectRecord}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="px-4 py-3 border-t border-zinc-200 dark:border-zinc-800 flex items-center justify-between text-xs">
          <span className="text-zinc-500">
            Page {pagination.page} sur {pagination.total_pages}
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={pagination.page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-zinc-300 dark:border-zinc-700 px-3 py-1 disabled:opacity-40"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Précédent
            </button>
            <button
              type="button"
              disabled={pagination.page >= pagination.total_pages}
              onClick={() => setPage((p) => Math.min(pagination.total_pages, p + 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-zinc-300 dark:border-zinc-700 px-3 py-1 disabled:opacity-40"
            >
              Suivant <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {selectedRecord && (
        <div className="fixed inset-0 z-50 bg-zinc-950/75 flex items-center justify-center p-4">
          <div className="max-w-xl w-full rounded-xl border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-zinc-200 dark:border-zinc-800 pb-3">
              <h3 className="text-base font-bold">
                Entrée de log — Ligne n° {selectedRecord.line_number}
              </h3>
              <button
                type="button"
                onClick={() => setSelectedRecord(null)}
                className="p-1 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <dl className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              {[
                ["Horodatage UTC", selectedRecord.timestamp || "Non disponible"],
                ["Client anonymisé", selectedRecord.client_id || "Non disponible"],
                ["Méthode HTTP", selectedRecord.method || "Non disponible"],
                ["Protocole", selectedRecord.protocol || "Non disponible"],
                ["Code de statut", selectedRecord.status ?? "Non disponible"],
                ["Taille de réponse", selectedRecord.size != null ? `${selectedRecord.size} octets` : "Non disponible"],
                ["URL complète", selectedRecord.url || "Non disponible"],
                ["Referer", selectedRecord.referrer || "Non disponible"],
                ["User-Agent", selectedRecord.user_agent || "Non disponible"],
                ["Temps de réponse", selectedRecord.request_time != null ? `${selectedRecord.request_time} s` : "Non disponible"],
              ].map(([k, v]) => (
                <div key={k} className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3 sm:col-span-1">
                  <dt className="text-zinc-500 mb-1">{k}</dt>
                  <dd className="font-mono break-all text-zinc-900 dark:text-zinc-100">{String(v)}</dd>
                </div>
              ))}
            </dl>
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setSelectedRecord(null)}
                className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-semibold text-white"
              >
                {fr.actions.close}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
