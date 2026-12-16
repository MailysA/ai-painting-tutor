#!/usr/bin/env bash
# Start the inference service on the Pod (after setup.sh). Listens on port 8000.
# Usage: INVERSE_PAINTING_API_KEY=... nohup bash /workspace/service/start.sh > /workspace/service.log 2>&1 &
set -euo pipefail
: "${INVERSE_PAINTING_API_KEY:?set INVERSE_PAINTING_API_KEY}"
export HF_HOME=/workspace/hf_cache TORCH_HOME=/workspace/torch_cache
export INVERSE_PAINTING_REPO=/workspace/inverse_painting JOBS_DIR=/workspace/jobs
cd /workspace/service
exec /workspace/venv/bin/python server.py
