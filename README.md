# Log Analyzer

Plateforme d'importation, de nettoyage, d'exploration et d'analyse statistique des journaux serveur HTTP (*HTTP access logs*).

## Fonctionnalités principales

- **Importation sécurisée et détection de format** : Apache Common (CLF), Apache Combined, Nginx Access Logs (Common, Combined et étendu `rt=`) et formats personnalisés (délimiteur configurable ou expression régulière à groupes nommés avec protection anti-ReDoS).
- **Nettoyage et contrôle qualité** : isolation des lignes malformées, validation des horodatages UTC et des codes HTTP (`100–599`), préservation des tailles absentes sans zéros artificiels, déduplication des lignes identiques et pseudonymisation irréversible des adresses IP (`HMAC-SHA256`).
- **Indicateurs et visualisations** : indicateurs généraux, distribution des codes de statut (2xx–5xx), analyse des ressources/URLs, chronologie adaptative (minute/heure/jour), pics, périodes creuses, carte thermique jour/heure, détection d'anomalies et analyse des User-Agents avec rappels méthodologiques.
- **Interprétations dynamiques** : synthèse factuelle adaptée aux données du fichier importé, distinguant observations, hypothèses et limites des journaux HTTP.
- **Interface multi-pages (thèmes clair et sombre)** : filtres globaux synchronisés, explorateur de logs paginé/triable/recherchable, exports **CSV** filtré et rapport **PDF** multi-pages.

## Structure du projet

```text
weblog-analyzer/
├── backend/                 # API Flask + moteur d'analyse
│   ├── app/
│   │   ├── config.py
│   │   ├── routes/          # health_routes, upload_routes, analysis_routes, export_routes
│   │   ├── services/        # format_detector, log_parser, data_validator, data_cleaner,
│   │   │                    # stats_calculator, traffic_analyzer, status_analyzer,
│   │   │                    # resource_analyzer, user_agent_analyzer, interpretation_engine,
│   │   │                    # visualization_service, report_generator, storage_service, upload_service
│   │   └── utils/           # anonymizer.py
│   ├── instance/            # Stockage temporaire (uploads sous rétention 24h, processed, reports)
│   ├── tests/               # Suite pytest
│   ├── requirements.txt
│   └── run.py
├── frontend/                # Interface React
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── i18n/fr.js
│   │   ├── pages/
│   │   └── services/api.js
│   └── package.json
└── sample_logs/             # Jeux de logs d'exemple
```

## Installation et exécution

### 1. Backend

Dans `backend/` :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Le backend écoute par défaut sur `http://127.0.0.1:5000`.

### 2. Frontend

Dans `frontend/` :

```powershell
npm install
npm run dev
```

Ouvrez ensuite `http://127.0.0.1:5173`.

## Tests et build

- **Tests backend (`pytest`)** :
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Build de production frontend** :
  ```powershell
  cd frontend
  npm run build
  ```
