# Piloto de predicción de incidencias de entrega

Comercializadora Istmeña, S. A. | EID1041 Gestión de Grandes Volúmenes de Datos, grupo BD-6-1 | Taller de la semana 11
Elaborado por: Abel Castillo

Este repositorio convierte el modelo de la semana 9 en un servicio. El servicio recibe los datos de un despacho planificado,
valida su estructura contra el contrato de datos, calcula la probabilidad de incidencia de entrega y devuelve una
recomendación para la jefatura de logística. No es un modelo nuevo: es la misma regresión logística (C = 0.03, con día
de la semana) y el mismo umbral 0.40 que se eligieron por costo en la semana 9 y que el plan de la semana 10 fijó como
línea base.

## Qué hace el servicio

```
Despacho planificado ──> Contrato de datos (Pydantic) ──> Reglas de alerta ──> Pipeline + modelo ──> Recomendación
                              │ rechazo 422                    │ provincia sin historia                │
                              └──> registros/fallos.jsonl      └──> revisión manual                    └──> registros/predicciones.jsonl
```

| Respuesta | Cuándo | Recomendación |
|---|---|---|
| `puntuado`, riesgo `alto` | Probabilidad de 0.40 o más | Intervenir antes de despachar; decide la jefatura de logística (C-15) |
| `puntuado`, riesgo `bajo` | Probabilidad menor que 0.40 | Despachar según lo planificado |
| `puntuado_con_alertas` | Datos posibles pero fuera de lo conocido | Se puntúa y se listan las alertas |
| `revision_manual` | Provincia fuera de las 8 con historia | No se puntúa (C-05) |
| HTTP 422 | El despacho no cumple el contrato | Rechazo con el campo y el motivo |
| HTTP 503 | Falta el modelo o su huella no coincide | Usar el respaldo manual (C-07) |

## Estructura

```
├── datos/
│   ├── Datos_Empresariales.csv     Base de datos de la empresa (original, sin cambios)
│   └── Datos_Limpios.csv           Resultado de la limpieza L1-L8 de la semana 9
├── modelo/
│   ├── modelo_incidencias.bin      Pipeline entrenado (pickle): preparación + codificación + regresión logística
│   ├── metadatos.json              Huella SHA-256, umbral, métricas de prueba, dominio de categorías, versiones
│   └── bitacora_limpieza.csv       Pasos L1 a L8 aplicados al entrenar
├── src/piloto/
│   ├── limpieza.py                 Limpieza L1-L8 (de la celda 27 del notebook)
│   ├── preparacion.py              Variables derivadas y pipeline (de la celda 62 del notebook)
│   ├── contrato.py                 Contrato de datos con Pydantic
│   ├── modelo.py                   Carga con verificación de huella, reglas de alerta y registro de predicciones
│   └── api.py                      Servicio FastAPI
├── scripts/
│   ├── train.py                    Entrena desde el CSV original y guarda el modelo
│   ├── predict.py                  Predicción por línea de comandos, sin levantar la API
│   └── probar_api.py               Cliente con requests que corre las pruebas obligatorias y guarda la evidencia
├── tests/test_api.py               28 pruebas automáticas con pytest
├── notebooks/03_Analisis_Modelos.ipynb   Notebook experimental de la semana 9 (origen de los scripts)
├── evidencias/                     Resultados de las pruebas y capturas de Swagger UI
├── Dockerfile                      Imagen optimizada (la que se usa)
├── docker/Dockerfile.inicial       Primera versión sin optimizar, para comparar
├── fly.toml                        Configuración para Fly.io
├── pyproject.toml, uv.lock, .python-version   Entorno reproducible con uv
```

## Cómo ejecutar

Requisitos: [uv](https://docs.astral.sh/uv/) y, para el contenedor, Docker. uv instala Python 3.12 si no está.

**1. Entorno y modelo**

```bash
uv sync                               # crea .venv con las versiones exactas de uv.lock
uv run python scripts/train.py        # opcional: vuelve a entrenar y comprueba las cifras de la semana 9
```

`train.py` lee el CSV original, aplica la limpieza, comprueba que el resultado es idéntico a `Datos_Limpios.csv`,
repite la búsqueda de hiperparámetros y se detiene si la matriz de prueba con umbral 0.40 no es VP 8, FP 18, FN 0, VN 19.

**2. Servicio local**

```bash
uv run uvicorn piloto.api:app --app-dir src --port 8000
```

Swagger UI en http://localhost:8000/docs. Puntos de acceso:

| Método | Ruta | Uso |
|---|---|---|
| GET | `/salud` | Estado del servicio, versión, umbral y huella del modelo (503 si no está disponible) |
| GET | `/modelo` | Metadatos: métricas de prueba, dominio, versiones |
| POST | `/predecir` | Un despacho |
| POST | `/predecir/lote` | Lista diaria, hasta 500 despachos |

Ejemplo:

```bash
curl -X POST http://localhost:8000/predecir -H "Content-Type: application/json" -d '{"id_despacho":"OP-0301","fecha_despacho":"2026-12-03","provincia":"Chiriquí","producto":"Arroz","unidades":95,"descuento_pct":10,"prioridad":"Urgente","distancia_km":440,"dias_comprometidos":1}'
```

**3. Pruebas**

```bash
uv run pytest                                                    # 28 pruebas automáticas
uv run python scripts/probar_api.py --url http://localhost:8000 --etiqueta local
```

**4. Docker**

```bash
docker build -t piloto-incidencias:1.0.0 .
docker run -d --name piloto -p 8080:8080 piloto-incidencias:1.0.0
uv run python scripts/probar_api.py --url http://localhost:8080 --etiqueta docker
```

**5. Fly.io**

```bash
fly auth login
fly launch --no-deploy --copy-config     # usa fly.toml
fly deploy
```

## Contrato de datos

Las 8 variables de entrada son las mismas de la semana 9. Las reglas salen de los controles C-04, C-05 y C-06 del plan
de la semana 10.

| Campo | Tipo | Obligatorio | Rechazo (422) | Alerta (se puntúa) |
|---|---|---|---|---|
| `id_despacho` | texto `OP-0000` | No | Formato distinto | |
| `fecha_despacho` | fecha AAAA-MM-DD | Sí | Formato inválido | |
| `provincia` | texto | Sí | | Fuera de las 8 con historia: no se puntúa, va a revisión manual |
| `producto` | texto | Sí | | Fuera de los 6 con historia: se puntúa sin efecto de producto |
| `unidades` | entero | Sí | Menor que 1 o con decimales | Más de 200: se trata como faltante y se imputa (L6) |
| `descuento_pct` | número o nulo | Sí (puede ir nulo) | Fuera de 0 a 100 | Nulo: se imputa con la mediana |
| `prioridad` | `Estándar` o `Urgente` | Sí | Otro valor | |
| `distancia_km` | número o nulo | Sí (puede ir nulo) | 0 o negativa | Nula o más de 700: se imputa con la mediana de la provincia; fuera del rango histórico de la provincia: aviso de verificar destino |
| `dias_comprometidos` | entero | Sí | Fuera de 1 a 4 | |
| cualquier otro campo | | | Se rechaza, incluidos `dias_entrega` e `incidencia` (fuga, C-06) | |

Las categorías se normalizan antes de validar (regla L3): `" chiriqui "` se convierte en `Chiriquí` y `urgente` en `Urgente`.

## Trazabilidad

- **Huella del modelo (C-07).** Al arrancar, el servicio calcula el SHA-256 de `modelo_incidencias.bin` y lo compara con
  `metadatos.json`. Si no coincide o falta el archivo, no predice y responde 503.
- **Registro de predicciones (C-10).** Cada predicción se agrega a `registros/predicciones.jsonl` con el identificador
  seudonimizado, las entradas, la probabilidad, el umbral, la versión y la recomendación. Los campos `decision` y `usuario`
  quedan vacíos para que los complete el formulario de la jefatura (semana 12).
- **Registro de fallos.** Rechazos de validación y caídas del modelo van a `registros/fallos.jsonl`; las caídas vistas
  desde el cliente, a `evidencias/fallos_cliente.log`.

## Evidencias

| Archivo | Contenido |
|---|---|
| `evidencias/pruebas_local.md` | Pruebas obligatorias con requests contra el servicio local |
| `evidencias/pruebas_docker.md` | Las mismas pruebas contra el contenedor |
| `evidencias/pytest.txt` | Salida de las 28 pruebas automáticas |
| `evidencias/train.txt` | Salida del entrenamiento con la comprobación de cifras |
| `evidencias/docker.md` | Construcción, tamaño de imagen antes y después, ejecución y registros del contenedor |
| `evidencias/capturas/` | Swagger UI: puntos de acceso, predicción válida y rechazo por contrato |

Resumen de las pruebas obligatorias (local y Docker dan el mismo resultado):

| Prueba obligatoria | Caso probado | Resultado |
|---|---|---|
| Registro válido | Urgente a Chiriquí en 1 día; estándar en Panamá en 2 días | 200: probabilidad 0.91 (intervenir) y riesgo bajo (despachar) |
| Campo obligatorio ausente | Sin provincia; sin unidades ni prioridad | 422 con cada campo faltante |
| Categoría desconocida | Provincia Darién; producto Azúcar; prioridad Express | Revisión manual; puntuado con alerta; 422 |
| Tipo de dato incorrecto | `unidades: "noventa"`; fecha `03/12/2026` | 422 |
| Servicio no disponible | Cliente contra un puerto sin servicio; contenedor sin modelo; modelo alterado | Error registrado en el cliente; 503 con la causa y registro en `fallos.jsonl` |
| Fuera de rango | Descuento 105 %; plazo 7 días; 1 250 unidades; 40 km a Chiriquí; llega `dias_entrega` | 422; 422; alerta e imputación; alerta de destino; 422 |
| Ejecución desde Docker | Las 16 pruebas contra el contenedor, que queda en estado `healthy` | 16 de 16 cumplen |

Además, `test_lote_reproduce_prueba_semana9` envía los 45 despachos de prueba al servicio y comprueba que marca los mismos
26 (8 incidencias reales y 18 falsas alarmas) que el notebook de la semana 9.

## Optimización de la imagen

| Versión | Cambios | Tamaño |
|---|---|---|
| `docker/Dockerfile.inicial` | Imagen `python:3.12` completa, instala también pytest y requests, deja uv dentro | 2.04 GB |
| `Dockerfile`, primer paso | Imagen `python:3.12-slim`, dos etapas (uv solo en la de construcción), `--no-dev`, `.dockerignore` | 659 MB |
| `Dockerfile`, final | Además borra las carpetas `tests` y los fuentes C/Cython de las librerías | 528 MB |

La imagen final pesa 74 % menos que la inicial. Al revisar las dependencias se ve que lo que queda es casi todo obligatorio:
scikit-learn necesita scipy y numpy, y el pipeline trabaja con pandas (`.venv` de 269 MB). Para bajar más habría que
exportar el modelo a otro formato (por ejemplo ONNX) y dejar de depender de pandas en el servicio. No vale la pena para
un piloto de 90 a 600 despachos al mes. También se agregó un usuario sin privilegios y un HEALTHCHECK sobre `/salud`.

## Despliegue

El servicio funciona en Docker local (puerto 8080), en estado `healthy`, y pasó las 16 pruebas (`evidencias/docker.md`
y `evidencias/pruebas_docker.md`). `fly.toml` deja lista la publicación en Fly.io: puerto interno 8080, chequeo sobre
`/salud`, 512 MB de memoria y apagado automático sin tráfico.

Publicación en Fly.io: no realizada en esta entrega. La fase 12 permite demostrar el funcionamiento local con Docker, que es lo que se documenta arriba.

## Limitaciones

Son las mismas del modelo de la semana 9: 297 operaciones y 45 en prueba, cuatro meses de historia, provincias sin datos
(Darién, Herrera, comarcas) y costos didácticos. Con umbral 0.40 el modelo detectó las 8 incidencias de prueba, pero
marca 26 de 45 despachos (58 %); por eso la intervención la decide una persona. El servicio no corrige esas limitaciones;
las hace visibles con alertas y registros para que el piloto mida la efectividad real.
