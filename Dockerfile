# Dependabot tracks this version and digest in .github/dependabot.yml.
FROM python:3.15.3-slim-bookworm@sha256:703fe652e2a2e47adbeaad9e7513221004a80f013c7c2e01a5ddccf2854c43cc
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements.lock .
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir --require-hashes -r requirements.lock \
    && python -m pip uninstall -y pip \
    && useradd --create-home --uid 10001 app \
    && mkdir -p /app/data \
    && chown app:app /app/data
COPY backend backend
COPY frontend frontend
COPY knowledge knowledge
COPY prompts prompts
USER app
