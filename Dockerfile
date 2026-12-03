# Imagen optimizada del servicio de predicción (EID1041, semana 11; versión 1.1 con controles de la semana 12)
# La imagen no lleva secretos: la clave del seudónimo y las claves de API se montan en /run/secretos (K-10).
# Etapa 1: resolver dependencias con uv a partir del uv.lock (solo producción, sin pytest ni requests)
FROM python:3.12-slim AS construccion
COPY --from=ghcr.io/astral-sh/uv:0.12.23 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
# Se quitan las carpetas de pruebas internas de las librerías (unos 100 MB que el servicio nunca usa)
RUN uv sync --frozen --no-dev --no-install-project --no-cache \
 && find .venv -type d -name tests -prune -exec rm -rf {} + \
 && find .venv -type f \( -name "*.pyx" -o -name "*.pxd" -o -name "*.c" -o -name "*.h" \) -delete

# Etapa 2: solo el entorno virtual, el código y el modelo; usuario sin privilegios
FROM python:3.12-slim
RUN useradd --create-home --uid 1000 servicio
WORKDIR /app
COPY --from=construccion /app/.venv /app/.venv
COPY src ./src
COPY modelo ./modelo
RUN mkdir -p /app/registros && chown servicio /app/registros
# Los registros viven en un volumen: sobreviven a recrear el contenedor (K-07)
VOLUME ["/app/registros"]
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 TZ=America/Panama     SEUDONIMO_CLAVE_ARCHIVO=/run/secretos/seudonimo.key CLAVES_API_ARCHIVO=/run/secretos/claves_api.json
USER servicio
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/salud')"
CMD ["uvicorn", "piloto.api:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8080"]
