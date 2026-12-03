"""Pruebas de los controles de la versión 1.1 (condiciones C1 a C4 y C6 del memorando de la semana 12)."""
import hashlib
import json

import pytest

from conftest import CLAVE_SEUDONIMO, CLAVES
from piloto.contrato import EJEMPLO
from piloto.modelo import seudonimo
from piloto.registros import verificar

BAJO = {**EJEMPLO, "id_despacho": "OP-0302", "provincia": "Panamá", "producto": "Detergente", "unidades": 40,
        "descuento_pct": 0, "prioridad": "Estándar", "distancia_km": 20, "dias_comprometidos": 2}
DECISION = {"id_despacho": "OP-0301", "decision": "intervenir", "motivo": "Cliente confirma ventana de 8 a 10"}


def leer(ruta):
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines()]


# ---------------------------------------------------------------- C1 y C6: identidad y matriz de accesos (K-01, K-03)
def test_sin_clave_responde_401(fabrica):
    with fabrica(rol=None) as c:
        r = c.post("/predecir", json=EJEMPLO)
        assert r.status_code == 401
        assert c.post("/predecir", json=EJEMPLO, headers={"X-API-Key": "pk_inventada"}).status_code == 401
        assert c.get("/salud").status_code == 200        # el healthcheck sigue público
        acceso = leer(c.registros / "accesos.jsonl")[-1]
        assert acceso["resultado"] == "sin_clave_valida" and "pk_inventada" not in json.dumps(acceso)


def test_sin_clave_no_revela_el_contrato(fabrica):
    """Un cliente sin clave no recibe el detalle de validación aunque mande un cuerpo malo."""
    with fabrica(rol=None) as c:
        r = c.post("/predecir", json={"x": 1})
        assert r.status_code == 401 and "errores" not in r.json()


@pytest.mark.parametrize("rol,ruta,metodo,cuerpo,esperado", [
    ("despacho", "/predecir", "post", EJEMPLO, 200),
    ("jefatura", "/predecir", "post", EJEMPLO, 200),
    ("auditoria", "/predecir", "post", EJEMPLO, 403),
    ("despacho", "/decisiones", "post", DECISION, 403),
    ("auditoria", "/decisiones", "post", DECISION, 403),
    ("despacho", "/decisiones/pendientes", "get", None, 403),
    ("jefatura", "/decisiones/pendientes", "get", None, 200),
    ("auditoria", "/decisiones/pendientes", "get", None, 200),
    ("despacho", "/modelo", "get", None, 403),
    ("jefatura", "/modelo", "get", None, 403),
    ("auditoria", "/modelo", "get", None, 200),
    ("despacho", "/auditoria/registros", "get", None, 403),
    ("jefatura", "/auditoria/registros", "get", None, 403),
    ("auditoria", "/auditoria/registros", "get", None, 200),
])
def test_matriz_de_accesos(fabrica, rol, ruta, metodo, cuerpo, esperado):
    with fabrica(rol=rol) as c:
        kwargs = {"json": cuerpo} if cuerpo else {}
        r = getattr(c, metodo)(ruta, **kwargs)
        assert r.status_code == esperado
        ultimo = leer(c.registros / "accesos.jsonl")[-1]
        assert ultimo["rol"] == rol
        assert ultimo["resultado"] == ("denegado" if esperado == 403 else "permitido")


def test_claves_inactivas_no_entran(tmp_path, fabrica, archivo_claves):
    datos = json.loads(archivo_claves.read_text())
    for e in datos["claves"]:
        e["activa"] = False
    archivo_claves.write_text(json.dumps(datos))
    with fabrica() as c:
        assert c.post("/predecir", json=EJEMPLO).status_code == 401


def test_el_archivo_de_claves_no_guarda_claves(archivo_claves):
    texto = archivo_claves.read_text()
    assert all(clave not in texto for clave in CLAVES.values())


# ---------------------------------------------------------------- C3: seudónimo con HMAC (K-09)
def test_seudonimo_no_se_revierte_sin_la_clave(cliente):
    cliente.post("/predecir", json=EJEMPLO)
    fila = leer(cliente.registros / "predicciones.jsonl")[-1]
    assert "OP-0301" not in json.dumps(fila)
    # El ataque que funcionaba en la v1.0: probar todos los códigos OP-0000 a OP-9999 con SHA-256 simple
    tabla = {hashlib.sha256(f"OP-{n:04d}".encode()).hexdigest()[:16]: n for n in range(10_000)}
    tabla.update({hashlib.sha256(f"OP-{n:04d}".encode()).hexdigest()[:12]: n for n in range(10_000)})
    assert fila["id_seudonimo"] not in tabla
    # Con la clave sí coincide: la empresa puede reconstruir, un tercero con el archivo no
    assert fila["id_seudonimo"] == seudonimo("OP-0301", CLAVE_SEUDONIMO.encode())


def test_sin_clave_de_seudonimo_el_servicio_no_arranca(fabrica):
    with fabrica(clave_seudonimo="") as c:
        r = c.post("/predecir", json=EJEMPLO)
        assert r.status_code == 503 and "seudónimo" in r.json()["causa"]
    with fabrica(clave_seudonimo="corta") as c:
        assert c.get("/salud").status_code == 503


# ---------------------------------------------------------------- C2: registros con cadena de huellas (K-07)
def test_registros_encadenados_y_alteracion_detectada(fabrica):
    with fabrica() as c:
        for _ in range(3):
            c.post("/predecir", json=EJEMPLO)
    ruta = c.registros / "predicciones.jsonl"
    assert verificar(ruta) == {**verificar(ruta), "integro": True, "lineas": 3}

    lineas = ruta.read_text(encoding="utf-8").splitlines()
    fila = json.loads(lineas[1])
    fila["probabilidad"] = 0.01                          # alguien "corrige" una probabilidad
    lineas[1] = json.dumps(fila, ensure_ascii=False)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    r = verificar(ruta)
    assert not r["integro"] and r["rota_en_linea"] == 2 and "modificado" in r["motivo"]

    del lineas[1]                                        # o borra una línea
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    r = verificar(ruta)
    assert not r["integro"] and r["rota_en_linea"] == 2

    with fabrica(rol="auditoria") as c:
        j = c.get("/auditoria/registros").json()
        assert j["integros"] is False


def test_registros_sobreviven_al_reinicio(fabrica):
    """Al recrear el servicio sobre el mismo volumen, la cadena continúa y las decisiones siguen asociadas."""
    with fabrica() as c:
        id_pred = c.post("/predecir", json=EJEMPLO).json()["id_prediccion"]
    with fabrica(rol="jefatura") as c:
        assert c.post("/decisiones", json=DECISION).json()["id_prediccion"] == id_pred
        c.post("/predecir", json=BAJO)
    with fabrica(rol="auditoria") as c:
        j = c.get("/auditoria/registros").json()
        assert j["integros"] is True
        assert {a["archivo"]: a["lineas"] for a in j["archivos"]}["predicciones.jsonl"] == 2


# ---------------------------------------------------------------- C4: decisión humana obligatoria (K-17, K-08)
def test_respuesta_marca_que_requiere_decision(cliente):
    alto = cliente.post("/predecir", json=EJEMPLO).json()
    bajo = cliente.post("/predecir", json=BAJO).json()
    revision = cliente.post("/predecir", json={**EJEMPLO, "provincia": "Darién"}).json()
    assert alto["requiere_decision"] and alto["prediccion"]["riesgo"] == "alto"
    assert not bajo["requiere_decision"]
    assert revision["requiere_decision"] and revision["prediccion"] is None
    assert "jefatura" in alto["recomendacion"]


def test_flujo_de_decision_completo(fabrica):
    with fabrica() as c:
        alto = c.post("/predecir", json=EJEMPLO).json()
        c.post("/predecir", json=BAJO)
    with fabrica(rol="jefatura") as c:
        p = c.get("/decisiones/pendientes").json()
        assert p["casos_que_requieren_decision"] == 1 and p["porcentaje_con_decision"] == 0.0
        assert p["pendientes"][0]["id_prediccion"] == alto["id_prediccion"]

        r = c.post("/decisiones", json=DECISION)
        assert r.status_code == 201 and r.json()["decidido_por"] == "jefatura.prueba"
        assert c.post("/decisiones", json=DECISION).status_code == 409        # no se reescribe una decisión
        assert c.get("/decisiones/pendientes").json()["porcentaje_con_decision"] == 100.0
    with fabrica(rol="auditoria") as c:
        caso = c.get(f"/auditoria/reconstruir/{alto['id_prediccion']}").json()
        assert caso["completo"] is True
        assert caso["prediccion"]["solicitado_por"] == "despacho.prueba"
        assert caso["prediccion"]["umbral"] == 0.40 and caso["prediccion"]["version_modelo"]
        assert caso["decision"]["decision"] == "intervenir" and caso["decision"]["decidido_por"] == "jefatura.prueba"
        assert caso["decision"]["sugerencia_modelo"] == "intervenir"
        assert c.get("/auditoria/reconstruir/0000000000000000").status_code == 404


@pytest.mark.parametrize("cuerpo,campo", [
    ({**DECISION, "motivo": "ok"}, "motivo"),
    ({"id_despacho": "OP-0301", "motivo": "Cliente confirma ventana"}, "decision"),
    ({**DECISION, "decision": "reprogramar_automatico"}, "decision"),
    ({"decision": "intervenir", "motivo": "Cliente confirma ventana"}, ""),
])
def test_decision_sin_motivo_o_invalida_se_rechaza(fabrica, cuerpo, campo):
    with fabrica(rol="jefatura") as c:
        c.post("/predecir", json=EJEMPLO)
        r = c.post("/decisiones", json=cuerpo)
        assert r.status_code == 422 and r.json()["errores"][0]["campo"] == campo


def test_decision_sobre_despacho_desconocido(fabrica):
    with fabrica(rol="jefatura") as c:
        r = c.post("/decisiones", json={**DECISION, "id_despacho": "OP-9999"})
        assert r.status_code == 404


def test_formulario_se_sirve_sin_datos(cliente):
    r = cliente.get("/formulario")
    assert r.status_code == 200 and "X-API-Key" in r.text and "OP-0301" in r.text
    assert "localStorage" not in r.text                  # la clave no se guarda en el navegador
