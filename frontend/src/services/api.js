import axios from "axios";

const apiClient = axios.create({
  baseURL: "/api",
  timeout: 60000,
});

export function buildFilterParams(filters = {}) {
  const params = {};
  if (filters.date_from) params.date_from = filters.date_from;
  if (filters.date_to) params.date_to = filters.date_to;
  if (filters.status_codes?.length) params.status_codes = filters.status_codes.join(",");
  if (filters.status_classes?.length) params.status_classes = filters.status_classes.join(",");
  if (filters.methods?.length) params.methods = filters.methods.join(",");
  if (filters.url_search) params.url_search = filters.url_search;
  if (filters.client_id) params.client_id = filters.client_id;
  if (filters.user_agent) params.user_agent = filters.user_agent;
  if (filters.q) params.q = filters.q;
  return params;
}

export const api = {
  checkHealth: () => apiClient.get("/health").then((r) => r.data),

  listSamples: () => apiClient.get("/samples").then((r) => r.data),

  listFormats: () => apiClient.get("/formats").then((r) => r.data),

  uploadFile: (file, onProgress) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiClient
      .post("/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      })
      .then((r) => r.data);
  },

  loadSample: (sampleName) =>
    apiClient.post(`/upload/sample/${encodeURIComponent(sampleName)}`).then((r) => r.data),

  testCustomFormat: (payload) =>
    apiClient.post("/upload/test-custom", payload).then((r) => r.data),

  runAnalysis: (payload) => apiClient.post("/analysis/run", payload).then((r) => r.data),

  getAnalysis: (analysisId, filters = {}) =>
    apiClient
      .get(`/analysis/${encodeURIComponent(analysisId)}`, {
        params: buildFilterParams(filters),
      })
      .then((r) => r.data),

  exploreLogs: (analysisId, params = {}) =>
    apiClient
      .get(`/analysis/${encodeURIComponent(analysisId)}/logs`, { params })
      .then((r) => r.data),

  getCsvExportUrl: (analysisId, filters = {}) => {
    const search = new URLSearchParams(buildFilterParams(filters)).toString();
    return `/api/export/${encodeURIComponent(analysisId)}/csv${search ? `?${search}` : ""}`;
  },

  getPdfExportUrl: (analysisId, filters = {}) => {
    const search = new URLSearchParams(buildFilterParams(filters)).toString();
    return `/api/export/${encodeURIComponent(analysisId)}/pdf${search ? `?${search}` : ""}`;
  },
};

export default api;
