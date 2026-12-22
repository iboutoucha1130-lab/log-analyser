# Architecture technique — WebLog Analyzer

## 1. Principes directeurs

- **Séparation stricte Frontend / Backend** :
  - Le frontend **React + Vite** gère uniquement la présentation, la navigation multi-pages, l'interactivité, les filtres et le rendu des graphiques (Recharts).
  - Le backend **Python + Flask** assure la réception sécurisée des fichiers, la détection de format, le parsing, le nettoyage, les calculs statistiques (Pandas/NumPy), les interprétations dynamiques et l'exportation (CSV/PDF).
- **Fiabilité analytique** :
  - Aucune donnée n'est inventée ni extrapolée au-delà du contenu réel des journaux serveur HTTP.
  - Les champs absents restent marqués comme absents (`null` / non disponibles).
  - Les adresses IP clientes sont anonymisées avant affichage ou export.
- **Interface 100 % en français** :
  - Tous les libellés UI, messages d'erreur, interprétations et rapports sont centralisés en français, avec une couche `i18n` extensible pour d'éventuelles traductions ultérieures.

## 2. Architecture cible des modules backend

| Module | Responsabilité |
| --- | --- |
| `app/config.py` | Configuration générale, limites de taille, extensions autorisées, politique de rétention |
| `app/routes/health_routes.py` | Vérification de santé du serveur API |
| `app/routes/upload_routes.py` | Réception des fichiers, validation, aperçu et détection de format (Phase 2–3) |
| `app/routes/analysis_routes.py` | Lancement d'analyse, requêtes filtrées, exploration de logs (Phase 6–12) |
| `app/routes/export_routes.py` | Export CSV des logs filtrés et génération du rapport PDF (Phase 12) |
| `app/services/upload_service.py` | Gestion sécurisée du stockage temporaire et politique de rétention (Phase 2) |
| `app/services/format_detector.py` | Détection automatique du format de log et calcul de confiance (Phase 3) |
| `app/services/log_parser.py` | Parsing Apache CLF, Apache Combined, Nginx et formats personnalisés (Phase 4) |
| `app/services/data_cleaner.py` | Nettoyage, normalisation des dates/types, déduplication justifiée (Phase 5) |
| `app/services/data_validator.py` | Validation des champs obligatoires et comptage des motifs de rejet (Phase 5) |
| `app/services/stats_calculator.py` | Indicateurs généraux obligatoires et formules explicites (Phase 6) |
| `app/services/traffic_analyzer.py` | Analyse temporelle, pics, creux et matrice jour/heure (Phase 6) |
| `app/services/status_analyzer.py` | Distribution des codes HTTP 2xx/3xx/4xx/5xx et évolution temporelle (Phase 6) |
| `app/services/resource_analyzer.py` | Analyse des URL, volumes transférés et ressources en erreur (Phase 6) |
| `app/services/user_agent_analyzer.py` | Extraction navigateurs, OS, bots avec limites de classification (Phase 6) |
| `app/services/interpretation_engine.py` | Génération dynamique d'interprétations factuelles en français (Phase 7) |
| `app/services/visualization_service.py` | Préparation des jeux de données structurés pour Recharts (Phase 8) |
| `app/services/report_generator.py` | Génération du rapport analytique PDF et des exports CSV (Phase 12) |
| `app/utils/anonymizer.py` | Anonymisation cryptographique irréversible des adresses IP (Phase 5) |

## 3. Architecture cible du frontend React

- `src/i18n/fr.js` : Dictionnaire complet des textes français.
- `src/services/api.js` : Client Axios configuré vers `/api` (proxy Vite en développement).
- `src/context/` : Gestion du thème (sombre par défaut + bascule clair) et de l'état de l'analyse active + filtres globaux.
- `src/pages/` : 10 pages dédiées (Accueil, Importation, Vue d'ensemble, Trafic, Codes HTTP, Ressources, User-Agents, Explorateur de logs, Qualité des données, Interprétations et rapports).
