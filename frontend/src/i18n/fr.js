/**
 * Dictionnaire linguistique centralisé en français pour Log Analyzer.
 */
export const fr = {
  app: {
    name: "Log Analyzer",
    subtitle: "Analyse de journaux serveur HTTP",
    tagline:
      "Importez, nettoyez et explorez vos journaux d'accès HTTP pour diagnostiquer le trafic, les codes de statut et les anomalies.",
  },
  nav: {
    home: "Accueil",
    upload: "Importer un journal",
    overview: "Vue d'ensemble",
    traffic: "Trafic temporel",
    status: "Codes de statut HTTP",
    resources: "Ressources & URLs",
    userAgents: "User-Agents",
    explorer: "Explorateur de logs",
    quality: "Qualité des données",
    reports: "Synthèse & exports",
  },
  actions: {
    analyzeLogs: "Importer un fichier",
    analyzeFile: "Analyser le fichier",
    exploreFeatures: "Fonctionnalités",
    resetFilters: "Réinitialiser les filtres",
    exportReportPdf: "Télécharger le rapport PDF",
    exportCsv: "Exporter en CSV",
    switchToLight: "Passer au thème clair",
    switchToDark: "Passer au thème sombre",
    applyFilters: "Appliquer",
    inspectRecord: "Détails",
    close: "Fermer",
    goToUpload: "Importer un journal",
  },
  empty: {
    noAnalysisTitle: "Aucune analyse chargée",
    noAnalysisDesc:
      "Importez un fichier de logs HTTP (Apache, Nginx ou format personnalisé) ou sélectionnez un jeu d'exemple pour afficher les statistiques.",
    noChartData: "Données insuffisantes pour afficher ce graphique sur la sélection actuelle.",
  },
  filters: {
    title: "Filtres d'analyse",
    dateFrom: "Date de début",
    dateTo: "Date de fin",
    statusClass: "Classe HTTP",
    statusCode: "Code HTTP",
    method: "Méthode HTTP",
    urlSearch: "Filtrer par URL",
    clientSearch: "Identifiant client",
    uaSearch: "User-Agent",
    all: "Tous",
    activeBadge: "Filtres actifs",
  },
};

export const currentLocale = "fr";
export default fr;
