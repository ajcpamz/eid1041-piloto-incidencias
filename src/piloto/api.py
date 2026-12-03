"""Servicio FastAPI del piloto: recibe despachos, valida el contrato, predice el riesgo y recomienda.

Ejecutar:  uv run uvicorn piloto.api:app --app-dir src --port 8000
Documentación interactiva (Swagger UI): http://localhost:8000/docs
"""
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import __version__
from .contrato import Despacho, Lote, Respuesta
from .modelo import ZONA, ModeloNoDisponible, ServicioModelo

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
}


def crear_app(dir_modelo: Path | None = None, dir_registros: Path | None = None) -> FastAPI:
    servicio = ServicioModelo(
        dir_modelo or Path(os.getenv("MODELO_DIR", RAIZ / "modelo")),
        dir_registros or Path(os.getenv("REGISTROS_DIR", RAIZ / "registros")))

    @asynccontextmanager
    async def ciclo(app: FastAPI):
        servicio.cargar()
        yield

    app = FastAPI(
        title="Piloto de incidencias de entrega",
        description="Comercializadora Istmeña, S. A. Predice la probabilidad de que un despacho tenga una incidencia "
                    "de entrega y recomienda si intervenirlo antes de salir. Modelo de la semana 9 (regresión logística, "
                    "umbral 0.40). EID1041, semana 11.",
        version=__version__, lifespan=ciclo)
    app.state.servicio = servicio

    def no_disponible(ruta: str, detalle: str) -> JSONResponse:
        servicio.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "servicio_no_disponible", "ruta": ruta,
                                 "detalle": detalle})
        log.error("503 en %s: %s", ruta, detalle)
        return JSONResponse(status_code=503, content={
            "estado": "no_disponible", "detalle": "El modelo no está disponible; use el respaldo manual (control C-07).",
            "causa": detalle})

    @app.exception_handler(RequestValidationError)
    async def rechazo(request: Request, exc: RequestValidationError):
        errores = [{"campo": ".".join(str(p) for p in e["loc"] if p != "body"),
                    "error": MENSAJES.get(e["type"], e["msg"]), "tipo": e["type"],
                    "valor_recibido": e.get("input") if e["type"] != "missing" else None}
                   for e in exc.errors()]
        servicio.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "rechazo_validacion",
                                 "ruta": request.url.path, "errores": errores})
        log.warning("422 en %s: %s", request.url.path, [(e["campo"], e["tipo"]) for e in errores])
        return JSONResponse(status_code=422, content={"estado": "rechazado", "errores": errores})

    @app.get("/", tags=["servicio"])
    def inicio():
        return {"servicio": "Piloto de incidencias de entrega", "version": __version__, "documentacion": "/docs"}

    @app.get("/salud", tags=["servicio"])
    def salud():
        if not servicio.disponible:
            return no_disponible("/salud", servicio.error or "Modelo no cargado")
        return {"estado": "ok", "version_modelo": servicio.meta["version_modelo"], "umbral": servicio.umbral,
                "sha256": servicio.meta["sha256"][:12]}

    @app.get("/modelo", tags=["servicio"])
    def modelo():
        if not servicio.disponible:
            return no_disponible("/modelo", servicio.error or "Modelo no cargado")
        m = servicio.meta
        return {k: m[k] for k in ["version_modelo", "modelo", "umbral", "sha256", "entrenado_con", "prueba",
                                  "variables_entrada", "dominio", "versiones"]}

    @app.post("/predecir", response_model=Respuesta, tags=["predicción"],
              responses={422: {"description": "Rechazo por contrato de datos"}, 503: {"description": "Modelo no disponible"}})
    def predecir(despacho: Despacho):
        try:
            return servicio.evaluar([despacho])[0]
        except ModeloNoDisponible as e:
            return no_disponible("/predecir", str(e))

    @app.post("/predecir/lote", response_model=list[Respuesta], tags=["predicción"])
    def predecir_lote(lote: Lote):
        """Lista diaria de despachos (hasta 500): una respuesta por despacho, en el mismo orden."""
        try:
            return servicio.evaluar(lote.despachos)
        except ModeloNoDisponible as e:
            return no_disponible("/predecir/lote", str(e))

    return app


app = crear_app()
