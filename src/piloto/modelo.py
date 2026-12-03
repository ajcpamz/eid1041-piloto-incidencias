"""Carga del modelo con verificación de huella (C-07), reglas del contrato y registro de cada predicción (C-10)."""
import hashlib
import json
import logging
import pickle
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import preparacion  # noqa: F401  (pickle necesita la clase PrepararDespacho)
from .contrato import (DISTANCIA_MAX, HOLGURA_DISTANCIA, PROVINCIAS, PRODUCTOS, UNIDADES_MAX, Despacho, Prediccion,
                       Respuesta)
from .preparacion import a_dataframe

log = logging.getLogger("piloto")
ZONA = ZoneInfo("America/Panama")

RECOMENDACION = {
    "alto": "Riesgo alto: intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar "
            "carga y ruta). La decisión final la toma la jefatura de logística (control C-15).",
    "bajo": "Riesgo bajo: despachar según lo planificado.",
    "revision": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura "
                "de logística (control C-05).",
}


class ModeloNoDisponible(RuntimeError):
    """El archivo del modelo falta, está dañado o su huella no coincide con la registrada."""


class Registro:
    """Archivo JSONL al que solo se le agregan líneas."""

    def __init__(self, ruta: Path):
        self.ruta = ruta
        self._candado = threading.Lock()

    def agregar(self, fila: dict):
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with self._candado, open(self.ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps(fila, ensure_ascii=False, default=str) + "\n")


def seudonimo(id_despacho: str | None) -> str | None:
    return None if id_despacho is None else hashlib.sha256(id_despacho.encode()).hexdigest()[:12]


class ServicioModelo:
    def __init__(self, dir_modelo: Path, dir_registros: Path):
        self.dir_modelo = Path(dir_modelo)
        self.predicciones = Registro(Path(dir_registros) / "predicciones.jsonl")
        self.fallos = Registro(Path(dir_registros) / "fallos.jsonl")
        self.pipeline = None
        self.meta: dict = {}
        self.error: str | None = None

    # ---------- carga ----------
    def cargar(self):
        try:
            ruta_bin = self.dir_modelo / "modelo_incidencias.bin"
            self.meta = json.loads((self.dir_modelo / "metadatos.json").read_text(encoding="utf-8"))
            huella = hashlib.sha256(ruta_bin.read_bytes()).hexdigest()
            if huella != self.meta["sha256"]:
                raise ModeloNoDisponible(f"Huella del modelo distinta a la registrada ({huella[:12]}...)")
            with open(ruta_bin, "rb") as f:
                paquete = pickle.load(f)
            if paquete["umbral"] != self.meta["umbral"]:
                raise ModeloNoDisponible("El umbral del modelo no coincide con los metadatos")
            self.pipeline, self.umbral = paquete["pipeline"], paquete["umbral"]
            self.error = None
            log.info("Modelo %s cargado, umbral %.2f, sha256 %s", self.meta["version_modelo"], self.umbral, huella[:12])
        except Exception as e:  # cualquier falla deja el servicio en estado no disponible
            self.pipeline = None
            self.error = f"{type(e).__name__}: {e}"
            log.error("Modelo no disponible: %s", self.error)
            self.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "modelo_no_disponible", "detalle": self.error})

    @property
    def disponible(self) -> bool:
        return self.pipeline is not None

    # ---------- reglas del contrato que generan alerta ----------
    def revisar(self, d: Despacho) -> tuple[dict, list[str], bool]:
        """Devuelve el registro a puntuar, las alertas y si el despacho se puede puntuar."""
        fila = d.model_dump()
        alertas = []
        if d.provincia not in PROVINCIAS:
            alertas.append(f"Provincia '{d.provincia}' fuera de las 8 con historia.")
            return fila, alertas, False
        if d.producto not in PRODUCTOS:
            alertas.append(f"Producto '{d.producto}' sin historia: el modelo no le asigna efecto propio.")
        if d.unidades > UNIDADES_MAX:
            alertas.append(f"Unidades {d.unidades} superan el máximo de negocio ({UNIDADES_MAX}): "
                           "se tratan como dato faltante y se imputan (regla L6).")
            fila["unidades"] = None
        if d.distancia_km is None:
            alertas.append("Distancia nula: se imputa con la mediana de la provincia.")
        elif d.distancia_km > DISTANCIA_MAX:
            alertas.append(f"Distancia {d.distancia_km:g} km supera el máximo de negocio ({DISTANCIA_MAX} km): "
                           "se trata como dato faltante y se imputa con la mediana de la provincia.")
            fila["distancia_km"] = None
        else:
            lo, hi = self.meta["dominio"]["distancia_por_provincia"][d.provincia]
            if not (lo * (1 - HOLGURA_DISTANCIA) <= d.distancia_km <= hi * (1 + HOLGURA_DISTANCIA)):
                alertas.append(f"Distancia {d.distancia_km:g} km no coincide con {d.provincia} "
                               f"(historia: {lo:g} a {hi:g} km). Verificar el destino.")
        if d.descuento_pct is None:
            alertas.append("Descuento nulo: se imputa con la mediana de entrenamiento.")
        return fila, alertas, True

    # ---------- predicción ----------
    def evaluar(self, despachos: list[Despacho]) -> list[Respuesta]:
        if not self.disponible:
            raise ModeloNoDisponible(self.error or "Modelo no cargado")
        ahora = datetime.now(ZONA)
        revisados = [self.revisar(d) for d in despachos]
        puntuables = [fila for fila, _, ok in revisados if ok]
        probs = iter(self.pipeline.predict_proba(a_dataframe(puntuables))[:, 1] if puntuables else [])

        respuestas = []
        for d, (fila, alertas, ok) in zip(despachos, revisados):
            if ok:
                p = float(next(probs))
                riesgo = "alto" if p >= self.umbral else "bajo"
                pred = Prediccion(probabilidad=round(p, 4), umbral=self.umbral, riesgo=riesgo, intervenir=riesgo == "alto")
                estado, texto = ("puntuado_con_alertas" if alertas else "puntuado"), RECOMENDACION[riesgo]
            else:
                pred, estado, texto = None, "revision_manual", RECOMENDACION["revision"]
            r = Respuesta(id_despacho=d.id_despacho, estado=estado, prediccion=pred, recomendacion=texto,
                          alertas=alertas, version_modelo=self.meta["version_modelo"], fecha_hora=ahora)
            respuestas.append(r)
            entradas = d.model_dump(mode="json", exclude={"id_despacho"})
            self.predicciones.agregar({
                "fecha_hora": ahora, "id_seudonimo": seudonimo(d.id_despacho), "entradas": entradas,
                "probabilidad": pred.probabilidad if pred else None, "umbral": self.umbral,
                "version_modelo": self.meta["version_modelo"], "estado": estado,
                "recomendacion": pred.riesgo if pred else "revision_manual", "alertas": alertas,
                # La decisión humana y su motivo se agregan después desde el formulario (C-10, C-15)
                "decision": None, "usuario": None})
        return respuestas
