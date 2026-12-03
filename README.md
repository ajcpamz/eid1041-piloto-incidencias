# Piloto de predicción de incidencias de entrega

Comercializadora Istmeña, S. A. | EID1041 Gestión de Grandes Volúmenes de Datos, grupo BD-6-1 | Semanas 11 y 12 y proyecto final
Elaborado por: Abel Castillo

Este repositorio convierte el modelo de la semana 9 en un servicio. El servicio recibe los datos de un despacho planificado,
valida su estructura contra el contrato de datos, calcula la probabilidad de incidencia de entrega y devuelve una
recomendación para la jefatura de logística. No es un modelo nuevo: es la misma regresión logística (C = 0.03, con día
de la semana) y el mismo umbral 0.40 que se eligieron por costo en la semana 9 y que el plan de la semana 10 fijó como
línea base.

## Versión 1.2: correcciones de la auditoría del proyecto final

La auditoría adversarial del proyecto final atacó la versión 1.1 con 13 escenarios y 5 fallaron. La versión 1.2
(etiqueta `v1.2`) corrige esos cinco y un problema de reproducibilidad:

| Hallazgo en la 1.1 | Corrección en la 1.2 | Prueba |
|---|---|---|
| Un solo despacho malo en el lote rechazaba la lista entera del día | Cada despacho se valida por separado: los malos salen `rechazado` con su motivo y los demás se puntúan. Si los rechazados pasan de 10 %, se rechaza el lote (posible cambio de esquema, K-16) | `test_un_despacho_malo_no_bloquea_el_lote`, `test_cambio_de_esquema_rechaza_el_lote` |
| Distancias en millas pasaban sin aviso de conjunto | Resumen del lote con avisos: distancia mediana fuera de 75 % a 133 % de la histórica, más de 20 % de provincias desconocidas o más de 10 % de distancias nulas. Con los dos primeros, `publicar_lista` es falso | `test_distancia_en_millas_da_aviso_de_lote`, `test_codigos_de_provincia_dan_aviso_de_lote` |
| El recall podía caer a cero sin que nadie se enterara | `scripts/monitoreo.py`: integridad de registros, tasa de marcados, rechazos, decisiones registradas y recall sobre incidencias cerradas; termina con código 2 si hay alertas | `test_monitoreo_alerta_caida_de_recall`, `test_monitoreo_alerta_registro_alterado` |
| La regla de respaldo existía solo en el papel | `scripts/respaldo_manual.py` arma la lista del día sin el servicio (más de 200 km, o urgente al interior) | `test_respaldo_manual_reproduce_la_regla` |
| Reentrenar cambiaba la huella del modelo aunque los coeficientes fueran idénticos (la versión del servicio iba dentro del archivo) | `train.py` usa su propia `VERSION_MODELO`; reentrenar da otra vez `0c5737cf…` | `test_modelo_guarda_su_propia_version` |
| En Windows, `localhost` tardaba unos 2 s por solicitud (prueba IPv6 primero) | Instrucciones y cliente usan `127.0.0.1` | Bitácora de reproducción |

`/predecir/lote` ahora devuelve `{"resumen": {...}, "resultados": [...]}` en lugar de una lista.

### Cambio de umbral

El umbral 0.40 está dentro del archivo del modelo y de `metadatos.json`, y la huella de ambos se verifica al arrancar. Un
cambio solo lo aprueba la jefatura de logística, entre 0.30 y 0.50, con el análisis de costo en validación; fuera de ese
rango decide la gerencia general (expediente de la semana 12). Debe quedar: la solicitud con el análisis, la revisión de
otra persona, el acta de aprobación, el cambio de `UMBRAL` y `VERSION_MODELO` en `train.py`, el modelo reentrenado con su
nueva huella y una etiqueta nueva en git. Si alguien cambia el archivo sin ese proceso, la huella no coincide y el
servicio responde 503.

## Versión 1.1: controles de la semana 12

El expediente de gobernanza de la semana 12 recomendó **GO CONDICIONADO** y puso seis condiciones antes de operar.
Al revisar la versión 1.0 se encontró que la API respondía sin pedir credenciales, que los registros se perdían al
recrear el contenedor y que el seudónimo (SHA-256 simple de un código `OP-` de 4 a 6 dígitos) se revertía en 0.04 s.
La versión 1.1 cierra en el código las condiciones técnicas:

| Condición | Qué se implementó | Cómo se prueba |
|---|---|---|
| C1 Clave de API por rol, solo red interna | Cabecera `X-API-Key`; el servicio guarda solo la huella SHA-256 de cada clave; sin clave válida responde 401. `compose.yaml` publica el puerto solo en `127.0.0.1` | `test_sin_clave_responde_401`; casos C1 en `evidencias/pruebas_docker_v11.md` |
| C2 Registros persistentes con cadena de huellas | Cada línea lleva la huella de la anterior; volumen Docker con nombre; `/auditoria/registros` y `scripts/copiar_registros.py` verifican la cadena y hacen la copia diaria con manifiesto encadenado | `test_registros_encadenados_y_alteracion_detectada`; `evidencias/controles_v11.md` (contenedor recreado sin pérdida) |
| C3 Seudónimo con HMAC y clave fuera del código | HMAC-SHA-256 con una clave de 64 caracteres en `secretos/` (fuera de git y de la imagen); sin la clave el servicio no arranca | `test_seudonimo_no_se_revierte_sin_la_clave`: el mismo ataque ya no revierte ningún código |
| C4 Decisión humana obligatoria | Cada respuesta trae `id_prediccion` y `requiere_decision`; `POST /decisiones` exige decisión y motivo, una sola vez por caso; formulario en `/formulario`; `/auditoria/reconstruir/{id}` arma el caso completo | `test_flujo_de_decision_completo` |
| C6 Matriz de accesos | Roles `despacho`, `jefatura` y `auditoria` (tabla abajo); cada intento, permitido o no, queda en `registros/accesos.jsonl` | `test_matriz_de_accesos` (14 combinaciones) |
| C5 Base legal y plazos de retención | No es código: depende de Asesoría legal. Sigue pendiente | — |

Lo que el código no puede cerrar solo: la política de no automatizar firmada (C4), la aprobación formal de la matriz y la
política de uso de la lista firmada por los usuarios (C6), el proxy con TLS de TI (C1) y el almacenamiento de solo agregar
para las copias (C2). Esas piezas son documentos o infraestructura de la empresa.

### Matriz de accesos

| Ruta | despacho | jefatura | auditoria | sin clave |
|---|---|---|---|---|
| `GET /`, `GET /salud`, `GET /formulario` | sí | sí | sí | sí |
| `POST /predecir`, `POST /predecir/lote` | sí | sí | no (403) | 401 |
| `POST /decisiones` | no (403) | sí | no (403) | 401 |
| `GET /decisiones/pendientes` | no (403) | sí | sí | 401 |
| `GET /modelo` | no (403) | no (403) | sí | 401 |
| `GET /auditoria/registros`, `GET /auditoria/reconstruir/{id}` | no (403) | no (403) | sí | 401 |

El despachador no ve el registro de decisiones y auditoría no puntúa ni decide (K-03, K-25). `/salud` queda pública
porque la usa el healthcheck del contenedor y no muestra datos de despachos.

## Qué hace el servicio

```
Despacho planificado ──> Contrato de datos (Pydantic) ──> Reglas de alerta ──> Pipeline + modelo ──> Recomendación
                              │ rechazo 422                    │ provincia sin historia                │
                              └──> registros/fallos.jsonl      └──> revisión manual                    └──> registros/predicciones.jsonl
```

| Respuesta | Cuándo | Recomendación |
|---|---|---|
| `puntuado`, riesgo `alto` | Probabilidad de 0.40 o más | Se sugiere intervenir; `requiere_decision: true` y la jefatura registra su decisión (K-17) |
| `puntuado`, riesgo `bajo` | Probabilidad menor que 0.40 | Despachar según lo planificado |
| `puntuado_con_alertas` | Datos posibles pero fuera de lo conocido | Se puntúa y se listan las alertas |
| `revision_manual` | Provincia fuera de las 8 con historia | No se puntúa (C-05); también requiere decisión |
| HTTP 422 | El despacho no cumple el contrato | Rechazo con el campo y el motivo |
| HTTP 401 / 403 | Sin clave válida / el rol no tiene ese permiso | Ninguna; el intento queda en `accesos.jsonl` |
| HTTP 503 | Falta el modelo, su huella no coincide o falta la clave del seudónimo | Usar el respaldo manual (C-07) |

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
│   ├── modelo.py                   Carga con verificación de huella, reglas de alerta, predicción y decisiones
│   ├── acceso.py                   Claves de API y matriz de accesos (v1.1)
│   ├── registros.py                Registros de solo agregar con cadena de huellas (v1.1)
│   ├── formulario.html             Formulario de decisión de la jefatura (v1.1)
│   └── api.py                      Servicio FastAPI
├── scripts/
│   ├── train.py                    Entrena desde el CSV original y guarda el modelo
│   ├── predict.py                  Predicción por línea de comandos, sin levantar la API
│   ├── probar_api.py               Cliente con requests que corre las pruebas obligatorias y guarda la evidencia
│   ├── crear_claves.py             Genera los secretos en secretos/ (v1.1)
│   ├── copiar_registros.py         Copia diaria verificada de los registros (v1.1)
│   ├── monitoreo.py                Indicadores y alertas del piloto (v1.2)
│   └── respaldo_manual.py          Lista de respaldo sin el servicio (v1.2)
├── tests/                          67 pruebas automáticas con pytest (test_api.py, test_controles.py y test_v12.py)
├── notebooks/03_Analisis_Modelos.ipynb   Notebook experimental de la semana 9 (origen de los scripts)
├── evidencias/                     Resultados de las pruebas y capturas de Swagger UI
├── Dockerfile                      Imagen optimizada (la que se usa)
├── compose.yaml                    Despliegue interno: puerto solo local, volumen de registros, secretos de solo lectura
├── docker/Dockerfile.inicial       Primera versión sin optimizar, para comparar
├── fly.toml                        Configuración para Fly.io de la semana 11 (no autorizada en el piloto)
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

**2. Secretos (una sola vez)**

```bash
uv run python scripts/crear_claves.py     # usuarios de demostración, uno por rol
uv run python scripts/crear_claves.py --usuario jl.gomez:jefatura --usuario d.rios:despacho   # usuarios reales
```

Crea `secretos/seudonimo.key`, `secretos/claves_api.json` (solo huellas, es lo que lee el servicio) y
`secretos/claves_para_entregar.json` (las claves en claro, para entregarlas y borrar el archivo). La carpeta no entra a
git ni a la imagen. Si `seudonimo.key` ya existe no se reemplaza, para no perder la relación con los registros.

**3. Servicio local**

```bash
uv run uvicorn piloto.api:app --app-dir src --port 8000
```

Swagger UI en http://127.0.0.1:8000/docs (botón **Authorize** para poner la clave). Puntos de acceso:

| Método | Ruta | Uso |
|---|---|---|
| GET | `/salud` | Estado del servicio, versión, umbral y huella del modelo (503 si no está disponible) |
| GET | `/modelo` | Metadatos: métricas de prueba, dominio, versiones (solo auditoría) |
| POST | `/predecir` | Un despacho |
| POST | `/predecir/lote` | Lista diaria, hasta 500 despachos |
| POST | `/decisiones` | Decisión de la jefatura sobre un caso: `intervenir` o `despachar_como_planificado`, con motivo |
| GET | `/decisiones/pendientes` | Casos de riesgo alto o en revisión sin decisión, y el porcentaje con decisión (meta 100 %) |
| GET | `/auditoria/registros` | Verificación de la cadena de huellas de los cuatro registros |
| GET | `/auditoria/reconstruir/{id}` | Caso completo: entradas, probabilidad, versión, umbral, decisión, motivo y usuarios |
| GET | `/formulario` | Página para que la jefatura vea pendientes y registre decisiones |

Ejemplo:

```bash
curl -X POST http://127.0.0.1:8000/predecir -H "X-API-Key: <clave>" -H "Content-Type: application/json" -d '{"id_despacho":"OP-0301","fecha_despacho":"2026-12-03","provincia":"Chiriquí","producto":"Arroz","unidades":95,"descuento_pct":10,"prioridad":"Urgente","distancia_km":440,"dias_comprometidos":1}'
```

**4. Pruebas**

```bash
uv run pytest                                                    # 67 pruebas automáticas
uv run python scripts/probar_api.py --url http://127.0.0.1:8000 --etiqueta local
```

**5. Docker**

```bash
docker compose up -d --build
uv run python scripts/probar_api.py --url http://127.0.0.1:8080 --etiqueta docker_v12
```

`compose.yaml` publica el puerto solo en `127.0.0.1`, monta `secretos/` de solo lectura, guarda los registros en el
volumen `piloto-registros` y corre el contenedor con sistema de archivos de solo lectura y sin escalar privilegios.

**6. Copia diaria de los registros**

```bash
docker cp piloto-incidencias:/app/registros ./registros_exportados
uv run python scripts/copiar_registros.py --origen registros_exportados --destino respaldo_registros
```

Si alguna cadena está rota no copia nada y termina con error, para que se atienda el incidente primero.

**7. Monitoreo y respaldo**

```bash
uv run python scripts/monitoreo.py --registros registros_exportados --resultados cerrados.csv --desde 2026-12-01
uv run python scripts/respaldo_manual.py lote_del_dia.json --salida lista_respaldo.csv   # si el servicio no responde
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
- **Registro de predicciones (C-10).** Cada predicción se agrega a `registros/predicciones.jsonl` con su `id_prediccion`,
  el identificador seudonimizado con HMAC, las entradas, la probabilidad, el umbral, la versión, la recomendación y el
  usuario que la pidió.
- **Registro de decisiones (K-17).** `registros/decisiones.jsonl` guarda la decisión, el motivo, quién decidió y qué
  sugería el modelo. Una decisión no se edita: la segunda responde 409.
- **Registro de accesos (K-12).** `registros/accesos.jsonl` guarda cada intento: usuario, rol, ruta, resultado y origen.
  Nunca guarda la clave.
- **Cadena de huellas (K-07).** Las cuatro bitácoras son de solo agregar y cada línea lleva la huella de la anterior; si
  alguien borra o cambia una línea, `/auditoria/registros` dice en qué línea se rompe.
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
| `evidencias/pruebas_docker_v11.md` | Versión 1.1: las 16 pruebas anteriores más 11 de los controles, contra el contenedor |
| `evidencias/controles_v11.md` | Versión 1.1: persistencia al recrear el contenedor, copia diaria y ataque al seudónimo |
| `evidencias/pytest_v11.txt` | Salida de las 58 pruebas automáticas de la versión 1.1 |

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

Publicación en Fly.io: no realizada en la semana 11. Desde la semana 12 tampoco está autorizada: el memorando declara
NO-GO publicar el servicio fuera de la red interna durante el piloto, así que `fly.toml` queda solo como referencia.

## Limitaciones

Son las mismas del modelo de la semana 9: 297 operaciones y 45 en prueba, cuatro meses de historia, provincias sin datos
(Darién, Herrera, comarcas) y costos didácticos. Con umbral 0.40 el modelo detectó las 8 incidencias de prueba, pero
marca 26 de 45 despachos (58 %); por eso la intervención la decide una persona. El servicio no corrige esas limitaciones;
las hace visibles con alertas y registros para que el piloto mida la efectividad real.

Límites de los controles de la versión 1.1:
- Las claves de API son un paso intermedio. En la empresa lo correcto es el directorio de usuarios de TI con inicio de
  sesión único; las claves sirven para el piloto porque son pocas personas.
- La cadena de huellas detecta cambios, pero no los impide: quien controle el equipo puede reescribir el archivo entero
  con huellas nuevas. Por eso la copia diaria va a un almacenamiento de solo agregar fuera del equipo, y el manifiesto
  permite comparar.
- `pendientes` se calcula sobre todo el historial de registros, no solo sobre el día.
- El formulario no tiene inicio de sesión propio: usa la misma clave de API, escrita en la página y no guardada.
