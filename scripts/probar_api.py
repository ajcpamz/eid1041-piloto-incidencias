"""Cliente de pruebas con requests: corre las pruebas obligatorias contra un servicio en marcha y guarda la evidencia.

Uso:
  uv run python scripts/probar_api.py --url http://localhost:8000 --etiqueta local
  uv run python scripts/probar_api.py --url http://localhost:8080 --etiqueta docker
Genera evidencias/pruebas_<etiqueta>.md (tabla y respuestas) y evidencias/fallos_cliente.log.
"""
import argparse
import json
import logging
import time
from datetime import datetime
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
EVID = RAIZ / "evidencias"
EVID.mkdir(exist_ok=True)
logging.basicConfig(filename=EVID / "fallos_cliente.log", level=logging.INFO, encoding="utf-8",
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("cliente")

VALIDO = {"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz",
          "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
BAJO = {"id_despacho": "OP-0302", "fecha_despacho": "2026-12-03", "provincia": "Panamá", "producto": "Detergente",
        "unidades": 40, "descuento_pct": 0, "prioridad": "Estándar", "distancia_km": 20, "dias_comprometidos": 2}


def con(**cambios):
    d = dict(VALIDO)
    for k, v in cambios.items():
        d.pop(k) if v is ... else d.__setitem__(k, v)
    return d


# (prueba obligatoria, caso, método, ruta, cuerpo, código esperado, condición sobre el JSON)
CASOS = [
    ("Registro válido", "Despacho urgente a Chiriquí, plazo 1 día", "post", "/predecir", VALIDO, 200,
     lambda j: j["estado"] == "puntuado" and j["prediccion"]["intervenir"] is True),
    ("Registro válido", "Despacho estándar en Panamá, plazo 2 días", "post", "/predecir", BAJO, 200,
     lambda j: j["estado"] == "puntuado" and j["prediccion"]["intervenir"] is False),
    ("Campo obligatorio ausente", "Sin provincia", "post", "/predecir", con(provincia=...), 422,
     lambda j: j["errores"][0]["tipo"] == "missing"),
    ("Campo obligatorio ausente", "Sin unidades ni prioridad", "post", "/predecir", con(unidades=..., prioridad=...), 422,
     lambda j: len(j["errores"]) == 2),
    ("Categoría desconocida", "Provincia Darién (sin historia)", "post", "/predecir", con(provincia="Darién"), 200,
     lambda j: j["estado"] == "revision_manual" and j["prediccion"] is None),
    ("Categoría desconocida", "Producto Azúcar (sin historia)", "post", "/predecir", con(producto="Azúcar"), 200,
     lambda j: j["estado"] == "puntuado_con_alertas"),
    ("Categoría desconocida", "Prioridad Express (lista cerrada)", "post", "/predecir", con(prioridad="Express"), 422,
     lambda j: j["errores"][0]["tipo"] == "literal_error"),
    ("Tipo de dato incorrecto", "unidades = \"noventa\"", "post", "/predecir", con(unidades="noventa"), 422,
     lambda j: j["errores"][0]["tipo"] == "int_parsing"),
    ("Tipo de dato incorrecto", "fecha 03/12/2026", "post", "/predecir", con(fecha_despacho="03/12/2026"), 422,
     lambda j: j["errores"][0]["campo"] == "fecha_despacho"),
    ("Fuera de rango", "Descuento 105 %", "post", "/predecir", con(descuento_pct=105), 422,
     lambda j: j["errores"][0]["tipo"] == "less_than_equal"),
    ("Fuera de rango", "Plazo de 7 días", "post", "/predecir", con(dias_comprometidos=7), 422,
     lambda j: j["errores"][0]["campo"] == "dias_comprometidos"),
    ("Fuera de rango", "1 250 unidades (máximo de negocio 200)", "post", "/predecir", con(unidades=1250), 200,
     lambda j: j["estado"] == "puntuado_con_alertas"),
    ("Fuera de rango", "40 km declarados para Chiriquí", "post", "/predecir", con(distancia_km=40), 200,
     lambda j: "no coincide" in j["alertas"][0]),
    ("Fuera de rango", "Llega dias_entrega (dato posterior)", "post", "/predecir", con(dias_entrega=3), 422,
     lambda j: j["errores"][0]["tipo"] == "extra_forbidden"),
    ("Lote diario", "Tres despachos en una llamada", "post", "/predecir/lote",
     {"despachos": [VALIDO, BAJO, con(provincia="Darién")]}, 200, lambda j: len(j) == 3),
]


def esperar(url, segundos=30):
    fin = time.time() + segundos
    while time.time() < fin:
        try:
            if requests.get(url + "/salud", timeout=2).status_code == 200:
                return True
        except requests.ConnectionError:
            pass
        time.sleep(1)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--etiqueta", default="local")
    ap.add_argument("--url-caida", default="http://localhost:8999", help="Dirección sin servicio para la prueba de caída")
    a = ap.parse_args()
    url = a.url.rstrip("/")
    if not esperar(url):
        log.error("El servicio %s no respondió en 30 s", url)
        raise SystemExit(f"El servicio {url} no responde")

    filas, detalle = [], []
    salud = requests.get(url + "/salud", timeout=5).json()
    for prueba, caso, metodo, ruta, cuerpo, codigo, cond in CASOS:
        r = getattr(requests, metodo)(url + ruta, json=cuerpo, timeout=10)
        j = r.json()
        ok = r.status_code == codigo and cond(j)
        filas.append((prueba, caso, codigo, r.status_code, "Cumple" if ok else "NO CUMPLE"))
        detalle.append((prueba, caso, cuerpo, r.status_code, j))

    # Servicio no disponible: se llama a una dirección sin servicio; el cliente identifica y registra el fallo
    try:
        requests.post(a.url_caida + "/predecir", json=VALIDO, timeout=3)
        resultado = "NO CUMPLE (respondió)"
        codigo_obtenido = "respuesta"
    except requests.RequestException as e:
        log.error("Servicio no disponible en %s: %s", a.url_caida, type(e).__name__)
        resultado, codigo_obtenido = "Cumple", f"{type(e).__name__} registrado"
    filas.append(("Servicio no disponible", f"Llamada a {a.url_caida} sin servicio", "error de conexión",
                  codigo_obtenido, resultado))

    ahora = datetime.now().strftime("%d-%m-%Y %H:%M")
    md = [f"# Evidencia de pruebas: {a.etiqueta}", "",
          f"Servicio: `{url}` | Fecha: {ahora} | Modelo {salud['version_modelo']}, umbral {salud['umbral']}, "
          f"sha256 {salud['sha256']}...", "",
          "| Prueba obligatoria | Caso | Código esperado | Código obtenido | Resultado |", "|---|---|---|---|---|"]
    md += [f"| {p} | {c} | {e} | {o} | {r} |" for p, c, e, o, r in filas]
    cumple = sum(f[4] == "Cumple" for f in filas)
    md += ["", f"**{cumple} de {len(filas)} casos cumplen.**", "", "## Solicitudes y respuestas", ""]
    for p, c, cuerpo, cod, j in detalle:
        md += [f"### {p}: {c}", "", "Solicitud:", "```json", json.dumps(cuerpo, ensure_ascii=False), "```",
               f"Respuesta (HTTP {cod}):", "```json", json.dumps(j, ensure_ascii=False, indent=2), "```", ""]
    (EVID / f"pruebas_{a.etiqueta}.md").write_text("\n".join(md), encoding="utf-8")
    for f in filas:
        print(f"{f[4]:10} | {f[0]} | {f[1]} | {f[3]}")
    print(f"\n{cumple} de {len(filas)} cumplen. Evidencia: evidencias/pruebas_{a.etiqueta}.md")


if __name__ == "__main__":
    main()
