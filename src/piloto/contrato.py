"""Contrato de datos del servicio (Pydantic).

Dos niveles de regla, tomados de los controles C-04, C-05 y C-06 de la semana 10:
- Rechazo (HTTP 422): falta un campo obligatorio, el tipo es incorrecto, el valor es imposible
  (unidades menores que 1, descuento fuera de 0-100, distancia 0 o negativa, plazo fuera de 1-4 días),
  la prioridad no está en la lista cerrada o llega una columna que no debe entrar al modelo (dias_entrega, incidencia).
- Alerta (HTTP 200 con la lista de alertas): el valor es posible pero sale de lo conocido.
  Se trata igual que en la limpieza L5-L6: el valor se deja en nulo y el pipeline lo imputa.
"""
import unicodedata
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PROVINCIAS = ["Bocas del Toro", "Chiriquí", "Coclé", "Colón", "Los Santos", "Panamá", "Panamá Oeste", "Veraguas"]
PRODUCTOS = ["Aceite vegetal", "Arroz", "Bolsas para basura", "Detergente", "Jabón líquido", "Papel toalla"]
PRIORIDADES = ["Estándar", "Urgente"]

# Rangos de negocio (C-04): fuera de ellos el valor es posible pero no confiable
UNIDADES_MAX = 200
DISTANCIA_MAX = 700
HOLGURA_DISTANCIA = 0.30   # margen sobre el rango histórico de la provincia antes de avisar
# Reglas de lote (versión 1.2, hallazgos de la auditoría final)
RECHAZO_MAX_LOTE = 0.10    # más de 10 % de despachos rechazados: no se publica la lista (K-16)
REVISION_MAX_LOTE = 0.20   # más de 20 % en revisión manual: posible cambio de códigos en el origen
DERIVA_DISTANCIA = (0.75, 1.33)   # mediana de distancia / mediana histórica de la provincia fuera de este rango
NULOS_MAX_LOTE = 0.10      # más de 10 % de distancias nulas: aviso al ingeniero de datos
MIN_LOTE_AVISOS = 10       # los avisos de conjunto solo se calculan con 10 despachos o más


def clave(texto: str) -> str:
    """Texto sin tildes, sin espacios repetidos y en minúsculas, para comparar categorías."""
    sin_tilde = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sin_tilde.lower().split())


def normalizar(texto: str, lista: list[str]) -> str:
    """Devuelve la forma oficial si el texto coincide con una de la lista (regla L3); si no, el texto recortado."""
    mapa = {clave(v): v for v in lista}
    return mapa.get(clave(texto), " ".join(texto.split()))


EJEMPLO = {
    "id_despacho": "OP-0301",
    "fecha_despacho": "2026-12-03",
    "provincia": "Chiriquí",
    "producto": "Arroz",
    "unidades": 95,
    "descuento_pct": 10,
    "prioridad": "Urgente",
    "distancia_km": 440,
    "dias_comprometidos": 1,
}


class Despacho(BaseModel):
    """Una operación logística al momento de planificar el despacho (antes de salir del almacén)."""
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EJEMPLO]})

    id_despacho: str | None = Field(None, pattern=r"^OP-\d{4,6}$", description="Identificador de la operación (opcional)")
    fecha_despacho: date = Field(description="Fecha planificada de salida, AAAA-MM-DD")
    provincia: str = Field(min_length=2, max_length=40, description="Una de las 8 provincias con historia")
    producto: str = Field(min_length=2, max_length=60)
    unidades: int = Field(ge=1, description="Unidades del pedido; más de 200 genera alerta")
    descuento_pct: float | None = Field(ge=0, le=100, description="Descuento en %, puede ir nulo")
    prioridad: Literal["Estándar", "Urgente"]
    distancia_km: float | None = Field(gt=0, description="Distancia al destino; puede ir nula; más de 700 genera alerta")
    dias_comprometidos: int = Field(ge=1, le=4, description="Plazo prometido al cliente en días")

    @field_validator("provincia")
    @classmethod
    def _provincia(cls, v: str) -> str:
        return normalizar(v, PROVINCIAS)

    @field_validator("producto")
    @classmethod
    def _producto(cls, v: str) -> str:
        return normalizar(v, PRODUCTOS)

    @field_validator("prioridad", mode="before")
    @classmethod
    def _prioridad(cls, v):
        return normalizar(v, PRIORIDADES) if isinstance(v, str) else v


class Prediccion(BaseModel):
    probabilidad: float = Field(description="Probabilidad estimada de incidencia, 0 a 1")
    umbral: float
    riesgo: Literal["alto", "bajo"]
    intervenir: bool


class Respuesta(BaseModel):
    id_prediccion: str | None = Field(description="Identificador del caso; se usa para registrar la decisión humana")
    id_despacho: str | None
    estado: Literal["puntuado", "puntuado_con_alertas", "revision_manual", "rechazado"]
    prediccion: Prediccion | None
    recomendacion: str
    requiere_decision: bool = Field(description="Riesgo alto o revisión manual: la jefatura debe registrar su decisión")
    alertas: list[str]
    version_modelo: str
    fecha_hora: datetime
    errores: list[dict] | None = Field(None, description="Solo si el despacho se rechazó por el contrato")


class Lote(BaseModel):
    """Lista diaria. Cada despacho se valida por separado (versión 1.2): uno malo no bloquea a los demás,
    salvo que los rechazados pasen de 10 %, que indica un cambio de esquema y detiene la lista."""
    model_config = ConfigDict(extra="forbid")
    despachos: list[dict[str, Any]] = Field(min_length=1, max_length=500)


class ResumenLote(BaseModel):
    recibidos: int
    puntuados: int
    revision_manual: int
    rechazados: int
    riesgo_alto: int
    avisos: list[str]
    publicar_lista: bool = Field(description="Falso si algún aviso indica un problema del lote completo")


class RespuestaLote(BaseModel):
    resumen: ResumenLote
    resultados: list[Respuesta]


class Decision(BaseModel):
    """Decisión humana sobre un caso (K-17). Se identifica el caso por id_prediccion o por id_despacho."""
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [
        {"id_despacho": "OP-0301", "decision": "intervenir",
         "motivo": "Cliente confirma ventana de 8 a 10; se adelanta la salida del camión"}]})

    id_prediccion: str | None = Field(None, pattern=r"^[0-9a-f]{16}$")
    id_despacho: str | None = Field(None, pattern=r"^OP-\d{4,6}$")
    decision: Literal["intervenir", "despachar_como_planificado"]
    motivo: str = Field(min_length=10, max_length=500, description="Por qué se decide así; obligatorio")

    @model_validator(mode="after")
    def _un_caso(self):
        if (self.id_prediccion is None) == (self.id_despacho is None):
            raise ValueError("Indique id_prediccion o id_despacho (uno de los dos)")
        return self
