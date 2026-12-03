"""Pruebas de las correcciones de la versión 1.2 (hallazgos de la auditoría del proyecto final)."""
import csv
import hashlib
import hmac
import json
import pickle
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from conftest import CLAVE_SEUDONIMO, RAIZ
from piloto.preparacion import ENTRADA


@pytest.fixture(scope="module")
def lote_prueba():
    meta = json.loads((RAIZ / "modelo" / "metadatos.json").read_text(encoding="utf-8"))
    datos = pd.read_csv(RAIZ / "datos" / "Datos_Limpios.csv", encoding="utf-8-sig")
    prueba = datos[datos.fecha_despacho >= meta["prueba"]["desde"]]
    return ([{**{k: (None if pd.isna(v) else v) for k, v in f[ENTRADA].items()}, "unidades": int(f.unidades),
              "id_despacho": f.id_transaccion} for _, f in prueba.iterrows()], prueba.incidencia.tolist())


# Hallazgo A3/B3: un despacho malo ya no bloquea la lista completa
def test_un_despacho_malo_no_bloquea_el_lote(cliente, lote_prueba):
    lote = [dict(d) for d in lote_prueba[0]]
    lote[7]["prioridad"] = "Express"
    lote[3].pop("fecha_despacho")
    r = cliente.post("/predecir/lote", json={"despachos": lote})
    assert r.status_code == 200
    j = r.json()
    assert j["resumen"]["rechazados"] == 2 and j["resumen"]["puntuados"] == 43
    assert j["resultados"][7]["estado"] == "rechazado" and j["resultados"][7]["id_prediccion"] is None
    assert j["resultados"][7]["errores"][0]["campo"] == "despachos.7.prioridad"
    assert j["resultados"][8]["estado"] != "rechazado"                     # el orden se conserva
    assert leer_fallos(cliente)[-1]["tipo"] == "rechazo_validacion"


# Hallazgo A2: más de 10 % de rechazos indica un cambio de esquema y detiene la lista (K-16)
def test_cambio_de_esquema_rechaza_el_lote(cliente, lote_prueba):
    lote = [{**{k: v for k, v in d.items() if k != "distancia_km"}, "distancia": d["distancia_km"]} for d in lote_prueba[0]]
    r = cliente.post("/predecir/lote", json={"despachos": lote})
    assert r.status_code == 422 and r.json()["estado"] == "lote_rechazado"
    assert "cambio de esquema" in r.json()["detalle"]
    assert leer_fallos(cliente)[-1]["tipo"] == "lote_rechazado"


# Hallazgo A4: un cambio silencioso de unidad produce un aviso de lote y la lista no se publica
def test_distancia_en_millas_da_aviso_de_lote(cliente, lote_prueba):
    lote = [{**d, "distancia_km": round(d["distancia_km"] / 1.609, 1) if d["distancia_km"] else None} for d in lote_prueba[0]]
    j = cliente.post("/predecir/lote", json={"despachos": lote}).json()
    assert j["resumen"]["publicar_lista"] is False
    assert any("cambio de unidad" in a for a in j["resumen"]["avisos"])


# Hallazgo A5: provincias en códigos mandan todo a revisión y avisan
def test_codigos_de_provincia_dan_aviso_de_lote(cliente, lote_prueba):
    lote = [{**d, "provincia": d["provincia"][:3].upper()} for d in lote_prueba[0]]
    j = cliente.post("/predecir/lote", json={"despachos": lote}).json()
    assert j["resumen"]["revision_manual"] == 45 and j["resumen"]["publicar_lista"] is False
    assert any("códigos" in a for a in j["resumen"]["avisos"])


def test_muchas_distancias_nulas_avisan_pero_publican(cliente, lote_prueba):
    lote = [{**d, "distancia_km": None if i % 3 == 0 else d["distancia_km"]} for i, d in enumerate(lote_prueba[0])]
    j = cliente.post("/predecir/lote", json={"despachos": lote}).json()
    assert j["resumen"]["publicar_lista"] is True and any("sin distancia" in a for a in j["resumen"]["avisos"])


def leer_fallos(cliente):
    return [json.loads(l) for l in (cliente.registros / "fallos.jsonl").read_text(encoding="utf-8").splitlines()]


# Hallazgo C1: el monitoreo alerta cuando el recall cae
def test_monitoreo_alerta_caida_de_recall(cliente, lote_prueba, tmp_path):
    resp = cliente.post("/predecir/lote", json={"despachos": lote_prueba[0]}).json()["resultados"]
    ids = [x["id_despacho"] for x in resp]
    probs = [x["prediccion"]["probabilidad"] for x in resp]
    seguros = set(sorted(range(len(ids)), key=lambda i: probs[i])[:8])   # las incidencias caen en los más seguros
    clave = tmp_path / "clave.key"; clave.write_text(CLAVE_SEUDONIMO, encoding="utf-8")

    def correr(verdad):
        res = tmp_path / "cerrados.csv"
        with open(res, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["id_despacho", "incidencia"]); w.writerows(zip(ids, verdad))
        return subprocess.run([sys.executable, str(RAIZ / "scripts" / "monitoreo.py"), "--registros", str(cliente.registros),
                               "--resultados", str(res), "--clave", str(clave)], capture_output=True, text=True,
                              encoding="utf-8")

    bien = correr(lote_prueba[1])
    assert "OK     recall sobre incidencias cerradas: 1.00 (8 de 8)" in bien.stdout
    mal = correr([1 if i in seguros else 0 for i in range(len(ids))])
    assert mal.returncode == 2 and "ALERTA recall sobre incidencias cerradas: 0.00" in mal.stdout


def test_monitoreo_alerta_registro_alterado(cliente, tmp_path):
    from piloto.contrato import EJEMPLO
    cliente.post("/predecir", json=EJEMPLO); cliente.post("/predecir", json=EJEMPLO)
    ruta = cliente.registros / "predicciones.jsonl"
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    f = json.loads(lineas[0]); f["probabilidad"] = 0.01; lineas[0] = json.dumps(f, ensure_ascii=False)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "monitoreo.py"), "--registros", str(cliente.registros)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 2 and "ALERTA cadena predicciones.jsonl: rota en la línea 1" in r.stdout


# Hallazgo D1: la regla de respaldo funciona sin el servicio
def test_respaldo_manual_reproduce_la_regla(lote_prueba, tmp_path):
    entrada = tmp_path / "lote.json"; entrada.write_text(json.dumps({"despachos": lote_prueba[0]}), encoding="utf-8")
    salida = tmp_path / "lista.csv"
    r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "respaldo_manual.py"), str(entrada), "--salida", str(salida)],
                       capture_output=True, text=True, encoding="utf-8")
    assert "17 de 45 despachos marcados" in r.stdout
    with open(salida, encoding="utf-8-sig") as f:
        filas = list(csv.DictReader(f))
    marcas = [f["intervenir"] == "SÍ" for f in filas]
    assert sum(m and v for m, v in zip(marcas, lote_prueba[1])) == 5            # 5 de 8 incidencias, como en la auditoría


# Hallazgo de reproducción: la huella del modelo ya no depende de la versión del servicio
def test_modelo_guarda_su_propia_version():
    with open(RAIZ / "modelo" / "modelo_incidencias.bin", "rb") as f:
        paquete = pickle.load(f)
    meta = json.loads((RAIZ / "modelo" / "metadatos.json").read_text(encoding="utf-8"))
    assert paquete["version"] == meta["version_modelo"] == "1.0.0"
    assert hashlib.sha256((RAIZ / "modelo" / "modelo_incidencias.bin").read_bytes()).hexdigest() == meta["sha256"]
    assert 'VERSION_MODELO = "1.0.0"' in (RAIZ / "scripts" / "train.py").read_text(encoding="utf-8")


def test_lote_pequeno_no_da_aviso_de_conjunto(cliente):
    from piloto.contrato import EJEMPLO
    lote = [EJEMPLO, {**EJEMPLO, "id_despacho": "OP-0302"}, {**EJEMPLO, "id_despacho": "OP-0303", "provincia": "Darién"}]
    j = cliente.post("/predecir/lote", json={"despachos": lote}).json()
    assert j["resumen"]["revision_manual"] == 1 and j["resumen"]["avisos"] == [] and j["resumen"]["publicar_lista"]
