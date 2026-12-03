"""Registros de solo agregar con cadena de huellas (control K-07 del expediente de la semana 12).

Cada línea lleva la huella de la línea anterior y su propia huella:
    huella = SHA-256(huella_anterior + contenido de la línea en JSON canónico)
Si alguien borra, cambia o intercala una línea, la cadena se rompe desde ese punto y verificar() lo señala.
La primera línea de cada archivo parte de la huella "0" * 64.
"""
import hashlib
import json
import threading
from pathlib import Path

INICIO = "0" * 64


def canonico(fila: dict) -> str:
    return json.dumps(fila, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def encadenar(anterior: str, fila: dict) -> str:
    return hashlib.sha256((anterior + canonico(fila)).encode("utf-8")).hexdigest()


class Registro:
    """Archivo JSONL al que solo se le agregan líneas, encadenadas por huella."""

    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self._candado = threading.Lock()
        self._ultima = self._leer_ultima()

    def _leer_ultima(self) -> str:
        if not self.ruta.exists():
            return INICIO
        ultima = INICIO
        with open(self.ruta, encoding="utf-8") as f:
            for linea in f:
                if linea.strip():
                    ultima = json.loads(linea).get("huella", ultima)
        return ultima

    def agregar(self, fila: dict) -> dict:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with self._candado:
            fila = json.loads(canonico(fila))          # fechas y demás quedan como texto, igual que al verificar
            fila["huella_anterior"] = self._ultima
            fila["huella"] = encadenar(self._ultima, {k: v for k, v in fila.items() if k != "huella"})
            with open(self.ruta, "a", encoding="utf-8") as f:
                f.write(json.dumps(fila, ensure_ascii=False) + "\n")
            self._ultima = fila["huella"]
        return fila

    def leer(self) -> list[dict]:
        if not self.ruta.exists():
            return []
        with open(self.ruta, encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]


def verificar(ruta: Path) -> dict:
    """Recorre el archivo y devuelve si la cadena está íntegra, cuántas líneas tiene y dónde se rompe."""
    ruta = Path(ruta)
    if not ruta.exists():
        return {"archivo": ruta.name, "lineas": 0, "integro": True, "ultima_huella": INICIO}
    anterior, n = INICIO, 0
    with open(ruta, encoding="utf-8") as f:
        for n, linea in enumerate(f, start=1):
            try:
                fila = json.loads(linea)
            except json.JSONDecodeError:
                return {"archivo": ruta.name, "lineas": n, "integro": False, "rota_en_linea": n,
                        "motivo": "Línea que no es JSON válido"}
            esperada = encadenar(anterior, {k: v for k, v in fila.items() if k != "huella"})
            if fila.get("huella_anterior") != anterior:
                return {"archivo": ruta.name, "lineas": n, "integro": False, "rota_en_linea": n,
                        "motivo": "La huella anterior no coincide (se borró o se intercaló una línea)"}
            if fila.get("huella") != esperada:
                return {"archivo": ruta.name, "lineas": n, "integro": False, "rota_en_linea": n,
                        "motivo": "El contenido de la línea fue modificado"}
            anterior = fila["huella"]
    return {"archivo": ruta.name, "lineas": n, "integro": True, "ultima_huella": anterior}
