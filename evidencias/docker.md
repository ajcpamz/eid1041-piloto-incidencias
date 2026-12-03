# Evidencia de Docker

Fecha: 02-12-2026 19:10 | Docker 29.9.2

## 1. Construcción y tamaño de la imagen

```
docker build -f docker/Dockerfile.inicial -t piloto-incidencias:inicial .
docker build -t piloto-incidencias:1.0.0 .

REPOSITORY           TAG       SIZE
piloto-incidencias   1.0.0     528MB
piloto-incidencias   inicial   2.04GB
```

Capas de la imagen optimizada:

```
0B	CMD ["uvicorn" "piloto.api:app" "--app-dir" …
0B	HEALTHCHECK {Test:[CMD-SHELL python -c "impo…
0B	EXPOSE [8080/tcp]
0B	USER servicio
0B	ENV PATH=/app/.venv/bin:/usr/local/bin:/usr/…
12.3kB	RUN /bin/sh -c mkdir -p /app/registros && ch…
28.7kB	COPY modelo ./modelo # buildkit
53.2kB	COPY src ./src # buildkit
269MB	COPY /app/.venv /app/.venv # buildkit
8.19kB	WORKDIR /app
69.6kB	RUN /bin/sh -c useradd --create-home --uid 1…
0B	CMD ["python3"]
```

## 2. Ejecución

```
docker run -d --name piloto -p 8080:8080 piloto-incidencias:1.0.0

NAMES     IMAGE                      STATUS                        PORTS
piloto    piloto-incidencias:1.0.0   Up About a minute (healthy)   0.0.0.0:8080->8080/tcp, [::]:8080->8080/tcp

$ docker exec piloto whoami
servicio
```

El estado `healthy` lo da el HEALTHCHECK del Dockerfile, que consulta `/salud` cada 30 segundos. El proceso corre con el usuario `servicio`, no con root.

## 3. Pruebas contra el contenedor

Resultado completo en `pruebas_docker.md` (16 de 16 casos cumplen).

Registro del contenedor durante las pruebas (`docker logs piloto`):

```
INFO:     Started server process [1]
INFO:     Waiting for application startup.
2026-12-02 19:08:39,283 INFO piloto: Modelo 1.0.0 cargado, umbral 0.40, sha256 0c5737cf1b36
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
INFO:     172.17.0.1:49704 - "GET /salud HTTP/1.1" 200 OK
INFO:     172.17.0.1:49718 - "GET /salud HTTP/1.1" 200 OK
INFO:     172.17.0.1:49730 - "POST /predecir HTTP/1.1" 200 OK
INFO:     172.17.0.1:49734 - "POST /predecir HTTP/1.1" 200 OK
INFO:     172.17.0.1:49742 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
2026-12-02 19:08:40,291 WARNING piloto: 422 en /predecir: [('provincia', 'missing')]
2026-12-02 19:08:40,295 WARNING piloto: 422 en /predecir: [('unidades', 'missing'), ('prioridad', 'missing')]
INFO:     172.17.0.1:49750 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
INFO:     172.17.0.1:49762 - "POST /predecir HTTP/1.1" 200 OK
INFO:     172.17.0.1:49778 - "POST /predecir HTTP/1.1" 200 OK
INFO:     172.17.0.1:49786 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
2026-12-02 19:08:40,319 WARNING piloto: 422 en /predecir: [('prioridad', 'literal_error')]
2026-12-02 19:08:40,337 WARNING piloto: 422 en /predecir: [('unidades', 'int_parsing')]
INFO:     172.17.0.1:49798 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
INFO:     172.17.0.1:49804 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
2026-12-02 19:08:40,353 WARNING piloto: 422 en /predecir: [('fecha_despacho', 'date_from_datetime_parsing')]
2026-12-02 19:08:40,358 WARNING piloto: 422 en /predecir: [('descuento_pct', 'less_than_equal')]
INFO:     172.17.0.1:49820 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
2026-12-02 19:08:40,384 WARNING piloto: 422 en /predecir: [('dias_comprometidos', 'less_than_equal')]
INFO:     172.17.0.1:49826 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
INFO:     172.17.0.1:49840 - "POST /predecir HTTP/1.1" 200 OK
INFO:     172.17.0.1:49842 - "POST /predecir HTTP/1.1" 200 OK
2026-12-02 19:08:40,413 WARNING piloto: 422 en /predecir: [('dias_entrega', 'extra_forbidden')]
INFO:     172.17.0.1:49852 - "POST /predecir HTTP/1.1" 422 Unprocessable Entity
INFO:     172.17.0.1:49862 - "POST /predecir/lote HTTP/1.1" 200 OK
INFO:     127.0.0.1:34442 - "GET /salud HTTP/1.1" 200 OK
INFO:     172.17.0.1:58150 - "GET /docs HTTP/1.1" 200 OK
INFO:     127.0.0.1:34064 - "GET /salud HTTP/1.1" 200 OK
INFO:     172.17.0.1:45992 - "GET /openapi.json HTTP/1.1" 200 OK
```

Registros que deja el servicio dentro del contenedor:

```
$ docker exec piloto wc -l /app/registros/predicciones.jsonl /app/registros/fallos.jsonl
   9 /app/registros/fallos.jsonl
  10 /app/registros/predicciones.jsonl
  19 total
$ docker exec piloto tail -n 1 /app/registros/predicciones.jsonl
{"fecha_hora": "2026-12-02 19:09:44.071738-05:00", "id_seudonimo": "2a1b63839f07", "entradas": {"fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10.0, "prioridad": "Urgente", "distancia_km": 440.0, "dias_comprometidos": 1}, "probabilidad": 0.9088, "umbral": 0.4, "version_modelo": "1.0.0", "estado": "puntuado", "recomendacion": "alto", "alertas": [], "decision": null, "usuario": null}
```

## 4. Servicio no disponible dentro de Docker

Se arranca el mismo contenedor apuntando a una carpeta de modelo que no existe:

```
docker run -d --name piloto-sin-modelo -e MODELO_DIR=/app/no-existe -p 8081:8080 piloto-incidencias:1.0.0

GET /salud -> 503 {"estado": "no_disponible", "detalle": "El modelo no está disponible; use el respaldo manual (control C-07).", "causa": "FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'"}
POST /predecir -> 503 {"estado": "no_disponible", "detalle": "El modelo no está disponible; use el respaldo manual (control C-07).", "causa": "FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'"}

$ docker logs piloto-sin-modelo
2026-12-02 19:09:57,713 ERROR piloto: Modelo no disponible: FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'
2026-12-02 19:10:01,604 ERROR piloto: 503 en /salud: FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'
INFO:     172.17.0.1:36332 - "GET /salud HTTP/1.1" 503 Service Unavailable
2026-12-02 19:10:01,612 ERROR piloto: 503 en /predecir: FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'
INFO:     172.17.0.1:36334 - "POST /predecir HTTP/1.1" 503 Service Unavailable

$ docker exec piloto-sin-modelo cat /app/registros/fallos.jsonl
{"fecha_hora": "2026-12-02 19:09:57.713582-05:00", "tipo": "modelo_no_disponible", "detalle": "FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'"}
{"fecha_hora": "2026-12-02 19:10:01.604329-05:00", "tipo": "servicio_no_disponible", "ruta": "/salud", "detalle": "FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'"}
{"fecha_hora": "2026-12-02 19:10:01.612515-05:00", "tipo": "servicio_no_disponible", "ruta": "/predecir", "detalle": "FileNotFoundError: [Errno 2] No such file or directory: '/app/no-existe/metadatos.json'"}
```

El servicio no se cae: responde 503 con la causa, deja de predecir y registra el fallo. La prueba automática `test_modelo_alterado_da_503` cubre además el caso de un archivo de modelo modificado (huella SHA-256 distinta).
