#!/bin/bash
# Runs the whole app in one container: the API stays inside (127.0.0.1), only the site is reachable.
set -euo pipefail

# The time the server takes to start is paid too: frontend/server.py counts it.
STARTED_AT="$(date +%s)"
export STARTED_AT

# A new key at each start, known only inside this container.
API_ACCESS_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export API_ACCESS_TOKEN API_URL="http://127.0.0.1:8000"

# Google sign-in settings, mounted from Secret Manager.
if [ -f "${LOGIN_FILE:-/secrets/login.toml}" ]; then
  mkdir -p "$HOME/.streamlit"
  (umask 077 && cat "${LOGIN_FILE:-/secrets/login.toml}" > "$HOME/.streamlit/secrets.toml")
fi

uvicorn backend.main:app --host 127.0.0.1 --port 8000 &
api=$!
until python -c 'import httpx; httpx.get("http://127.0.0.1:8000/health", timeout=2)' 2>/dev/null; do
  kill -0 "$api" 2>/dev/null || { echo "The API did not start." >&2; exit 1; }
  sleep 0.3
done
streamlit run frontend/server.py --server.address 0.0.0.0 --server.port "${PORT:-8080}" --server.headless true &

# If either one stops, stop everything: the host then starts a new container.
trap 'kill $(jobs -p) 2>/dev/null' TERM INT EXIT
wait -n
exit 1
