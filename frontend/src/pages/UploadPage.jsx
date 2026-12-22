import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, CheckCircle2, FileCode2, Play, UploadCloud } from "lucide-react";
import api from "../services/api.js";
import { useAnalysis } from "../context/AnalysisContext.jsx";

const FORMAT_OPTIONS = [
  { id: "apache_combined", label: "Apache Combined Log Format" },
  { id: "apache_common", label: "Apache Common Log Format (CLF)" },
  { id: "nginx_combined", label: "Nginx Access Log (Combined)" },
  { id: "nginx_common", label: "Nginx Access Log (Common)" },
  { id: "custom_delimited", label: "Format personnalisé à délimiteur (CSV / | / ; / Tab)" },
  { id: "custom_regex", label: "Format personnalisé par expression régulière" },
];

export default function UploadPage() {
  const navigate = useNavigate();
  const { setNewAnalysis } = useAnalysis();

  const [dragActive, setDragActive] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  const [metadata, setMetadata] = useState(null);
  const [detection, setDetection] = useState(null);
  const [selectedFormat, setSelectedFormat] = useState("");
  const [deduplicate, setDeduplicate] = useState(true);
  const [sourceOrigin, setSourceOrigin] = useState("Mini-site web local");

  const [delimiter, setDelimiter] = useState("|");
  const [hasHeader, setHasHeader] = useState(true);
  const [mappingText, setMappingText] = useState("timestamp,ip,method,url,status,size,user_agent");
  const [customRegex, setCustomRegex] = useState(
    '^(?P<ip>\\S+)\\s+\\[(?P<timestamp>[^\\]]+)\\]\\s+(?P<method>\\w+)\\s+(?P<url>\\S+)\\s+(?P<status>\\d{3})\\s+(?P<size>\\S+)'
  );
  const [customTestResult, setCustomTestResult] = useState(null);
  const [samples, setSamples] = useState([]);

  useEffect(() => {
    api
      .listSamples()
      .then((res) => setSamples(res.samples || []))
      .catch(() => setSamples([]));
  }, []);

  const applyUploadResponse = (res) => {
    setMetadata(res.metadata);
    setDetection(res.format_detection);
    setCustomTestResult(null);
    const detFmt = res.format_detection?.detected_format;
    setSelectedFormat(detFmt && detFmt !== "unknown" ? detFmt : "apache_combined");
    setSourceOrigin(
      res.metadata?.is_sample ? "Jeu d'exemple pédagogique" : "Mini-site web local"
    );

    const suggestion = res.format_detection?.custom_suggestion;
    if (suggestion?.mode === "delimited") {
      setDelimiter(suggestion.delimiter === "\t" ? "\\t" : suggestion.delimiter);
      setHasHeader(Boolean(suggestion.has_header));
      setMappingText((suggestion.field_mapping || []).join(","));
    }
  };

  const handleFile = async (file) => {
    if (!file) return;
    setErrorMsg(null);
    setUploading(true);
    setUploadProgress(0);
    setMetadata(null);
    setDetection(null);
    try {
      const res = await api.uploadFile(file, setUploadProgress);
      applyUploadResponse(res);
    } catch (err) {
      setErrorMsg(
        err.response?.data?.message ||
          "Erreur lors de l'importation ou de la validation du fichier."
      );
    } finally {
      setUploading(false);
    }
  };

  const handleLoadSample = async (sampleName) => {
    setErrorMsg(null);
    setUploading(true);
    setUploadProgress(100);
    try {
      const res = await api.loadSample(sampleName);
      applyUploadResponse(res);
    } catch (err) {
      setErrorMsg(
        err.response?.data?.message || "Impossible de charger ce fichier d'exemple."
      );
    } finally {
      setUploading(false);
    }
  };

  const buildCustomConfig = () => {
    if (selectedFormat === "custom_delimited") {
      return {
        delimiter,
        has_header: hasHeader,
        field_mapping: mappingText
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      };
    }
    if (selectedFormat === "custom_regex") {
      return { regex: customRegex };
    }
    return null;
  };

  const handleTestCustom = async () => {
    if (!metadata) return;
    setErrorMsg(null);
    setCustomTestResult(null);
    try {
      const res = await api.testCustomFormat({
        file_id: metadata.file_id,
        format_type: selectedFormat,
        custom_config: buildCustomConfig(),
      });
      setCustomTestResult(res);
    } catch (err) {
      setErrorMsg(err.response?.data?.message || "Configuration personnalisée invalide.");
    }
  };

  const handleStartAnalysis = async () => {
    if (!metadata || !selectedFormat) return;
    setErrorMsg(null);
    setAnalyzing(true);
    try {
      const res = await api.runAnalysis({
        file_id: metadata.file_id,
        format_type: selectedFormat,
        custom_config: buildCustomConfig(),
        deduplicate_exact_lines: deduplicate,
        source_origin: sourceOrigin,
      });
      setNewAnalysis(res.analysis);
      navigate("/tableau-de-bord");
    } catch (err) {
      setErrorMsg(
        err.response?.data?.message || "L'analyse a échoué pour ce fichier."
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const isCustomMode =
    selectedFormat === "custom_delimited" || selectedFormat === "custom_regex";

  return (
    <div className="space-y-6 pb-10">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Importer un journal HTTP
        </h1>
        <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
          Sélectionnez un fichier de logs serveur (Apache, Nginx ou personnalisé). Log Analyzer contrôle
          son encodage et détecte sa structure avant le lancement du traitement.
        </p>
      </div>

      {/* Zone Drag & Drop */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          const dropped = e.dataTransfer.files?.[0];
          handleFile(dropped);
        }}
        className={`rounded-xl border-2 border-dashed p-8 text-center transition ${
          dragActive
            ? "border-emerald-500 bg-emerald-500/10"
            : "border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900"
        }`}
      >
        <UploadCloud className="h-8 w-8 text-emerald-600 dark:text-emerald-400 mx-auto mb-3" />
        <p className="text-sm font-semibold text-zinc-800 dark:text-zinc-100">
          Déposez votre fichier de logs ici
        </p>
        <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
          Formats acceptés : <code>.log</code>, <code>.txt</code>, <code>.csv</code>,{" "}
          <code>.access</code> (50 Mo max.)
        </p>

        <label className="mt-4 inline-flex cursor-pointer items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-semibold text-white transition">
          Parcourir les fichiers
          <input
            type="file"
            accept=".log,.txt,.csv,.access"
            className="hidden"
            disabled={uploading || analyzing}
            onChange={(e) => handleFile(e.target.files?.[0])}
          />
        </label>

        {uploading && (
          <div className="mt-5 max-w-md mx-auto">
            <div className="flex justify-between text-xs text-zinc-500 dark:text-zinc-400 mb-1">
              <span>Transfert et validation…</span>
              <span>{uploadProgress} %</span>
            </div>
            <div className="h-1.5 rounded-full bg-zinc-200 dark:bg-zinc-800 overflow-hidden">
              <div
                className="h-full bg-emerald-500 transition-all duration-200"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Jeux d'exemples */}
      {samples.length > 0 && (
        <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
          <div className="text-sm font-semibold text-zinc-900 dark:text-zinc-100 mb-3">
            Jeux de logs d'exemple
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {samples.map((s) => (
              <button
                key={s.name}
                type="button"
                disabled={uploading || analyzing}
                onClick={() => handleLoadSample(s.name)}
                className="text-left rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950 hover:border-emerald-500/60 disabled:opacity-50 p-3 transition"
              >
                <div className="text-xs font-mono font-semibold text-emerald-700 dark:text-emerald-400">
                  {s.name}
                </div>
                <div className="text-[11px] text-zinc-500 dark:text-zinc-400 mt-1">
                  {s.description}
                </div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Erreur de validation */}
      {errorMsg && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 flex items-start gap-3 text-sm text-rose-700 dark:text-rose-300">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
          <div>
            <div className="font-semibold">Validation ou traitement interrompu</div>
            <p className="mt-0.5 text-xs leading-relaxed">{errorMsg}</p>
          </div>
        </div>
      )}

      {/* Résultat validation & détection */}
      {metadata && detection && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-3">
              <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-400 text-sm font-semibold">
                <CheckCircle2 className="h-4 w-4" />
                Fichier validé
              </div>
              <dl className="grid grid-cols-2 gap-3 text-xs pt-1">
                <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
                  <dt className="text-zinc-500">Nom du fichier</dt>
                  <dd className="font-mono font-semibold mt-0.5 truncate">
                    {metadata.original_filename}
                  </dd>
                </div>
                <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
                  <dt className="text-zinc-500">Taille / Encodage</dt>
                  <dd className="font-semibold mt-0.5">
                    {metadata.size_human} · {metadata.encoding}
                  </dd>
                </div>
                <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
                  <dt className="text-zinc-500">Lignes lues</dt>
                  <dd className="font-semibold mt-0.5">
                    {metadata.total_lines} ({metadata.non_empty_lines} non vides)
                  </dd>
                </div>
                <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 p-3">
                  <dt className="text-zinc-500">Rétention temporaire</dt>
                  <dd className="font-semibold mt-0.5">
                    {metadata.retention_hours} heure(s)
                  </dd>
                </div>
              </dl>
            </div>

            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-semibold text-zinc-900 dark:text-white">
                  Détection du format
                </span>
                <span
                  className={`rounded-md px-2.5 py-0.5 text-xs font-semibold ${
                    detection.reliable
                      ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30"
                      : "bg-amber-500/15 text-amber-700 dark:text-amber-400 border border-amber-500/30"
                  }`}
                >
                  Confiance : {detection.confidence} %
                </span>
              </div>
              <p className="text-sm font-medium text-emerald-700 dark:text-emerald-400">
                {detection.format_label}
              </p>
              <p className="text-xs text-zinc-600 dark:text-zinc-300 leading-relaxed">
                {detection.explanation}
              </p>
              {detection.limitations?.length > 0 && (
                <ul className="space-y-1 text-xs text-amber-800 dark:text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded-lg p-3">
                  {detection.limitations.map((lim, i) => (
                    <li key={i}>• {lim}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {detection.detected_fields?.length > 0 && (
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5">
              <h3 className="text-sm font-semibold text-zinc-900 dark:text-white mb-3">
                Champs identifiés
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
                {detection.detected_fields.map((field) => (
                  <div
                    key={field}
                    className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950 p-3 text-xs"
                  >
                    <span className="font-mono font-semibold text-emerald-700 dark:text-emerald-400">
                      {field}
                    </span>
                    <p className="mt-1 text-zinc-600 dark:text-zinc-400">
                      {detection.field_descriptions?.[field]}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Configuration et lancement */}
          <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-4">
            <div className="text-sm font-semibold text-zinc-900 dark:text-white">
              Paramètres d'analyse
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
                  Format retenu
                </label>
                <select
                  value={selectedFormat}
                  onChange={(e) => {
                    setSelectedFormat(e.target.value);
                    setCustomTestResult(null);
                  }}
                  className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-2 text-sm text-zinc-900 dark:text-zinc-100"
                >
                  {FORMAT_OPTIONS.map((opt) => (
                    <option key={opt.id} value={opt.id}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-500 dark:text-zinc-400 mb-1">
                  Provenance du journal
                </label>
                <select
                  value={sourceOrigin}
                  onChange={(e) => setSourceOrigin(e.target.value)}
                  className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 px-3 py-2 text-sm text-zinc-900 dark:text-zinc-100"
                >
                  <option value="Mini-site web local">Mini-site web local</option>
                  <option value="Serveur HTTP (Apache / Nginx)">Serveur HTTP (Apache / Nginx)</option>
                  <option value="Jeu d'exemple pédagogique">Jeu d'exemple pédagogique</option>
                  <option value="Autre source">Autre source</option>
                </select>
              </div>
            </div>

            <div className="flex items-center">
              <label className="flex items-center gap-2.5 text-xs text-zinc-700 dark:text-zinc-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={deduplicate}
                  onChange={(e) => setDeduplicate(e.target.checked)}
                  className="rounded border-zinc-400 dark:border-zinc-600 accent-emerald-600"
                />
                Exclure les doublons exacts (lignes rigoureusement identiques)
              </label>
            </div>

            {isCustomMode && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-4 space-y-3">
                {selectedFormat === "custom_delimited" ? (
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <div>
                      <label className="block text-xs font-medium mb-1">Séparateur</label>
                      <input
                        type="text"
                        value={delimiter}
                        onChange={(e) => setDelimiter(e.target.value)}
                        className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950 px-3 py-1.5 text-xs font-mono"
                      />
                    </div>
                    <div className="md:col-span-2">
                      <label className="block text-xs font-medium mb-1">
                        Correspondance des colonnes (séparées par des virgules)
                      </label>
                      <input
                        type="text"
                        value={mappingText}
                        onChange={(e) => setMappingText(e.target.value)}
                        className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950 px-3 py-1.5 text-xs font-mono"
                      />
                    </div>
                    <label className="flex items-center gap-2 text-xs">
                      <input
                        type="checkbox"
                        checked={hasHeader}
                        onChange={(e) => setHasHeader(e.target.checked)}
                        className="accent-emerald-600"
                      />
                      La première ligne est un en-tête
                    </label>
                  </div>
                ) : (
                  <div>
                    <label className="block text-xs font-medium mb-1">
                      Expression régulière à groupes nommés <code>(?P&lt;nom&gt;...)</code>
                    </label>
                    <input
                      type="text"
                      value={customRegex}
                      onChange={(e) => setCustomRegex(e.target.value)}
                      className="w-full rounded-lg border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-950 px-3 py-2 text-xs font-mono"
                    />
                  </div>
                )}

                <div className="flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={handleTestCustom}
                    className="rounded-lg border border-emerald-500/40 bg-emerald-500/15 hover:bg-emerald-500/25 px-3.5 py-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-300"
                  >
                    Tester sur l'aperçu
                  </button>
                  {customTestResult && (
                    <span className="text-xs text-emerald-700 dark:text-emerald-400 font-medium">
                      {customTestResult.message}
                    </span>
                  )}
                </div>

                {customTestResult?.preview?.length > 0 && (
                  <div className="overflow-x-auto pt-2">
                    <table className="w-full text-left text-[11px]">
                      <thead className="border-b border-zinc-200 dark:border-zinc-800 text-zinc-500">
                        <tr>
                          <th className="py-1.5 pr-3">Ligne</th>
                          <th className="py-1.5 pr-3">Horodatage</th>
                          <th className="py-1.5 pr-3">Méthode</th>
                          <th className="py-1.5 pr-3">URL</th>
                          <th className="py-1.5 pr-3">Statut</th>
                          <th className="py-1.5">Taille</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800 font-mono">
                        {customTestResult.preview.map((row) => (
                          <tr key={row.line_number}>
                            <td className="py-1.5 pr-3">{row.line_number}</td>
                            <td className="py-1.5 pr-3">{row.timestamp || "—"}</td>
                            <td className="py-1.5 pr-3">{row.method || "—"}</td>
                            <td className="py-1.5 pr-3 max-w-[200px] truncate">{row.url || "—"}</td>
                            <td className="py-1.5 pr-3">{row.status || "—"}</td>
                            <td className="py-1.5">{row.size || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            <div>
              <div className="flex items-center gap-2 text-xs font-semibold text-zinc-600 dark:text-zinc-300 mb-2">
                <FileCode2 className="h-4 w-4" />
                Aperçu des premières lignes brutes
              </div>
              <pre className="max-h-52 overflow-auto rounded-lg bg-zinc-100 dark:bg-zinc-950 text-zinc-800 dark:text-zinc-300 p-3.5 text-[11px] font-mono border border-zinc-200 dark:border-zinc-800">
                {(metadata.preview_lines || []).join("\n")}
              </pre>
            </div>

            <div className="pt-2 flex justify-end">
              <button
                type="button"
                disabled={analyzing}
                onClick={handleStartAnalysis}
                className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-60 px-5 py-2.5 text-sm font-semibold text-white transition"
              >
                <Play className="h-4 w-4" />
                {analyzing ? "Analyse en cours…" : "Lancer l'analyse"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
