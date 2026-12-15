# syntax=docker/dockerfile:1
# Image de l'agent de réclamation, pour Cloud Run.
#   construite par le pipeline Cloud Build (cloudbuild.yaml), étiquetée par le commit.

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS build

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /srv
COPY pyproject.toml uv.lock ./
COPY agent/pyproject.toml agent/pyproject.toml
RUN uv sync --frozen --no-dev --package agent-reclamation --no-install-workspace
COPY agent/src agent/src
RUN uv sync --frozen --no-dev --package agent-reclamation --no-editable

FROM python:3.12-slim-bookworm

RUN useradd --create-home --uid 1000 app
WORKDIR /srv
COPY --from=build /srv/.venv /srv/.venv

# Commit du code, inscrit par le pipeline : la version de l'agent (avec le modèle).
ARG AGENT_COMMIT=local
ENV PATH="/srv/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    AGENT_COMMIT=$AGENT_COMMIT

USER app
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn agent_reclamation.serveur:app --host 0.0.0.0 --port ${PORT:-8080}"]
