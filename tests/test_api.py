"""Pruebas automáticas del servicio (pytest + TestClient). Cubren las 7 pruebas obligatorias del taller
salvo la de Docker, que se hace con scripts/probar_api.py contra el contenedor."""
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from piloto.api import crear_app
from piloto.contrato import EJEMPLO
from piloto.preparacion import ENTRADA

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture()
def cliente(tmp_path):
    with TestClient(crear_app(RAIZ / "modelo", tmp_path / "registros")) as c:
        c.registros = tmp_path / "registros"
        yield c


def con(**cambios):
    d = dict(EJEMPLO)
    for k, v in cambios.items():
        if v is ...:
            d.pop(k)
        else:
            d[k] = v
    return d


def leer(ruta: Path) -> list[dict]:
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines()]


# 1. Registro válido
def test_registro_valido(cliente):
    r = cliente.post("/predecir", json=EJEMPLO)
    assert r.status_code == 200
    j = r.json()
    assert j["estado"] == "puntuado" and j["alertas"] == []
    assert 0 <= j["prediccion"]["probabilidad"] <= 1
    assert j["prediccion"]["umbral"] == 0.40
    assert j["prediccion"]["intervenir"] == (j["prediccion"]["probabilidad"] >= 0.40)
    assert j["recomendacion"]
    # queda en el registro de predicciones, con id seudonimizado (C-10)
    fila = leer(cliente.registros / "predicciones.jsonl")[-1]
    assert fila["id_seudonimo"] and "OP-0301" not in json.dumps(fila)


# 2. Campo obligatorio ausente
@pytest.mark.parametrize("campo", ["provincia", "unidades", "prioridad", "fecha_despacho", "dias_comprometidos",
                                   "distancia_km"])
def test_campo_ausente(cliente, campo):
    r = cliente.post("/predecir", json=con(**{campo: ...}))
    assert r.status_code == 422
    assert r.json()["errores"][0] == {"campo": campo, "error": "Campo obligatorio ausente", "tipo": "missing",
                                      "valor_recibido": None}
    assert leer(cliente.registros / "fallos.jsonl")[-1]["tipo"] == "rechazo_validacion"


def test_nulo_permitido_se_imputa(cliente):
    r = cliente.post("/predecir", json=con(distancia_km=None, descuento_pct=None))
    assert r.status_code == 200 and r.json()["estado"] == "puntuado_con_alertas"
    assert any("Distancia nula" in a for a in r.json()["alertas"])


# 3. Categoría desconocida
def test_provincia_desconocida_va_a_revision(cliente):
    r = cliente.post("/predecir", json=con(provincia="Darién"))
    assert r.status_code == 200
    j = r.json()
    assert j["estado"] == "revision_manual" and j["prediccion"] is None
    assert "Darién" in j["alertas"][0]


def test_producto_desconocido_se_puntua_con_alerta(cliente):
    r = cliente.post("/predecir", json=con(producto="Azúcar"))
    assert r.status_code == 200 and r.json()["estado"] == "puntuado_con_alertas"
    assert r.json()["prediccion"] is not None


def test_prioridad_fuera_de_lista_se_rechaza(cliente):
    r = cliente.post("/predecir", json=con(prioridad="Express"))
    assert r.status_code == 422 and r.json()["errores"][0]["tipo"] == "literal_error"


def test_categorias_se_normalizan(cliente):
    a = cliente.post("/predecir", json=con(provincia="  chiriqui ", prioridad="urgente")).json()
    b = cliente.post("/predecir", json=EJEMPLO).json()
    assert a["estado"] == "puntuado" and a["prediccion"] == b["prediccion"]


# 4. Tipo de dato incorrecto
@pytest.mark.parametrize("campo,valor,tipo", [("unidades", "noventa", "int_parsing"), ("unidades", 95.5, "int_from_float"),
                                              ("distancia_km", "lejos", "float_parsing"),
                                              ("fecha_despacho", "03/12/2026", "date_from_datetime_parsing")])
def test_tipo_incorrecto(cliente, campo, valor, tipo):
    r = cliente.post("/predecir", json=con(**{campo: valor}))
    assert r.status_code == 422 and r.json()["errores"][0]["tipo"] == tipo


# 5. Servicio no disponible
def test_modelo_ausente_da_503(tmp_path):
    with TestClient(crear_app(tmp_path / "sin_modelo", tmp_path / "reg")) as c:
        assert c.get("/salud").status_code == 503
        r = c.post("/predecir", json=EJEMPLO)
        assert r.status_code == 503 and r.json()["estado"] == "no_disponible"
    tipos = [f["tipo"] for f in leer(tmp_path / "reg" / "fallos.jsonl")]
    assert tipos[0] == "modelo_no_disponible" and "servicio_no_disponible" in tipos


def test_modelo_alterado_da_503(tmp_path):
    copia = tmp_path / "modelo"
    shutil.copytree(RAIZ / "modelo", copia)
    with open(copia / "modelo_incidencias.bin", "ab") as f:
        f.write(b"x")                                   # cualquier cambio altera la huella SHA-256 (C-07)
    with TestClient(crear_app(copia, tmp_path / "reg")) as c:
        r = c.get("/salud")
        assert r.status_code == 503 and "Huella" in r.json()["causa"]


# 6. Datos fuera de los rangos establecidos
@pytest.mark.parametrize("campo,valor", [("descuento_pct", 105), ("descuento_pct", -5), ("unidades", 0),
                                         ("dias_comprometidos", 7), ("distancia_km", -10)])
def test_fuera_de_rango_se_rechaza(cliente, campo, valor):
    assert cliente.post("/predecir", json=con(**{campo: valor})).status_code == 422


@pytest.mark.parametrize("campo,valor,texto", [("unidades", 1250, "regla L6"), ("distancia_km", 900, "máximo de negocio"),
                                               ("distancia_km", 40, "no coincide con Chiriquí")])
def test_fuera_de_rango_de_negocio_da_alerta(cliente, campo, valor, texto):
    r = cliente.post("/predecir", json=con(**{campo: valor}))
    assert r.status_code == 200 and r.json()["estado"] == "puntuado_con_alertas"
    assert any(texto in a for a in r.json()["alertas"])


def test_columna_posterior_al_despacho_se_rechaza(cliente):
    r = cliente.post("/predecir", json=con(dias_entrega=3, incidencia=1))      # control C-06, fuga
    assert r.status_code == 422 and {e["tipo"] for e in r.json()["errores"]} == {"extra_forbidden"}


# Coherencia con la semana 9: la API reproduce la matriz de prueba con umbral 0.40
def test_lote_reproduce_prueba_semana9(cliente):
    meta = json.loads((RAIZ / "modelo" / "metadatos.json").read_text(encoding="utf-8"))
    datos = pd.read_csv(RAIZ / "datos" / "Datos_Limpios.csv", encoding="utf-8-sig")
    prueba = datos[datos.fecha_despacho >= meta["prueba"]["desde"]]
    lote = [{**{k: (None if pd.isna(v) else v) for k, v in fila[ENTRADA].items()}, "unidades": int(fila.unidades),
             "id_despacho": fila.id_transaccion} for _, fila in prueba.iterrows()]
    r = cliente.post("/predecir/lote", json={"despachos": lote})
    assert r.status_code == 200 and len(r.json()) == 45
    intervenir = [x["prediccion"]["intervenir"] for x in r.json()]
    y = prueba.incidencia.tolist()
    vp = sum(i and t for i, t in zip(intervenir, y)); fp = sum(i and not t for i, t in zip(intervenir, y))
    assert (vp, fp, sum(intervenir)) == (8, 18, 26)
