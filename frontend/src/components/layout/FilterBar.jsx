import { useEffect, useState } from "react";
import { Filter, RotateCcw, SlidersHorizontal } from "lucide-react";
import { useAnalysis } from "../../context/AnalysisContext.jsx";
import fr from "../../i18n/fr.js";

export default function FilterBar() {
  const { analysis, filters, hasActiveFilters, updateFilters, resetFilters, loading } =
    useAnalysis();
  const [open, setOpen] = useState(false);

  const [urlDraft, setUrlDraft] = useState(filters.url_search || "");
  const [clientDraft, setClientDraft] = useState(filters.client_id || "");
  const [uaDraft, setUaDraft] = useState(filters.user_agent || "");

  useEffect(() => {
    setUrlDraft(filters.url_search || "");
    setClientDraft(filters.client_id || "");
    setUaDraft(filters.user_agent || "");
  }, [filters.url_search, filters.client_id, filters.user_agent]);

  useEffect(() => {
    const timer = setTimeout(() => {
      if (
        urlDraft !== (filters.url_search || "") ||
        clientDraft !== (filters.client_id || "") ||
        uaDraft !== (filters.user_agent || "")
      ) {
        updateFilters({
          url_search: urlDraft,
          client_id: clientDraft,
          user_agent: uaDraft,
        });
      }
    }, 350);
    return () => clearTimeout(timer);
  }, [urlDraft, clientDraft, uaDraft, filters.url_search, filters.client_id, filters.user_agent, updateFilters]);

  if (!analysis) return null;

  const opts = analysis.filter_options || {};
  const statusClasses = opts.status_classes || ["2xx", "3xx", "4xx", "5xx"];
  const statusCodes = opts.status_codes || [];
  const methods = opts.methods || [];

  const handleSingleSelect = (key, value) => {
    updateFilters({ [key]: value ? [value] : [] });
  };

  return (
    <div className="mb-6 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Filter className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
          <span className="text-sm font-semibold text-zinc-800 dark:text-zinc-200">
            {fr.filters.title}
          </span>
          {hasActiveFilters && (
            <span className="inline-flex items-center rounded-md bg-emerald-500/15 border border-emerald-500/30 px-2 py-0.5 text-xs font-medium text-emerald-700 dark:text-emerald-300">
              {fr.filters.activeBadge}
            </span>
          )}
          {loading && (
            <span className="text-xs text-zinc-500 dark:text-zinc-400">Mise à jour…</span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {hasActiveFilters && (
            <button
              type="button"
              onClick={resetFilters}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-300 dark:border-zinc-700 px-3 py-1.5 text-xs font-medium text-zinc-700 dark:text-zinc-200 hover:bg-zinc-100 dark:hover:bg-zinc-800 transition"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              {fr.actions.resetFilters}
            </button>
          )}
          <button
            type="button"
            onClick={() => setOpen((o) => !o)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-zinc-100 dark:bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-800 dark:text-zinc-200 hover:bg-zinc-200 dark:hover:bg-zinc-700 transition"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            {open ? "Masquer" : "Afficher"}
          </button>
        </div>
      </div>

      {open && (
        <div className="mt-3.5 pt-3.5 border-t border-zinc-200 dark:border-zinc-800 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.dateFrom}
            </label>
            <input
              type="date"
              value={filters.date_from}
              min={opts.min_date || undefined}
              max={opts.max_date || undefined}
              onChange={(e) => updateFilters({ date_from: e.target.value })}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.dateTo}
            </label>
            <input
              type="date"
              value={filters.date_to}
              min={opts.min_date || undefined}
              max={opts.max_date || undefined}
              onChange={(e) => updateFilters({ date_to: e.target.value })}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.statusClass}
            </label>
            <select
              value={filters.status_classes[0] || ""}
              onChange={(e) => handleSingleSelect("status_classes", e.target.value)}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            >
              <option value="">{fr.filters.all}</option>
              {statusClasses.map((cls) => (
                <option key={cls} value={cls}>
                  {cls}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.statusCode}
            </label>
            <select
              value={filters.status_codes[0] || ""}
              onChange={(e) => handleSingleSelect("status_codes", e.target.value)}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            >
              <option value="">{fr.filters.all}</option>
              {statusCodes.map((code) => (
                <option key={code} value={String(code)}>
                  HTTP {code}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.method}
            </label>
            <select
              value={filters.methods[0] || ""}
              onChange={(e) => handleSingleSelect("methods", e.target.value)}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            >
              <option value="">{fr.filters.all}</option>
              {methods.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.urlSearch}
            </label>
            <input
              type="text"
              placeholder="ex. /api/ ou .pdf"
              value={urlDraft}
              onChange={(e) => setUrlDraft(e.target.value)}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.clientSearch}
            </label>
            <input
              type="text"
              placeholder="ex. client_a1b2"
              value={clientDraft}
              onChange={(e) => setClientDraft(e.target.value)}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
              {fr.filters.uaSearch}
            </label>
            <input
              type="text"
              placeholder="ex. Chrome ou Googlebot"
              value={uaDraft}
              onChange={(e) => setUaDraft(e.target.value)}
              className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-1.5 text-xs text-zinc-900 dark:text-zinc-100"
            />
          </div>
        </div>
      )}
    </div>
  );
}
