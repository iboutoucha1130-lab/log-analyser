import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  BarChart3,
  Bot,
  FileCheck2,
  FileText,
  FolderKanban,
  Home,
  LayoutDashboard,
  Menu,
  Moon,
  ShieldAlert,
  Sun,
  Table2,
  UploadCloud,
  X,
} from "lucide-react";
import { useTheme } from "../../context/ThemeContext.jsx";
import { useAnalysis } from "../../context/AnalysisContext.jsx";
import BrandLogo from "../common/BrandLogo.jsx";
import FilterBar from "./FilterBar.jsx";
import fr from "../../i18n/fr.js";

const NAV_ITEMS = [
  { to: "/", label: fr.nav.home, icon: Home },
  { to: "/importer", label: fr.nav.upload, icon: UploadCloud },
  { to: "/tableau-de-bord", label: fr.nav.overview, icon: LayoutDashboard },
  { to: "/trafic", label: fr.nav.traffic, icon: BarChart3 },
  { to: "/statuts", label: fr.nav.status, icon: ShieldAlert },
  { to: "/ressources", label: fr.nav.resources, icon: FolderKanban },
  { to: "/user-agents", label: fr.nav.userAgents, icon: Bot },
  { to: "/explorateur", label: fr.nav.explorer, icon: Table2 },
  { to: "/qualite", label: fr.nav.quality, icon: FileCheck2 },
  { to: "/rapports", label: fr.nav.reports, icon: FileText },
];

export default function AppShell() {
  const { theme, toggleTheme } = useTheme();
  const { analysis } = useAnalysis();
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  const currentNav = NAV_ITEMS.find((n) => n.to === location.pathname);

  useEffect(() => {
    document.title = currentNav && currentNav.to !== "/"
      ? `${currentNav.label} — ${fr.app.name}`
      : `${fr.app.name} — ${fr.app.subtitle}`;
  }, [currentNav]);

  const showFilterBar =
    analysis &&
    location.pathname !== "/" &&
    location.pathname !== "/importer" &&
    location.pathname !== "/qualite";

  return (
    <div className="min-h-screen flex bg-zinc-50 dark:bg-zinc-950 text-zinc-900 dark:text-zinc-100">
      {/* Sidebar Desktop */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col border-r border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900">
        <div className="h-14 px-4 flex items-center gap-3 border-b border-zinc-200 dark:border-zinc-800">
          <BrandLogo className="h-8 w-8 shrink-0" />
          <div className="min-w-0">
            <div className="text-sm font-bold tracking-tight text-zinc-900 dark:text-white">
              {fr.app.name}
            </div>
            <div className="text-[11px] text-zinc-500 dark:text-zinc-400 truncate">
              {fr.app.subtitle}
            </div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-0.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                    isActive
                      ? "bg-emerald-600 text-white"
                      : "text-zinc-600 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-zinc-200 dark:border-zinc-800 text-xs text-zinc-500 dark:text-zinc-400">
          {analysis ? (
            <div className="rounded-lg bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 p-2.5">
              <div className="font-mono text-[11px] font-semibold text-zinc-800 dark:text-zinc-200 truncate">
                {analysis.metadata?.original_filename}
              </div>
              <div className="mt-0.5 text-[11px]">
                {analysis.general_stats?.total_requests ?? 0} requêtes analysées
              </div>
            </div>
          ) : (
            <div className="px-1 text-[11px]">Aucun fichier actif</div>
          )}
        </div>
      </aside>

      {/* Drawer Mobile */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-zinc-950/70"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-64 max-w-full bg-white dark:bg-zinc-900 h-full flex flex-col border-r border-zinc-200 dark:border-zinc-800 z-10">
            <div className="h-14 px-4 flex items-center justify-between border-b border-zinc-200 dark:border-zinc-800">
              <div className="flex items-center gap-2 font-bold text-sm">
                <BrandLogo className="h-7 w-7 shrink-0" />
                {fr.app.name}
              </div>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="p-1.5 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-800"
                aria-label="Fermer le menu"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-0.5">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium ${
                        isActive
                          ? "bg-emerald-600 text-white"
                          : "text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 px-4 sm:px-6 border-b border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg border border-zinc-200 dark:border-zinc-800 hover:bg-zinc-100 dark:hover:bg-zinc-800"
              aria-label="Ouvrir la navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="text-sm font-semibold text-zinc-800 dark:text-zinc-200">
              {NAV_ITEMS.find((n) => n.to === location.pathname)?.label || fr.app.name}
            </div>
          </div>

          <div className="flex items-center gap-3">
            {analysis && (
              <span className="hidden sm:inline-flex items-center gap-2 rounded-lg border border-zinc-200 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-800 px-2.5 py-1 text-xs font-medium text-zinc-700 dark:text-zinc-300">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                {analysis.format_detection?.format_label}
              </span>
            )}
            <button
              type="button"
              onClick={toggleTheme}
              title={theme === "dark" ? fr.actions.switchToLight : fr.actions.switchToDark}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-800 px-2.5 py-1.5 text-xs font-medium text-zinc-700 dark:text-zinc-200 hover:bg-zinc-100 dark:hover:bg-zinc-700 transition"
            >
              {theme === "dark" ? (
                <>
                  <Sun className="h-3.5 w-3.5 text-amber-400" />
                  <span className="hidden sm:inline">Thème clair</span>
                </>
              ) : (
                <>
                  <Moon className="h-3.5 w-3.5 text-zinc-600" />
                  <span className="hidden sm:inline">Thème sombre</span>
                </>
              )}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {showFilterBar && <FilterBar />}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
