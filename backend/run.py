"""Point d'entrée de développement pour le serveur Flask WebLog Analyzer."""

import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    host = os.environ.get("WEBLOG_HOST", "127.0.0.1")
    port = int(os.environ.get("WEBLOG_PORT", "5000"))
    debug = os.environ.get("WEBLOG_DEBUG", "true").lower() == "true"
    app.run(host=host, port=port, debug=debug)
