"""Identidad y matriz de accesos (controles K-01, K-03, K-12 y K-25 del expediente de la semana 12).

Cada persona o sistema tiene una clave de API propia que se envía en la cabecera X-API-Key.
El servicio no guarda las claves: guarda solo su huella SHA-256 en un archivo fuera del código
(variable CLAVES_API_ARCHIVO). Sin ese archivo el servicio no atiende ninguna ruta protegida.
"""
import hashlib
import hmac
import json
from dataclasses import dataclass
from pathlib import Path

# Matriz de accesos: qué rol puede usar cada permiso. Mínimo privilegio (K-03):
# - despacho: pide la lista y puntúa despachos; no decide ni ve el registro de decisiones.
# - jefatura: lo anterior, más registrar la decisión humana sobre un caso marcado (K-17).
# - auditoria: consulta el modelo, reconstruye decisiones y verifica los registros; no puntúa ni decide.
# El registro de decisiones solo lo ven la jefatura y auditoría (K-25).
ROLES = ("despacho", "jefatura", "auditoria")
MATRIZ = {
    "predecir": {"despacho", "jefatura"},
    "decidir": {"jefatura"},
    "ver_pendientes": {"jefatura", "auditoria"},
    "ver_modelo": {"auditoria"},
    "auditar": {"auditoria"},
}


@dataclass(frozen=True)
class Usuario:
    usuario: str
    rol: str


def huella(clave: str) -> str:
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()


class Claves:
    """Claves autorizadas, cargadas desde un JSON con usuario, rol y huella SHA-256 de cada clave."""

    def __init__(self, entradas: list[dict]):
        self.entradas = []
        for e in entradas:
            if e["rol"] not in ROLES:
                raise ValueError(f"Rol desconocido en el archivo de claves: {e['rol']}")
            if not e.get("activa", True):
                continue
            self.entradas.append((e["sha256"].lower(), Usuario(e["usuario"], e["rol"])))

    @classmethod
    def desde_archivo(cls, ruta: Path | None) -> "Claves":
        if ruta is None or not Path(ruta).exists():
            return cls([])
        return cls(json.loads(Path(ruta).read_text(encoding="utf-8"))["claves"])

    def __len__(self):
        return len(self.entradas)

    def identificar(self, clave: str | None) -> Usuario | None:
        if not clave:
            return None
        h = huella(clave)
        encontrado = None
        for registrada, usuario in self.entradas:   # se recorren todas para no filtrar información por tiempo
            if hmac.compare_digest(h, registrada):
                encontrado = usuario
        return encontrado
