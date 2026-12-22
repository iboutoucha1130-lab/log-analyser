import { Link } from "react-router-dom";
import { ArrowRight, UploadCloud } from "lucide-react";
import BrandLogo from "../components/common/BrandLogo.jsx";
import heroLogsImg from "../assets/hero-logs.jpg";
import fr from "../i18n/fr.js";

export default function LandingPage() {
  const capabilities = [
    {
      title: "Détection automatique du format",
      desc: "Identifie les journaux Apache Common, Apache Combined, Nginx ou les formats structurés par délimiteur avec aperçu et réglage manuel.",
    },
    {
      title: "Nettoyage et traçabilité des rejets",
      desc: "Isole les lignes malformées, vérifie les horodatages UTC et les codes HTTP (100–599), préserve les tailles absentes et trace chaque motif d'exclusion.",
    },
    {
      title: "Anonymisation des adresses IP",
      desc: "Pseudonymise les adresses IP clientes via HMAC-SHA256 avant le stockage analytique, l'affichage et l'exportation.",
    },
    {
      title: "Analyse temporelle et anomalies",
      desc: "Agrège le trafic selon une granularité adaptée (minute, heure ou jour), identifie les pics et signale les rafales d'erreurs 4xx/5xx.",
    },
    {
      title: "Interprétations nuancées",
      desc: "Distingue systématiquement les faits mesurés des hypothèses techniques et rappelle les limites propres aux journaux HTTP.",
    },
    {
      title: "Exploration et exports",
      desc: "Filtrez l'ensemble des graphiques, inspectez les entrées individuelles et exportez vos résultats en CSV ou en rapport PDF.",
    },
  ];

  const formats = [
    {
      name: "Apache Common Log Format (CLF)",
      sample: '198.51.100.12 - alice [01/Dec/2026:08:00:01 +0000] "GET /index.html HTTP/1.1" 200 5120',
      note: "Format minimal à 7 champs, sans en-tête Referer ni User-Agent.",
    },
    {
      name: "Apache Combined Log Format",
      sample: '192.168.10.14 - - [02/Dec/2026:08:12:04 +0100] "GET / HTTP/1.1" 200 18420 "-" "Mozilla/5.0..."',
      note: "Format standard incluant les en-têtes Referer et User-Agent.",
    },
    {
      name: "Nginx Access Logs (Common, Combined et étendu)",
      sample: '10.20.30.1 - - [03/Dec/2026:12:00:01 +0000] "GET /api/v1/articles HTTP/2.0" 200 8420 "-" "Chrome/131" rt=0.024',
      note: "Prise en charge des journaux Nginx standard et des métriques étendues (request_time).",
    },
    {
      name: "Formats personnalisés (délimiteur ou expression régulière)",
      sample: "2026-12-03T08:00:00Z|192.0.2.10|GET|/accueil|200|12400|Chrome/131",
      note: "Correspondance configurable des colonnes (|, ;, virgule, tabulation) ou expression régulière à groupes nommés.",
    },
  ];

  const pipeline = [
    { step: "01", label: "Validation et détection", detail: "Contrôle d'encodage, aperçu brut et identification du format" },
    { step: "02", label: "Nettoyage et pseudonymisation", detail: "Normalisation UTC, gestion des valeurs nulles et hachage IP" },
    { step: "03", label: "Calculs et visualisations", detail: "Statuts HTTP, ressources, courbes temporelles et anomalies" },
    { step: "04", label: "Exploration et rapports", detail: "Filtres croisés, table paginée et exports CSV / PDF" },
  ];

  return (
    <div className="space-y-12 pb-12">
      {/* En-tête principal */}
      <section className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-7 sm:p-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-6 space-y-5">
            <div className="inline-flex items-center gap-2.5 text-xs font-semibold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
              <BrandLogo className="h-6 w-6 shrink-0" />
              <span>{fr.app.subtitle}</span>
            </div>

            <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-zinc-900 dark:text-white">
              {fr.app.name}
            </h1>

            <p className="text-base text-zinc-600 dark:text-zinc-300 leading-relaxed max-w-2xl">
              {fr.app.tagline} Conçu pour transformer des journaux serveur bruts en diagnostics
              fiables, sans extrapoler au-delà des traces enregistrées.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                to="/importer"
                className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-white transition"
              >
                <UploadCloud className="h-4 w-4" />
                {fr.actions.analyzeLogs}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#formats"
                className="inline-flex items-center gap-2 rounded-lg border border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-700 px-4 py-2.5 text-sm font-medium text-zinc-800 dark:text-zinc-200 transition"
              >
                Formats pris en charge
              </a>
            </div>
          </div>

          <div className="lg:col-span-6">
            <div className="overflow-hidden rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-950 shadow-sm">
              <img
                src={heroLogsImg}
                alt="Aperçu analytique Log Analyzer : répartition du trafic, évolution temporelle et flux de journaux HTTP"
                className="w-full h-auto block object-cover"
              />
            </div>
          </div>
        </div>

        {/* Chaîne de traitement */}
        <div className="mt-8 pt-6 border-t border-zinc-200 dark:border-zinc-800 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {pipeline.map((item) => (
            <div
              key={item.step}
              className="flex items-start gap-3 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950 p-3"
            >
              <span className="text-xs font-mono font-bold text-emerald-600 dark:text-emerald-400 pt-0.5">
                {item.step}
              </span>
              <div className="min-w-0">
                <div className="text-xs font-semibold text-zinc-900 dark:text-zinc-100">
                  {item.label}
                </div>
                <div className="text-xs text-zinc-500 dark:text-zinc-400 mt-0.5">
                  {item.detail}
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Fonctionnalités */}
      <section id="fonctionnalites" className="space-y-4">
        <div>
          <h2 className="text-xl font-bold text-zinc-900 dark:text-white">
            Périmètre fonctionnel
          </h2>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Chaque module opère exclusivement sur les entrées HTTP extraites du fichier importé.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {capabilities.map((cap) => (
            <div
              key={cap.title}
              className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5"
            >
              <h3 className="text-sm font-semibold text-zinc-900 dark:text-white mb-1.5">
                {cap.title}
              </h3>
              <p className="text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
                {cap.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Formats supportés */}
      <section id="formats" className="space-y-4">
        <h2 className="text-xl font-bold text-zinc-900 dark:text-white">
          Formats de journaux HTTP acceptés
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {formats.map((f) => (
            <div
              key={f.name}
              className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-2.5"
            >
              <div className="text-sm font-semibold text-zinc-900 dark:text-white">
                {f.name}
              </div>
              <pre className="rounded-lg bg-zinc-100 dark:bg-zinc-950 text-zinc-800 dark:text-zinc-300 p-3 text-[11px] font-mono overflow-x-auto border border-zinc-200 dark:border-zinc-800">
                {f.sample}
              </pre>
              <p className="text-xs text-zinc-500 dark:text-zinc-400">{f.note}</p>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-zinc-200 dark:border-zinc-800 pt-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 text-xs text-zinc-500 dark:text-zinc-400">
        <div>
          <span className="font-semibold text-zinc-700 dark:text-zinc-200">{fr.app.name}</span> —{" "}
          {fr.app.subtitle}
        </div>
        <div>Données traitées localement avec pseudonymisation des adresses IP</div>
      </footer>
    </div>
  );
}
