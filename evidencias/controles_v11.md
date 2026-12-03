# Evidencia de los controles de la versión 1.1

Fecha: 3-12-2026 | Contenedor `piloto-incidencias:1.1` levantado con `docker compose up -d --build`, estado `healthy`,
puerto publicado solo en `127.0.0.1:8080`.

## 1. Pruebas contra el contenedor

`uv run python scripts/probar_api.py --url http://localhost:8080 --etiqueta docker_v11`: **27 de 27 casos cumplen**
(16 de la semana 11 más 11 de los controles). Detalle en `pruebas_docker_v11.md`.

## 2. Los registros sobreviven a recrear el contenedor (C2, K-07)

En la semana 12 se comprobó que en la versión 1.0 los registros se perdían con `docker rm`. Ahora se consultó
`GET /auditoria/registros` con la clave de auditoría, se ejecutó `docker compose down` y `docker compose up -d --force-recreate`,
y se volvió a consultar:

| Archivo | Líneas antes | Líneas después | Cadena |
|---|---|---|---|
| predicciones.jsonl | 9 | 9 | íntegra, misma última huella `87c4f737232d` |
| decisiones.jsonl | 1 | 1 | íntegra, misma última huella `bd8fa3eb2583` |
| fallos.jsonl | 9 | 9 | íntegra, misma última huella `df857408ea25` |
| accesos.jsonl | 27 | 28 | íntegra (la línea 28 es la consulta de auditoría posterior al reinicio) |

## 3. Copia diaria verificada

Se exportaron los registros con `docker cp` y se corrió `scripts/copiar_registros.py`: verificó las cuatro cadenas,
copió los archivos a una carpeta con fecha y agregó una línea encadenada al manifiesto.

```
accesos.jsonl            28 líneas  sha256 17d3f7a7e19f
decisiones.jsonl          1 líneas  sha256 b9b4eb2b5a3a
fallos.jsonl              9 líneas  sha256 9d55e81bd4d4
predicciones.jsonl        9 líneas  sha256 d379fedac4b1
Copia en respaldo_v11/2026-12-03_123205; manifiesto encadenado, huella 1b82d556209a
```

La alteración de una línea (cambiar una probabilidad) y el borrado de una línea los detecta
`test_registros_encadenados_y_alteracion_detectada`, que indica la línea donde se rompe la cadena.

## 4. El seudónimo ya no se revierte (C3, K-09)

En la semana 12 el seudónimo de la versión 1.0 (SHA-256 simple, 12 caracteres) se revirtió en 0.04 s probando todos
los códigos `OP-0000` a `OP-9999`. Se repitió el ataque, ampliado, contra el `predicciones.jsonl` real del contenedor:

```
seudónimos distintos: 2; códigos OP probados: 1 110 000; revertidos: 0; 1.3 s
```

Con HMAC-SHA-256 el atacante necesita la clave de `secretos/seudonimo.key`, que no está en el código, ni en git, ni en
la imagen. Sin esa clave el servicio responde 503 y no registra nada (`test_sin_clave_de_seudonimo_el_servicio_no_arranca`).

## 5. Matriz de accesos (C1, C6)

`test_matriz_de_accesos` prueba las 14 combinaciones de rol y ruta de la tabla del README. Cada intento queda en
`accesos.jsonl` con usuario, rol, ruta, resultado (`permitido`, `denegado`, `sin_clave_valida`) y origen; la clave nunca
se escribe. Un cliente sin clave recibe 401 antes de la validación, así que no aprende el contrato de datos.
