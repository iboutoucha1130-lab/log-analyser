# Log Analyzer

Plateforme web d'importation, de nettoyage, d'exploration et d'analyse statistique des journaux serveur HTTP (*HTTP access logs*). L'application associe une API REST Python (Flask) et une interface monopage React (Vite, Tailwind CSS) pour transformer des fichiers de logs bruts en indicateurs exploitables, visualisations interactives et rapports exportables.

## Table des matières

- [Stack technique](#stack-technique)
- [Fonctionnalités principales](#fonctionnalités-principales)
- [Aperçu de l'interface](#aperçu-de-linterface)
- [Architecture du dépôt](#architecture-du-dépôt)
- [Prérequis](#prérequis)
- [Installation et exécution](#installation-et-exécution)
- [Tests et build](#tests-et-build)
- [Jeux de données et étude de cas](#jeux-de-données-et-étude-de-cas)
- [Sécurité, méthodologie et limites](#sécurité-méthodologie-et-limites)
- [Auteur et licence](#auteur-et-licence)

## Stack technique

| Couche | Technologies et bibliothèques |
| --- | --- |
| Backend / API | Python, Flask 3.0.3, Flask-Cors 5.0.0, Werkzeug 3.1.3 |
| Traitement des données | pandas 2.2.3, numpy 1.26.4, python-dateutil 2.9.0.post0 |
| Visualisation et rapports | Matplotlib 3.9.3, ReportLab 4.2.5 |
| Frontend | React, Vite, Tailwind CSS, PostCSS |
| Tests backend | pytest 9.2.0 |
| Confidentialité | Pseudonymisation HMAC-SHA256 |

## Fonctionnalités principales

### Importation et détection de format
- Importation sécurisée de fichiers `.log`, `.txt`, `.csv` et `.access` (taille maximale : 50 Mo).
- Détection automatique de structure : Apache Common (CLF), Apache Combined, Nginx Access Logs (Common, Combined et format étendu `rt=`).
- Prise en charge de formats personnalisés via délimiteur configurable ou expression régulière à groupes nommés avec protection anti-ReDoS.
- Jeux de logs d'exemple intégrés pour tester rapidement les différents scénarios d'analyse.

### Nettoyage et contrôle qualité
- Validation syntaxique et structurelle de chaque ligne brute, avec isolation et traçabilité exacte des motifs de rejet.
- Normalisation temporelle des horodatages en UTC / ISO-8601 (plage valide : 1990–2100).
- Validation des codes de statut HTTP (`100–599`) et préservation des valeurs absentes ou invalides sans introduction de zéros artificiels.
- Déduplication stricte des lignes rigoureusement identiques afin d'éviter le double comptage lors de fusions ou d'exports de journaux.
- Pseudonymisation irréversible des adresses IP (`HMAC-SHA256`) avant stockage analytique, affichage ou export.

### Analyse statistique et visualisations
- Vue d'ensemble synthétique regroupant les indicateurs clés, un résumé analytique dynamique, l'évolution temporelle et la répartition des statuts HTTP.
- Analyse temporelle à granularité adaptative (minute, heure, jour), répartition horaire (`00h–23h`), profil hebdomadaire, pics de charge, intervalles calmes, carte thermique jour/heure et détection d'anomalies.
- Répartition détaillée des codes HTTP (`2xx–5xx`), taux d'erreurs client, serveur et cumulé, suivi temporel des erreurs.
- Analyse des ressources et URLs les plus demandées, des méthodes HTTP et de la distribution des tailles de réponse.
- Analyse des User-Agents déclarés (navigateurs, robots, outils HTTP, indéterminés, systèmes d'exploitation) assortie d'un rappel méthodologique.

### Exploration, interface et exports
- Interface multi-pages disponible en thèmes clair et sombre avec filtres globaux synchronisés.
- Explorateur de logs anonymisés paginé, triable, recherchable et doté d'une vue détaillée par enregistrement.
- Page de synthèse documentant le contexte du jeu de données, les formules de calcul des indicateurs et les limites d'interprétation.
- Export des données filtrées au format CSV et génération de rapports multi-pages au format PDF.

## Aperçu de l'interface

### 1. Vue d'ensemble
Synthèse générale du jeu analysé : volume de requêtes, taux de succès et d'erreur, bande passante transférée, ressources distinctes, synthèse analytique textuelle, évolution temporelle et distribution des codes HTTP.

![Vue d'ensemble](screenshots/01-vue-ensemble.png)

### 2. Qualité des données et nettoyage
Traçabilité complète du pipeline de préparation : lignes lues, enregistrements conservés, lignes invalides et doublons exacts écartés, détail des opérations de nettoyage, motifs de rejet et valeurs manquantes par champ.

![Qualité des données](screenshots/02-qualite-donnees.png)

### 3. Explorateur de logs anonymisés
Consultation interactive ligne par ligne avec identifiants clients pseudonymisés (`HMAC-SHA256`), recherche multicritère, tri par colonne, pagination, vue détaillée et export CSV.

![Explorateur de logs](screenshots/03-explorateur-logs.png)

### 4. Synthèse analytique et exports
Documentation du contexte d'analyse, définitions et formules mathématiques des indicateurs clés, graphiques récapitulatifs et accès direct aux exports CSV et PDF.

![Synthèse et exports](screenshots/04-synthese-exports.png)

## Architecture du dépôt

```text
log-analyser/
├── backend/                     # API Flask et moteur d'analyse Python
│   ├── app/
│   │   ├── config.py
│   │   ├── routes/              # health_routes, upload_routes, analysis_routes, export_routes
│   │   ├── services/            # format_detector, log_parser, data_validator, data_cleaner,
│   │   │                        # stats_calculator, traffic_analyzer, status_analyzer,
│   │   │                        # resource_analyzer, user_agent_analyzer, interpretation_engine,
│   │   │                        # visualization_service, report_generator, storage_service, upload_service
│   │   └── utils/               # anonymizer.py
│   ├── instance/                # Stockage temporaire local (uploads, processed, reports — ignoré par Git)
│   ├── tests/                   # Suite de tests pytest
│   ├── requirements.txt
│   └── run.py
├── docs/                        # Documentation complémentaire
├── frontend/                    # Interface React (Vite + Tailwind CSS)
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── i18n/fr.js
│   │   ├── pages/
│   │   └── services/api.js
│   ├── index.html
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   └── vite.config.js
├── sample_logs/                 # Jeux de logs d'exemple intégrés
├── screenshots/                 # Captures d'écran de référence pour le README
├── .gitignore
└── README.md
```

## Prérequis

- Python 3.11 à 3.13 recommandé (voir note ci-dessous pour Python 3.14 sous Windows).
- Node.js (version LTS) et `npm`.
- Git (pour cloner le dépôt).

## Installation et exécution

Cloner le dépôt :

```bash
git clone [https://github.com/iboutoucha1130-lab/log-analyser.git](https://github.com/iboutoucha1130-lab/log-analyser.git)
cd log-analyser
```

L'application nécessite deux terminaux actifs simultanément : un pour l'API backend et un pour le serveur de développement frontend.

### 1. Démarrer le backend (Flask)

Sous Windows (PowerShell) :

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Sous Linux / macOS :

```bash
cd backend
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python run.py
```

Le backend écoute par défaut sur `http://127.0.0.1:5000`.

> **Note de compatibilité (Windows / Python 3.14)** : certaines versions figées dans `requirements.txt` (`pandas==2.2.3`, `matplotlib==3.9.3`) peuvent ne pas disposer de roues précompilées pour Python 3.14, ce qui déclenche une tentative de compilation C/C++ via Meson et Visual Studio. Dans ce cas, installez des versions précompilées compatibles puis le reste des dépendances :
>
> ```powershell
> .\.venv\Scripts\python.exe -m pip install --upgrade pip
> .\.venv\Scripts\python.exe -m pip install --only-binary=:all: pandas matplotlib Flask==3.0.3 Flask-Cors==5.0.0 reportlab==4.2.5 pytest==9.2.0 Werkzeug==3.1.3
> ```

### 2. Démarrer le frontend (React / Vite)

Dans un second terminal, depuis la racine du dépôt :

```powershell
cd frontend
npm install
npm run dev
```

Ouvrir ensuite `http://127.0.0.1:5173` dans un navigateur. Le proxy Vite redirige les appels `/api/*` vers le backend sur le port `5000`.

## Tests et build

Exécuter la suite de tests backend (`pytest`) :

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Générer le build de production du frontend :

```powershell
cd frontend
npm run build
```

## Jeux de données et étude de cas

### Jeux d'exemple intégrés (`sample_logs/`)

| Fichier | Format et contenu | Usage recommandé |
| --- | --- | --- |
| `nginx_access.log` | Nginx étendu (trafic API, erreurs, temps de réponse) | Démonstration complète (trafic, statuts, latence) |
| `mixed_errors_anomalies.log` | Lignes malformées, doublons, pics et rafales `404`/`500` | Contrôle qualité, déduplication et détection d'anomalies |
| `apache_combined.log` | Apache Combined (navigateurs, robots, `200`/`301`/`404`/`500`) | Analyse des User-Agents et codes HTTP classiques |
| `apache_common.log` | Apache Common minimal à 7 champs (sans User-Agent ni Referer) | Test de compatibilité CLF |
| `custom_pipe.log` | Format personnalisé structuré avec séparateur `\|` | Validation du parseur personnalisé |

### Résultats de référence illustrés dans les captures (`sample_access.log`)

Les captures présentées ci-dessus ont été réalisées sur un extrait local au format **Nginx Access Log (Combined)** de **46,7 Mo** (`sample_access.log`, extrait d'une archive locale compressée `archive.zip` de 266 Mo). Ces fichiers volumineux sont exclus du dépôt via `.gitignore`.

| Indicateur | Valeur observée |
| --- | --- |
| Plage temporelle couverte | 4,7 heures (22 janvier 2019) |
| Lignes originales lues | 157 071 |
| Enregistrements valides conservés | 156 294 (99,51 %) |
| Lignes écartées | 777 (775 doublons exacts, 2 lignes invalides) |
| Réponses réussies (`2xx`) | 145 439 (93,05 %) |
| Redirections (`3xx`) | 5,38 % |
| Erreurs client (`4xx`) | 2 437 (1,56 %) |
| Erreurs serveur (`5xx`) | 13 (0,01 %) |
| Volume total transféré | 2,19 Go (moyenne : 14,69 Ko par réponse) |
| Ressources distinctes (URLs) | 56 174 |
| Débit moyen | 26 049 requêtes / heure |
| Pic horaire observé | 72 199 requêtes (`2019-01-22 04:00`, 2,77x la moyenne) |
| Intervalle actif le plus calme | 8 064 requêtes (`2019-01-22 00:00`) |
| User-Agents déclarés (sur 155 797 renseignés) | 111 626 navigateurs (71,65 %), 35 866 robots (23,02 %), 8 305 indéterminés (5,33 %) |
| Champs manquants notables | `referrer` : 50 760 ; `user_agent` : 497 ; `client_id` / `method` / `protocol` / `size` : 0 |

## Sécurité, méthodologie et limites

- **Protection de la vie privée** : toutes les adresses IP brutes sont pseudonymisées de façon irréversible via `HMAC-SHA256` avant tout stockage, affichage ou export. Le sel cryptographique (`backend/instance/.anon_salt`) et les données importées sont exclus du suivi Git.
- **Rétention temporaire** : les fichiers téléversés sont conservés localement dans `backend/instance/uploads/` avec une politique de rétention de 24 heures.
- **Protection contre les regex coûteuses** : la validation des expressions régulières personnalisées intègre des garde-fous anti-ReDoS.
- **Fiabilité des User-Agents** : l'en-tête `User-Agent` est librement déclaré par le client HTTP et peut être modifié ou usurpé ; la classification navigateur/robot décrit des signatures probables sans garantir l'identité réelle de l'émetteur.
- **Limites intrinsèques aux journaux HTTP** : les fichiers d'accès serveur ne fournissent ni identifiant de session applicative fiable ni mesure d'expérience côté client (rendu navigateur, temps de chargement perçu, trafic servi uniquement par un cache CDN).

## Auteur et licence

- **Auteur** : Ismail Boutoucha (`i.boutoucha1130@uca.ac.ma`)
- **Dépôt** : https://github.com/iboutoucha1130-lab/log-analyser
- **Licence** : aucune licence n'est encore définie pour ce dépôt.
