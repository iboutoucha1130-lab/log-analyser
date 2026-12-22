# Conformité académique et résultats attendus — WebLog Analyzer

## 1. Grille de correspondance des 12 exigences académiques

| Exigence académique | Implémentation exacte dans WebLog Analyzer |
| --- | --- |
| **1. Compréhension du format HTTP et de ses champs** | Détecteur automatique (`backend/app/services/format_detector.py`) identifiant Apache CLF, Apache Combined, Nginx et formats personnalisés, avec description pédagogique en français de chaque champ extrait (`FIELD_DESCRIPTIONS_FR`), affichée sur la page **Importer un fichier de logs** (`/importer`) et dans le rapport PDF. |
| **2. Lecture et extraction des données avec Python** | Moteur modulaire (`backend/app/services/log_parser.py`) extrayant horodatage, IP, méthode, URL, protocole, statut HTTP, taille, Referer, User-Agent et champs personnalisés sans jamais inventer de champ absent. |
| **3. Nettoyage et validation des données** | Pipeline `data_validator.py` + `data_cleaner.py` : contrôle des champs obligatoires, conversion des dates en UTC, vérification des codes HTTP (`100–599`), préservation des tailles manquantes (`-` → `NaN`), déduplication justifiée des lignes exactes et anonymisation HMAC-SHA256 des IP (`utils/anonymizer.py`). |
| **4. Comptage des lignes rejetées** | Traçabilité complète sur la page **Qualité des données** (`/qualite`) : total de lignes originales, valides, invalides, écartées, doublons détectés, valeurs manquantes, taux de réussite et motifs exacts par ligne rejetée. |
| **5. Calcul des requêtes par page / ressource** | Module `resource_analyzer.py` et page **Analyse des ressources** (`/ressources`) : URLs les plus/moins demandées, part relative (%), erreurs par ressource, volume de données transférées par URL. |
| **6. Distribution des statuts HTTP (200, 404, 500, etc.)** | Module `status_analyzer.py` et page **Codes de réponse HTTP** (`/statuts`) : comparaison 2xx/3xx/4xx/5xx, répartition des codes réellement présents dans le fichier, focus sur 200/301/302/400/401/403/404/500/502/503 et URLs associées aux erreurs. |
| **7. Requêtes dans le temps** | Module `traffic_analyzer.py` et page **Analyse du trafic** (`/trafic`) : granularité adaptative (minute, heure ou jour), trafic horaire (`00h–23h`), par jour de la semaine, par date et carte thermique jour/heure. |
| **8. Au moins trois indicateurs statistiques** | `stats_calculator.py` calcule **12 indicateurs obligatoires** (total requêtes, succès 2xx, 4xx, 5xx, taux associés, volume transféré, taille moyenne/min/max, débit moyen par intervalle, ressources distinctes) avec formules explicites affichées sur `/rapports`. |
| **9. Au moins deux graphiques pertinents** | `visualization_service.py` + `AnalyticsCharts.jsx` fournissent **10 visualisations Recharts** interactives en français (évolution temporelle, barres ressources, donut statuts, classes HTTP, méthodes, histogramme tailles, heatmap jour/heure, User-Agents, horaire, journalier). |
| **10. Commentaire sur les pics et anomalies** | Détection statistique IQR de pics, salves 5xx et concentrations 4xx par client anonymisé dans `traffic_analyzer.py`, commentée dynamiquement dans `interpretation_engine.py` (faits observés / explications possibles / limites). |
| **11. Pourquoi les logs ne donnent pas directement les visiteurs uniques** | Section dédiée dans `interpretation_engine.py` (`methodological_limitations`), sur la page `/rapports` et dans le PDF : IP partagées (NAT/proxy), IP dynamiques, absence de cookies/identifiant persistant, requêtes multiples par page web. |
| **12. Comparaison logs serveur vs limites de la méthode de collecte** | Comparaison explicite entre données disponibles dans les journaux HTTP et interactions absentes (clics réels, scroll, formulaires, temps de lecture, erreurs JS côté navigateur). |

---

## 2. Résultats attendus sur les jeux de test fournis (`sample_logs/`)

| Jeu de test | Format attendu | Lignes originales | Valides attendues | Écartées attendues | Particularités vérifiées |
| --- | --- | --- | --- | --- | --- |
| `apache_combined.log` | `apache_combined` (100 %) | 24 | 24 | 0 | Contient 200, 204 (`size` = `-`), 301, 302, 401, 403, 404, 500, 502, 503 + Googlebot, Bingbot, UptimeRobot, cURL, Chrome, Firefox, Safari, Edge. |
| `apache_common.log` | `apache_common` (100 %) | 10 | 10 | 0 | Absence de Referer et User-Agent (`user_agent_analysis.available = False`), 1 taille manquante (`HEAD /health` → `-`), moyenne calculée sur 9 valeurs. |
| `nginx_access.log` | `nginx_combined` (100 %) | 10 | 10 | 0 | Extraction du champ étendu `request_time` (`rt=...`), HTTP/2.0, codes 200/201/400/404/500/502. |
| `custom_pipe.log` | `custom_delimited` (`\|`) | 7 (dont 1 en-tête) | 6 | 0 | En-tête détecté automatiquement et exclu des enregistrements de requêtes. |
| `mixed_errors_anomalies.log` | `apache_combined` | 22 | 17 | 5 | 1 doublon exact, 1 ligne corrompue, 1 ligne vide, 1 date invalide (`99/Inv/2026`), 1 statut invalide (`999`), 1 taille manquante (`-`), alerte rafale 5xx + client 4xx (11 requêtes). |
| `empty.log` | Rejeté à l'import | 0 | — | — | Retourne HTTP 400 avec message explicite en français. |
