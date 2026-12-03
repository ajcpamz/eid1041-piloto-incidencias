"""Configuración común: secretos de prueba creados en una carpeta temporal (nunca los reales)."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from piloto.acceso import huella
from piloto.api import crear_app

RAIZ = Path(__file__).resolve().parents[1]
CLAVE_SEUDONIMO = "prueba-" + "a" * 40
CLAVES = {"despacho": "pk_despacho_prueba", "jefatura": "pk_jefatura_prueba", "auditoria": "pk_auditoria_prueba"}


@pytest.fixture()
def archivo_claves(tmp_path) -> Path:
    ruta = tmp_path / "claves_api.json"
    ruta.write_text(json.dumps({"claves": [{"usuario": f"{rol}.prueba", "rol": rol, "sha256": huella(c)}
                                           for rol, c in CLAVES.items()]}), encoding="utf-8")
    return ruta


@pytest.fixture()
def fabrica(tmp_path, archivo_claves):
    """Crea un cliente del servicio; por defecto con la clave del rol despacho."""
    def crear(dir_modelo=RAIZ / "modelo", rol="despacho", clave_seudonimo=CLAVE_SEUDONIMO, registros=None):
        registros = registros or tmp_path / "registros"
        app = crear_app(dir_modelo, registros, archivo_claves, clave_seudonimo)
        c = TestClient(app, headers={"X-API-Key": CLAVES[rol]} if rol else {})
        c.registros = registros
        return c
    return crear


@pytest.fixture()
def cliente(fabrica):
    with fabrica() as c:
        yield c
