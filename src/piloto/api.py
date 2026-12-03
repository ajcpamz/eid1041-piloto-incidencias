"""Servicio FastAPI del piloto: recibe despachos, valida el contrato, predice el riesgo y recomienda.

Versión 1.1: controles de la semana 12 (clave de API por rol, seudónimo con HMAC, registros encadenados,
decisión humana obligatoria y matriz de accesos).

Ejecutar:  uv run uvicorn piloto.api:app --app-dir src --port 8000
Documentación interactiva (Swagger UI): http://localhost:8000/docs   Formulario de decisión: /formulario
Secretos (fuera del código, ver README): CLAVES_API_ARCHIVO y SEUDONIMO_CLAVE o SEUDONIMO_CLAVE_ARCHIVO.
"""
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import ValidationError

from . import __version__
from .acceso import MATRIZ, Claves, Usuario
from .contrato import RECHAZO_MAX_LOTE, Decision, Despacho, Lote, Respuesta, RespuestaLote
from .modelo import ZONA, DecisionInvalida, ModeloNoDisponible, ServicioModelo
from .registros import verificar

RAIZ = Path(__file__).resolve().parents[2]
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("piloto")

MENSAJES = {
    "missing": "Campo obligatorio ausente",
    "extra_forbidden": "Campo no permitido por el contrato de datos (no puede entrar al modelo)",
    "int_parsing": "Debe ser un número entero",
    "int_from_float": "Debe ser un número entero, sin decimales",
    "int_type": "Debe ser un número entero",
    "float_parsing": "Debe ser un número",
    "float_type": "Debe ser un número",
    "string_type": "Debe ser texto",
    "date_from_datetime_parsing": "Fecha inválida, use AAAA-MM-DD",
    "date_parsing": "Fecha inválida, use AAAA-MM-DD",
    "date_type": "Fecha inválida, use AAAA-MM-DD",
    "literal_error": "Valor fuera de la lista cerrada",
    "greater_than_equal": "Valor por debajo del mínimo permitido",
    "greater_than": "Valor por debajo del mínimo permitido",
    "less_than_equal": "Valor por encima del máximo permitido",
    "string_pattern_mismatch": "Formato inválido (se espera OP- y números)",
    "string_too_short": "Texto demasiado corto",
    "string_too_long": "Texto demasiado largo",
    "too_short": "La lista no puede ir vacía",
    "too_long": "La lista supera el máximo de 500 despachos",
    "json_invalid": "El cuerpo no es un JSON válido",
    "value_error": "Valor inválido",
}
CABECERA = APIKeyHeader(name="X-API-Key", auto_error=False, description="Clave de API personal (control K-01)")


def formatear(errores: list[dict], prefijo: str = "") -> list[dict]:
    return [{"campo": prefijo + ".".join(str(p) for p in e["loc"] if p != "body"),
             "error": MENSAJES.get(e["type"], e["msg"]), "tipo": e["type"],
             "valor_recibido": e.get("input") if e["type"] not in ("missing", "value_error") else None}
            for e in errores]


def leer_clave_seudonimo() -> str | None:
    if os.getenv("SEUDONIMO_CLAVE"):
        return os.environ["SEUDONIMO_CLAVE"]
    ruta = Path(os.getenv("SEUDONIMO_CLAVE_ARCHIVO", RAIZ / "secretos" / "seudonimo.key"))
    return ruta.read_text(encoding="utf-8").strip() if ruta.exists() else None


def crear_app(dir_modelo: Path | None = None, dir_registros: Path | None = None,
              archivo_claves: Path | None = None, clave_seudonimo: str | None = None) -> FastAPI:
    servicio = ServicioModelo(
        dir_modelo or Path(os.getenv("MODELO_DIR", RAIZ / "modelo")),
        dir_registros or Path(os.getenv("REGISTROS_DIR", RAIZ / "registros")),
        clave_seudonimo if clave_seudonimo is not None else leer_clave_seudonimo())
    claves = Claves.desde_archivo(archivo_claves or Path(os.getenv("CLAVES_API_ARCHIVO",
                                                                    RAIZ / "secretos" / "claves_api.json")))

    @asynccontextmanager
    async def ciclo(app: FastAPI):
        servicio.cargar()
        if not len(claves):
            log.error("No hay claves de API configuradas: todas las rutas protegidas responderán 401")
        yield

    app = FastAPI(
        title="Piloto de incidencias de entrega",
        description="Comercializadora Istmeña, S. A. Predice la probabilidad de que un despacho tenga una incidencia "
                    "de entrega y recomienda si intervenirlo antes de salir. Modelo de la semana 9 (regresión logística, "
                    "umbral 0.40). Versión 1.1 con los controles de gobernanza de la semana 12: cada llamada lleva una "
                    "clave de API personal en la cabecera X-API-Key (botón Authorize) y ningún caso marcado se "
                    "interviene sin la decisión registrada de la jefatura. EID1041.",
        version=__version__, lifespan=ciclo)
    app.state.servicio = servicio
    app.state.claves = claves

    def requiere(permiso: str):
        roles = MATRIZ[permiso]

        def verificar_acceso(request: Request, clave: str | None = Depends(CABECERA)) -> Usuario:
            usuario = claves.identificar(clave)
            base = {"fecha_hora": datetime.now(ZONA), "ruta": request.url.path, "metodo": request.method,
                    "permiso": permiso, "usuario": usuario.usuario if usuario else None,
                    "rol": usuario.rol if usuario else None,
                    "origen": request.client.host if request.client else None}
            if usuario is None:
                servicio.accesos.agregar({**base, "resultado": "sin_clave_valida"})
                log.warning("401 en %s desde %s", request.url.path, base["origen"])
                raise HTTPException(401, detail="Falta la clave de API o no es válida (cabecera X-API-Key)",
                                    headers={"WWW-Authenticate": "APIKey"})
            if usuario.rol not in roles:
                servicio.accesos.agregar({**base, "resultado": "denegado"})
                log.warning("403 en %s para %s (%s)", request.url.path, usuario.usuario, usuario.rol)
                raise HTTPException(403, detail=f"El rol '{usuario.rol}' no tiene el permiso '{permiso}' "
                                                "según la matriz de accesos")
            servicio.accesos.agregar({**base, "resultado": "permitido"})
            return usuario
        return verificar_acceso

    def no_disponible(ruta: str, detalle: str) -> JSONResponse:
        servicio.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "servicio_no_disponible", "ruta": ruta,
                                 "detalle": detalle})
        log.error("503 en %s: %s", ruta, detalle)
        return JSONResponse(status_code=503, content={
            "estado": "no_disponible", "detalle": "El modelo no está disponible; use el respaldo manual (control C-07).",
            "causa": detalle})

    @app.exception_handler(RequestValidationError)
    async def rechazo(request: Request, exc: RequestValidationError):
        errores = formatear(exc.errors())
        servicio.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "rechazo_validacion",
                                 "ruta": request.url.path, "errores": errores})
        log.warning("422 en %s: %s", request.url.path, [(e["campo"], e["tipo"]) for e in errores])
        return JSONResponse(status_code=422, content={"estado": "rechazado", "errores": errores})

    @app.get("/", tags=["servicio"])
    def inicio():
        return {"servicio": "Piloto de incidencias de entrega", "version": __version__, "documentacion": "/docs",
                "formulario_de_decision": "/formulario"}

    @app.get("/salud", tags=["servicio"])
    def salud():
        """Pública para el healthcheck del contenedor; no muestra datos de despachos."""
        if not servicio.disponible:
            return no_disponible("/salud", servicio.error or "Modelo no cargado")
        return {"estado": "ok", "version": __version__, "version_modelo": servicio.meta["version_modelo"],
                "umbral": servicio.umbral, "sha256": servicio.meta["sha256"][:12]}

    @app.get("/modelo", tags=["auditoría"])
    def modelo(_: Usuario = Depends(requiere("ver_modelo"))):
        if not servicio.disponible:
            return no_disponible("/modelo", servicio.error or "Modelo no cargado")
        m = servicio.meta
        return {k: m[k] for k in ["version_modelo", "modelo", "umbral", "sha256", "entrenado_con", "prueba",
                                  "variables_entrada", "dominio", "versiones"]}

    @app.post("/predecir", response_model=Respuesta, tags=["predicción"],
              responses={401: {"description": "Sin clave válida"}, 403: {"description": "Rol sin permiso"},
                         422: {"description": "Rechazo por contrato de datos"},
                         503: {"description": "Modelo no disponible"}})
    def predecir(despacho: Despacho, u: Usuario = Depends(requiere("predecir"))):
        try:
            return servicio.evaluar([despacho], u.usuario)[0]
        except ModeloNoDisponible as e:
            return no_disponible("/predecir", str(e))

    @app.post("/predecir/lote", response_model=RespuestaLote, tags=["predicción"],
              responses={422: {"description": "Más de 10 % de despachos rechazados: no se publica la lista"}})
    def predecir_lote(lote: Lote, u: Usuario = Depends(requiere("predecir"))):
        """Lista diaria de despachos (hasta 500): una respuesta por despacho, en el mismo orden, y un resumen.

        Cada despacho se valida por separado: los que no cumplen el contrato salen con estado `rechazado` y los
        demás se puntúan. Si los rechazados pasan de 10 %, se rechaza el lote entero (posible cambio de esquema)."""
        validos, rechazos = [], {}
        for i, crudo in enumerate(lote.despachos):
            try:
                validos.append((i, Despacho.model_validate(crudo)))
            except ValidationError as e:
                rechazos[i] = formatear(e.errors(), f"despachos.{i}.")
        n = len(lote.despachos)
        if rechazos:
            todos = [x for errs in rechazos.values() for x in errs]
            servicio.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "rechazo_validacion",
                                     "ruta": "/predecir/lote", "despachos": n, "rechazados": len(rechazos),
                                     "errores": todos})
            log.warning("Lote: %d de %d despachos rechazados", len(rechazos), n)
            if len(rechazos) / n > RECHAZO_MAX_LOTE:
                servicio.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "lote_rechazado",
                                         "despachos": n, "rechazados": len(rechazos)})
                return JSONResponse(status_code=422, content={
                    "estado": "lote_rechazado",
                    "detalle": f"{len(rechazos)} de {n} despachos no cumplen el contrato (más de "
                               f"{RECHAZO_MAX_LOTE:.0%}): posible cambio de esquema en el origen. No se publica la lista "
                               "(K-16); avisar al ingeniero de datos.",
                    "errores": todos})
        try:
            evaluados = servicio.evaluar([d for _, d in validos], u.usuario) if validos else []
        except ModeloNoDisponible as e:
            return no_disponible("/predecir/lote", str(e))
        avisos, publicar = servicio.avisos_lote([d for _, d in validos], evaluados)
        por_indice = dict(zip([i for i, _ in validos], evaluados))
        ahora = datetime.now(ZONA)
        resultados = []
        for i, crudo in enumerate(lote.despachos):
            if i in por_indice:
                resultados.append(por_indice[i])
            else:
                idd = crudo.get("id_despacho") if isinstance(crudo.get("id_despacho"), str) else None
                resultados.append(Respuesta(
                    id_prediccion=None, id_despacho=idd, estado="rechazado", prediccion=None,
                    recomendacion="No cumple el contrato de datos: revisar a mano y corregir en el origen.",
                    requiere_decision=False, alertas=[], errores=rechazos[i],
                    version_modelo=servicio.meta["version_modelo"], fecha_hora=ahora))
        resumen = {"recibidos": n, "puntuados": sum(r.prediccion is not None for r in evaluados),
                   "revision_manual": sum(r.estado == "revision_manual" for r in evaluados),
                   "rechazados": len(rechazos),
                   "riesgo_alto": sum(bool(r.prediccion and r.prediccion.riesgo == "alto") for r in evaluados),
                   "avisos": avisos, "publicar_lista": publicar}
        return {"resumen": resumen, "resultados": resultados}

    @app.post("/decisiones", status_code=201, tags=["decisión humana"],
              responses={404: {"description": "No existe la predicción"}, 409: {"description": "Ya decidido"}})
    def decidir(entrada: Decision, u: Usuario = Depends(requiere("decidir"))):
        """Registra la decisión de la jefatura sobre un caso (K-17). Una sola decisión por caso; no se edita."""
        try:
            fila = servicio.decidir(entrada, u.usuario)
        except DecisionInvalida as e:
            return JSONResponse(status_code=e.codigo, content={"estado": "rechazado", "detalle": e.detalle})
        except ModeloNoDisponible as e:
            return no_disponible("/decisiones", str(e))
        return {"estado": "registrada", "id_prediccion": fila["id_prediccion"], "decision": fila["decision"],
                "decidido_por": fila["decidido_por"], "fecha_hora": fila["fecha_hora"]}

    @app.get("/decisiones/pendientes", tags=["decisión humana"])
    def pendientes(_: Usuario = Depends(requiere("ver_pendientes"))):
        """Casos de riesgo alto o en revisión manual que todavía no tienen decisión registrada."""
        return servicio.pendientes()

    @app.get("/auditoria/registros", tags=["auditoría"])
    def auditoria_registros(_: Usuario = Depends(requiere("auditar"))):
        """Verifica la cadena de huellas de cada registro (K-07): si alguien borró o cambió una línea, lo señala."""
        archivos = [servicio.predicciones, servicio.decisiones, servicio.fallos, servicio.accesos]
        resultado = [verificar(r.ruta) for r in archivos]
        return {"integros": all(r["integro"] for r in resultado), "archivos": resultado}

    @app.get("/auditoria/reconstruir/{id_prediccion}", tags=["auditoría"])
    def auditoria_reconstruir(id_prediccion: str, _: Usuario = Depends(requiere("auditar"))):
        """Reconstruye un caso: entradas, probabilidad, versión, umbral, decisión, motivo y quién decidió (K-08)."""
        caso = servicio.reconstruir(id_prediccion)
        if caso is None:
            return JSONResponse(status_code=404, content={"estado": "no_encontrado", "id_prediccion": id_prediccion})
        return caso

    @app.get("/formulario", response_class=HTMLResponse, include_in_schema=False)
    def formulario():
        return (Path(__file__).parent / "formulario.html").read_text(encoding="utf-8")

    return app


app = crear_app()
