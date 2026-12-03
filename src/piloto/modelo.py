"""Carga del modelo con verificación de huella (C-07), reglas del contrato, registro de cada predicción (C-10)
y registro de la decisión humana sobre cada caso marcado (K-17, condición C4 de la semana 12)."""
import hashlib
import hmac
import json
import logging
import pickle
import statistics
import threading
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import preparacion  # noqa: F401  (pickle necesita la clase PrepararDespacho)
from .contrato import (MIN_LOTE_AVISOS, DERIVA_DISTANCIA, DISTANCIA_MAX, HOLGURA_DISTANCIA, NULOS_MAX_LOTE, PROVINCIAS, PRODUCTOS,
                       REVISION_MAX_LOTE, UNIDADES_MAX, Decision, Despacho, Prediccion, Respuesta)
from .preparacion import a_dataframe
from .registros import Registro

log = logging.getLogger("piloto")
ZONA = ZoneInfo("America/Panama")
LARGO_MINIMO_CLAVE = 32

RECOMENDACION = {
    "alto": "Riesgo alto: se sugiere intervenir antes de despachar (confirmar la ventana de entrega con el cliente y "
            "revisar carga y ruta). No se actúa sin la decisión registrada de la jefatura de logística (K-17).",
    "bajo": "Riesgo bajo: despachar según lo planificado.",
    "revision": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura "
                "de logística (control C-05).",
}


class ModeloNoDisponible(RuntimeError):
    """El modelo falta, está dañado, su huella no coincide o falta la clave del seudónimo."""


class DecisionInvalida(ValueError):
    def __init__(self, codigo: int, detalle: str):
        super().__init__(detalle)
        self.codigo, self.detalle = codigo, detalle


def seudonimo(id_despacho: str | None, clave: bytes) -> str | None:
    """HMAC-SHA-256 con clave secreta (K-09): sin la clave no se puede recalcular ni revertir probando códigos."""
    if id_despacho is None:
        return None
    return hmac.new(clave, id_despacho.encode("utf-8"), hashlib.sha256).hexdigest()[:16]


class ServicioModelo:
    def __init__(self, dir_modelo: Path, dir_registros: Path, clave_seudonimo: str | None):
        self.dir_modelo = Path(dir_modelo)
        self.dir_registros = Path(dir_registros)
        self.predicciones = Registro(self.dir_registros / "predicciones.jsonl")
        self.decisiones = Registro(self.dir_registros / "decisiones.jsonl")
        self.fallos = Registro(self.dir_registros / "fallos.jsonl")
        self.accesos = Registro(self.dir_registros / "accesos.jsonl")
        self.clave = clave_seudonimo.encode("utf-8") if clave_seudonimo else None
        self.pipeline = None
        self.meta: dict = {}
        self.error: str | None = None
        self._candado = threading.Lock()
        # Índices en memoria, reconstruidos desde los registros persistentes al arrancar
        self.casos: dict[str, dict] = {}                 # id_prediccion -> datos para decidir
        self.ultimo_por_seudonimo: dict[str, str] = {}   # seudónimo -> última predicción de ese despacho
        self.decididos: set[str] = set()
        for f in self.predicciones.leer():
            self._indexar(f)
        for f in self.decisiones.leer():
            self.decididos.add(f["id_prediccion"])

    def _indexar(self, f: dict):
        self.casos[f["id_prediccion"]] = {k: f[k] for k in ("id_prediccion", "fecha_hora", "id_seudonimo", "estado",
                                                             "probabilidad", "requiere_decision")}
        if f["id_seudonimo"]:
            self.ultimo_por_seudonimo[f["id_seudonimo"]] = f["id_prediccion"]

    # ---------- carga ----------
    def cargar(self):
        try:
            if self.clave is None or len(self.clave) < LARGO_MINIMO_CLAVE:
                raise ModeloNoDisponible(f"Falta la clave del seudónimo (SEUDONIMO_CLAVE, {LARGO_MINIMO_CLAVE} "
                                         "caracteres o más); sin ella no se registran predicciones (K-09)")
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
    def evaluar(self, despachos: list[Despacho], usuario: str) -> list[Respuesta]:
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
            requiere = pred is None or pred.riesgo == "alto"
            r = Respuesta(id_prediccion=uuid.uuid4().hex[:16], id_despacho=d.id_despacho, estado=estado,
                          prediccion=pred, recomendacion=texto, requiere_decision=requiere, alertas=alertas,
                          version_modelo=self.meta["version_modelo"], fecha_hora=ahora)
            respuestas.append(r)
            fila_reg = self.predicciones.agregar({
                "id_prediccion": r.id_prediccion, "fecha_hora": ahora,
                "id_seudonimo": seudonimo(d.id_despacho, self.clave),
                "entradas": d.model_dump(mode="json", exclude={"id_despacho"}),
                "probabilidad": pred.probabilidad if pred else None, "umbral": self.umbral,
                "version_modelo": self.meta["version_modelo"], "estado": estado,
                "recomendacion": pred.riesgo if pred else "revision_manual", "requiere_decision": requiere,
                "alertas": alertas, "solicitado_por": usuario})
            with self._candado:
                self._indexar(fila_reg)
        return respuestas

    # ---------- avisos del lote completo (versión 1.2) ----------
    def avisos_lote(self, despachos: list[Despacho], respuestas: list[Respuesta]) -> tuple[list[str], bool]:
        """Señales que una fila sola no muestra: cambio de códigos, de unidad o datos faltantes en masa.
        Devuelve los avisos y si la lista se puede publicar."""
        avisos, bloquea, n = [], False, len(respuestas)
        if not n:
            return avisos, True
        rev = sum(r.estado == "revision_manual" for r in respuestas)
        # Los avisos de conjunto se calculan con 10 despachos o más: en un lote de 3, un caso ya es 33 %
        if n >= MIN_LOTE_AVISOS and rev / n > REVISION_MAX_LOTE:
            bloquea = True
            avisos.append(f"{rev} de {n} despachos tienen una provincia fuera de las 8 con historia: posible cambio de "
                          "códigos en el sistema de origen. No publicar la lista hasta revisarlo con el ingeniero de datos.")
        medianas = self.pipeline.named_steps["preparar"].mediana_prov_
        razones = [d.distancia_km / medianas[d.provincia] for d in despachos
                   if d.distancia_km and d.provincia in medianas.index and medianas[d.provincia] > 0]
        if len(razones) >= MIN_LOTE_AVISOS:
            r = statistics.median(razones)
            if not DERIVA_DISTANCIA[0] <= r <= DERIVA_DISTANCIA[1]:
                bloquea = True
                avisos.append(f"La distancia del lote es {r:.0%} de la mediana histórica de cada provincia: posible cambio "
                              "de unidad o de origen del dato. No decidir con esta lista hasta verificarlo.")
        nulos = sum(d.distancia_km is None for d in despachos)
        if n >= MIN_LOTE_AVISOS and nulos / n > NULOS_MAX_LOTE:
            avisos.append(f"{nulos} de {n} despachos sin distancia (más de 10 %): se imputaron con la mediana de la "
                          "provincia. Avisar al ingeniero de datos si se repite.")
        if avisos:
            self.fallos.agregar({"fecha_hora": datetime.now(ZONA), "tipo": "aviso_lote", "despachos": n,
                                 "publicar_lista": not bloquea, "avisos": avisos})
        return avisos, not bloquea

    # ---------- decisión humana (K-17) ----------
    def decidir(self, entrada: Decision, usuario: str) -> dict:
        if not self.disponible:
            raise ModeloNoDisponible(self.error or "Modelo no cargado")
        with self._candado:
            if entrada.id_prediccion:
                id_pred = entrada.id_prediccion
            else:
                id_pred = self.ultimo_por_seudonimo.get(seudonimo(entrada.id_despacho, self.clave))
                if id_pred is None:
                    raise DecisionInvalida(404, f"No hay una predicción registrada para {entrada.id_despacho}")
            caso = self.casos.get(id_pred)
            if caso is None:
                raise DecisionInvalida(404, f"No existe la predicción {id_pred}")
            if id_pred in self.decididos:
                raise DecisionInvalida(409, "Ese caso ya tiene una decisión registrada y los registros no se modifican. "
                                            "Una corrección se pide a gobernanza y queda como incidente.")
            if caso["probabilidad"] is None:
                sugerido = "revision_manual"
            else:
                sugerido = "intervenir" if caso["requiere_decision"] else "despachar_como_planificado"
            fila = self.decisiones.agregar({
                "id_prediccion": id_pred, "fecha_hora": datetime.now(ZONA), "id_seudonimo": caso["id_seudonimo"],
                "sugerencia_modelo": sugerido, "decision": entrada.decision, "motivo": entrada.motivo.strip(),
                "decidido_por": usuario})
            self.decididos.add(id_pred)
        return fila

    def pendientes(self) -> dict:
        """Indicador del expediente: casos de alto riesgo o en revisión con decisión registrada (meta 100 %)."""
        with self._candado:
            requieren = [c for c in self.casos.values() if c["requiere_decision"]]
            faltan = [c for c in requieren if c["id_prediccion"] not in self.decididos]
        con = len(requieren) - len(faltan)
        return {"casos_que_requieren_decision": len(requieren), "con_decision": con,
                "porcentaje_con_decision": round(100 * con / len(requieren), 1) if requieren else 100.0,
                "pendientes": sorted(faltan, key=lambda c: c["fecha_hora"])}

    def reconstruir(self, id_prediccion: str) -> dict | None:
        """Prueba de reconstrucción (K-08): entradas, probabilidad, versión, umbral, decisión y quién decidió."""
        pred = next((f for f in self.predicciones.leer() if f["id_prediccion"] == id_prediccion), None)
        if pred is None:
            return None
        dec = next((f for f in self.decisiones.leer() if f["id_prediccion"] == id_prediccion), None)
        quitar = ("huella", "huella_anterior")
        return {"prediccion": {k: v for k, v in pred.items() if k not in quitar},
                "decision": {k: v for k, v in dec.items() if k not in quitar} if dec else None,
                "completo": dec is not None or not pred["requiere_decision"]}
