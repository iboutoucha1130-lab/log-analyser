Log Analyzer

Plateforme web d'importation, de nettoyage, d'exploration et d'analyse statistique de journaux serveur HTTP (HTTP access logs). L'application permet de transformer des fichiers de logs bruts (Apache, Nginx ou formats personnalisés) en indicateurs exploitables, tout en garantissant la traçabilité du nettoyage et l'anonymisation irréversible des adresses IP.

Aperçu de l'interface

1. Vue d'ensemble

Synthèse des indicateurs clés (requêtes analysées, taux de succès 2xx, erreurs 4xx/5xx, volume transféré, taux de conservation), interprétation analytique automatique, évolution temporelle et répartition des codes de statut HTTP.

2. Qualité des données et nettoyage

Suivi détaillé du prétraitement : nombre de lignes lues et conservées, doublons exacts écartés, motifs de rejet explicites, valeurs manquantes par champ et opérations d'anonymisation cryptographique (HMAC-SHA256).

3. Explorateur de logs anonymisés

Table interactive paginée, triable et filtrable présentant les requêtes valides avec pseudonymisation des clients, recherche plein texte et export direct en CSV.

4. Synthèse analytique et exports

Documentation transparente des définitions et formules mathématiques de chaque indicateur, contexte du jeu de données, export CSV filtré et génération de rapport PDF multi-pages.

Fonctionnalités principales

Importation sécurisée et détection automatique de format

Formats standards pris en charge : Apache Common (CLF), Apache Combined, Nginx Access Logs (Common, Combined et étendu avec rt=).

Formats personnalisés : délimiteur configurable ou expression régulière à groupes nommés avec protection anti-ReDoS.

Contrôle de l'encodage, limite de taille configurable (50 Mo par défaut) et mise à disposition de jeux de logs d'exemple intégrés.

Nettoyage, validation et confidentialité

Isolation des lignes malformées avec conservation du motif exact de rejet.

Normalisation des horodatages en UTC (ISO-8601) et validation des codes de statut HTTP (100–599).

Préservation des tailles absentes (-) sans injection de zéros artificiels pour ne pas biaiser les moyennes.

Déduplication justifiée des lignes strictement identiques.

Pseudonymisation irréversible des adresses IP via HMAC-SHA256 avant stockage analytique, affichage ou export.

Analyse statistique et visualisations

Distribution des classes HTTP (2xx, 3xx, 4xx, 5xx) et suivi chronologique des erreurs.

Analyse temporelle adaptative (minute, heure, jour), détection des pics de charge, des périodes creuses et des anomalies.

Analyse des ressources/URLs les plus demandées, des méthodes HTTP et de la distribution des tailles de réponse.

Classification des User-Agents (navigateurs, robots, outils automatisés) assortie d'un avertissement méthodologique sur la falsification possible des en-têtes.

Restitution et exports

Filtres globaux synchronisés sur l'ensemble des pages de l'interface.

Thèmes clair et sombre.

Export CSV des données filtrées et génération de rapport PDF multi-pages.

Architecture et stack technique

Backend : Python, Flask, Flask-CORS, Pandas, NumPy, Matplotlib, ReportLab, Pytest.

Frontend : React, Vite, Tailwind CSS.

Sécurité et confidentialité : Pseudonymisation HMAC-SHA256, validation stricte des entrées, rétention temporaire des fichiers importés (24 h).

log-analyser/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── routes/          # health_routes, upload_routes, analysis_routes, export_routes
│   │   ├── services/        # format_detector, log_parser, data_validator, data_cleaner,
│   │   │                    # stats_calculator, traffic_analyzer, status_analyzer,
│   │   │                    # resource_analyzer, user_agent_analyzer, interpretation_engine,
│   │   │                    # visualization_service, report_generator, storage_service, upload_service
│   │   └── utils/           # anonymizer.py
│   ├── instance/            # Stockage temporaire (uploads, processed, reports)
│   ├── tests/               # Suite de tests unitaires et d'intégration (pytest)
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── i18n/fr.js
│   │   ├── pages/
│   │   └── services/api.js
│   └── package.json
├── sample_logs/             # Jeux de logs d'exemple intégrés
├── screenshots/             # Captures d'écran de l'interface
└── README.md


Jeu de données de démonstration

Les captures d'écran présentées ci-dessus ont été réalisées sur un échantillon extrait de journaux serveur Nginx au format Combined :

Fichier utilisé : sample_access.log (46,7 Mo, respectant la limite d'importation de 50 Mo).

Archive source initiale : 266 Mo compressés (archive.zip, non versionnée dans ce dépôt).

Volume analysé : 157 071 lignes lues, 156 294 requêtes valides conservées (taux de conservation de 99,51 %), 775 doublons exacts et 2 lignes invalides écartés.

Période et volume : 4,7 heures d'activité observée pour un volume total transféré de 2,19 Go.

Installation et exécution en local

Prérequis

Python 3.11+ (recommandé : Python 3.12 pour une compatibilité directe avec l'ensemble des versions figées dans requirements.txt).

Node.js 18+ et npm.

1. Backend (Flask)

Ouvrir un premier terminal PowerShell à la racine du projet :

python -m venv .venv
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\python.exe run.py


Le serveur API écoute par défaut sur http://127.0.0.1:5000.

2. Frontend (React / Vite)

Ouvrir un second terminal PowerShell :

cd frontend
npm install
npm run dev


L'interface est ensuite accessible à l'adresse http://127.0.0.1:5173.

Tests et build de production

Exécuter la suite de tests backend (pytest) :

cd backend
..\.venv\Scripts\python.exe -m pytest -v


Générer le build de production frontend :

cd frontend
npm run build


Limites méthodologiques

Adresses IP anonymisées : la pseudonymisation garantit la confidentialité tout en préservant l'unicité des clients sur une session d'analyse, mais ne permet pas la géolocalisation IP.

En-têtes User-Agent : ce champ est fourni librement par le client HTTP et peut être modifié ou imité ; la distinction entre navigateur et robot reflète une signature probable et non une certification absolue.

Données d'accès serveur uniquement : l'analyse se limite aux requêtes reçues par le serveur HTTP et n'inclut pas le comportement côté navigateur (temps de rendu DOM, clics sans requête réseau, événements JavaScript).

Auteur

Ismail Boutoucha

Email : i.boutoucha1130@uca.ac.ma

GitHub : iboutoucha1130-lab/log-analyser
