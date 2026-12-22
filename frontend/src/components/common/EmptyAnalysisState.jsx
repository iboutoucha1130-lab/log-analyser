import { Link } from "react-router-dom";
import { UploadCloud } from "lucide-react";
import fr from "../../i18n/fr.js";

export default function EmptyAnalysisState({ title, description }) {
  return (
    <div className="max-w-xl mx-auto my-12 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-8 text-center">
      <h2 className="text-lg font-semibold text-zinc-900 dark:text-white mb-2">
        {title || fr.empty.noAnalysisTitle}
      </h2>
      <p className="text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed mb-6">
        {description || fr.empty.noAnalysisDesc}
      </p>
      <Link
        to="/importer"
        className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-sm font-semibold text-white transition"
      >
        <UploadCloud className="h-4 w-4" />
        {fr.actions.goToUpload}
      </Link>
    </div>
  );
}
