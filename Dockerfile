FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ORIGINSPARK_HOST=0.0.0.0 \
    ORIGINSPARK_PORT=8765 \
    ORIGINSPARK_MCP_PATH=/mcp

WORKDIR /app

RUN groupadd --system originspark && useradd --system --gid originspark --create-home originspark

COPY pyproject.toml README.md LICENSE plugin.json mcp_config.json server.json ./
COPY config ./config
COPY skills ./skills
COPY assets ./assets
COPY brand-source ./brand-source
COPY integrations ./integrations
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir . && \
    chown -R originspark:originspark /app

USER originspark

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request, sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=3).status == 200 else 1)"

ENTRYPOINT ["originspark-mcp"]
CMD ["serve", "--transport", "streamable-http", "--host", "0.0.0.0", "--port", "8765"]
