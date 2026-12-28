# syntax=docker/dockerfile:1
#
# The web chat, with the agent and the gateway that the agent starts for each question. Each has its
# own environment, as outside Docker. Built from the repository root, see compose.yml.

FROM python:3.13-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:0.9.24 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first: this layer is rebuilt only when the pins change.
COPY agent/pyproject.toml agent/uv.lock agent/
COPY gateway/pyproject.toml gateway/uv.lock gateway/
RUN uv sync --frozen --no-cache --project agent && uv sync --frozen --no-cache --project gateway

COPY agent/ agent/
COPY gateway/ gateway/

# The app needs no privileges. It has a home because uv keeps a small cache there.
RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin chat
USER chat

EXPOSE 8091

# Healthy when the app answers and can reach its database.
HEALTHCHECK --interval=15s --timeout=5s --start-period=15s --retries=3 \
  CMD ["agent/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8091/api/conversations', timeout=4)"]

CMD ["agent/.venv/bin/python", "-m", "agent.integrations.web"]
