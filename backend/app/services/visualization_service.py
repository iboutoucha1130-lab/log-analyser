"""Préparation des structures de données pour les graphiques interactifs Recharts."""

from __future__ import annotations

from typing import Any


class VisualizationService:
    """Assemble des séries prêtes à être affichées par Recharts avec états vides explicites."""

    def build_charts(
        self,
        stats: dict[str, Any],
        traffic_data: dict[str, Any],
        status_data: dict[str, Any],
        resource_data: dict[str, Any],
        ua_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Prépare les 8 graphiques obligatoires et les graphiques complémentaires."""
        return {
            "requests_over_time": {
                "title": "Évolution des requêtes HTTP dans le temps",
                "available": not traffic_data.get("empty", True) and len(traffic_data.get("timeline", [])) > 0,
                "empty_reason": "Aucune donnée temporelle disponible pour tracer l'évolution du trafic.",
                "granularity": traffic_data.get("granularity", "heure"),
                "data": traffic_data.get("timeline", []),
            },
            "top_resources_bar": {
                "title": "Ressources (URLs) les plus demandées",
                "available": len(resource_data.get("top_urls", [])) > 0,
                "empty_reason": "Aucune ressource URL exploitable dans le jeu filtré.",
                "data": resource_data.get("top_urls", [])[:10],
            },
            "status_distribution_pie": {
                "title": "Répartition des codes de statut HTTP",
                "available": len(status_data.get("status_distribution", [])) > 0,
                "empty_reason": "Aucun code de statut HTTP présent.",
                "data": status_data.get("status_distribution", []),
            },
            "status_class_bar": {
                "title": "Comparaison des classes HTTP (2xx, 3xx, 4xx, 5xx)",
                "available": len(status_data.get("class_comparison", [])) > 0,
                "empty_reason": "Aucune classe HTTP calculable.",
                "data": status_data.get("class_comparison", []),
            },
            "http_methods_bar": {
                "title": "Répartition des méthodes HTTP",
                "available": len(stats.get("methods_distribution", [])) > 0,
                "empty_reason": "Le champ méthode HTTP est absent ou vide dans ce jeu de données.",
                "data": stats.get("methods_distribution", []),
            },
            "response_size_histogram": {
                "title": "Distribution des tailles de réponse",
                "available": len(stats.get("response_size_histogram", [])) > 0,
                "empty_reason": "Aucune taille de réponse numérique valide n'est disponible dans ce fichier.",
                "data": stats.get("response_size_histogram", []),
            },
            "day_hour_heatmap": {
                "title": "Carte thermique du trafic par jour et par heure",
                "available": traffic_data.get("heatmap", {}).get("available", False),
                "empty_reason": traffic_data.get("heatmap", {}).get(
                    "reason", "Aucune donnée temporelle disponible pour afficher la matrice jour/heure."
                ),
                "max_value": traffic_data.get("heatmap", {}).get("max_value", 0),
                "partial_coverage": traffic_data.get("heatmap", {}).get("partial_coverage", False),
                "unique_dates": traffic_data.get("heatmap", {}).get("unique_dates", 0),
                "data": traffic_data.get("heatmap", {}).get("cells", []),
            },
            "user_agent_bar": {
                "title": "Distribution des clients User-Agent (navigateurs et robots déclarés)",
                "available": ua_data.get("available", False) and len(ua_data.get("browsers", [])) > 0,
                "empty_reason": ua_data.get(
                    "reason",
                    "Le champ User-Agent n'est pas présent dans ce format de log.",
                ),
                "data": ua_data.get("browsers", []),
            },
            "hourly_traffic": {
                "title": "Répartition horaire des requêtes (00h–23h)",
                "available": not traffic_data.get("empty", True),
                "empty_reason": "Aucune donnée horaire disponible.",
                "data": traffic_data.get("by_hour", []),
            },
            "daily_traffic": {
                "title": "Trafic par jour de la semaine",
                "available": not traffic_data.get("empty", True),
                "empty_reason": "Aucune donnée journalière disponible.",
                "data": traffic_data.get("by_day_of_week", []),
            },
        }
