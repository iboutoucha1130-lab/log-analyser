import { createContext, useCallback, useContext, useEffect, useState } from "react";
import api from "../services/api.js";

const DEFAULT_FILTERS = {
  date_from: "",
  date_to: "",
  status_classes: [],
  status_codes: [],
  methods: [],
  url_search: "",
  client_id: "",
  user_agent: "",
};

const AnalysisContext = createContext(null);

export function AnalysisProvider({ children }) {
  const [analysisId, setAnalysisId] = useState(
    () => sessionStorage.getItem("weblog_analysis_id") || null
  );
  const [analysis, setAnalysis] = useState(null);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchAnalysis = useCallback(async (id, nextFilters = DEFAULT_FILTERS) => {
    if (!id) return null;
    setLoading(true);
    setError(null);
    try {
      const res = await api.getAnalysis(id, nextFilters);
      setAnalysis(res.analysis);
      setAnalysisId(id);
      sessionStorage.setItem("weblog_analysis_id", id);
      return res.analysis;
    } catch (err) {
      const msg =
        err.response?.data?.message ||
        "Impossible de charger les données de cette analyse.";
      setError(msg);
      if (err.response?.status === 404) {
        sessionStorage.removeItem("weblog_analysis_id");
        setAnalysisId(null);
        setAnalysis(null);
      }
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (analysisId && !analysis) {
      fetchAnalysis(analysisId, filters);
    }
  }, [analysisId, analysis, fetchAnalysis, filters]);

  const setNewAnalysis = useCallback((payload) => {
    setAnalysis(payload);
    setAnalysisId(payload.analysis_id);
    setFilters(DEFAULT_FILTERS);
    setError(null);
    sessionStorage.setItem("weblog_analysis_id", payload.analysis_id);
  }, []);

  const updateFilters = useCallback(
    async (partial) => {
      const next = { ...filters, ...partial };
      setFilters(next);
      if (analysisId) {
        await fetchAnalysis(analysisId, next);
      }
    },
    [filters, analysisId, fetchAnalysis]
  );

  const resetFilters = useCallback(async () => {
    setFilters(DEFAULT_FILTERS);
    if (analysisId) {
      await fetchAnalysis(analysisId, DEFAULT_FILTERS);
    }
  }, [analysisId, fetchAnalysis]);

  const hasActiveFilters =
    Boolean(filters.date_from) ||
    Boolean(filters.date_to) ||
    filters.status_classes.length > 0 ||
    filters.status_codes.length > 0 ||
    filters.methods.length > 0 ||
    Boolean(filters.url_search) ||
    Boolean(filters.client_id) ||
    Boolean(filters.user_agent);

  return (
    <AnalysisContext.Provider
      value={{
        analysisId,
        analysis,
        filters,
        hasActiveFilters,
        loading,
        error,
        setNewAnalysis,
        updateFilters,
        resetFilters,
        refreshAnalysis: () => fetchAnalysis(analysisId, filters),
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  return useContext(AnalysisContext);
}
