"""Lista de respaldo cuando el servicio no responde en la ventana de planificación (6:00 a 6:30).

Aplica la regla de dos condiciones del plan de la semana 10, sin modelo:
  intervenir si la distancia es mayor que 200 km, o si el despacho es urgente y va al interior (fuera de Panamá).
En la prueba de la semana 9 esta regla detectó 5 de 8 incidencias con 17 marcados (el modelo, 8 de 8 con 26):
es peor que el modelo, pero mejor que no intervenir, y no depende del servicio.

Uso:  uv run python scripts/respaldo_manual.py lote_del_dia.json --salida lista_respaldo.csv
El archivo de entrada es el mismo JSON que se envía a /predecir/lote ({"despachos": [...]}) o un CSV con las
mismas columnas. La lista sale marcada como RESPALDO: cada caso marcado igual requiere la decisión de la jefatura.
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path


def marcar(d: dict) -> tuple[bool, str]:
    try:
        dist = float(d.get("distancia_km") or 0)
    except ValueError:
        dist = 0
    urgente = str(d.get("prioridad", "")).strip().lower() == "urgente"
    interior = str(d.get("provincia", "")).strip().lower() not in ("panamá", "panama")
    if dist > 200:
        return True, f"Distancia {dist:g} km (más de 200)"
    if urgente and interior:
        return True, f"Urgente al interior ({d.get('provincia')})"
    if not d.get("distancia_km"):
        return True, "Sin distancia: revisar a mano"
    return False, "Despachar según lo planificado"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada")
    ap.add_argument("--salida", default="lista_respaldo.csv")
    a = ap.parse_args()
    ruta = Path(a.entrada)
    if ruta.suffix.lower() == ".json":
        despachos = json.loads(ruta.read_text(encoding="utf-8"))["despachos"]
    else:
        with open(ruta, encoding="utf-8-sig") as f:
            despachos = list(csv.DictReader(f))
    filas = []
    for d in despachos:
        m, motivo = marcar(d)
        filas.append({"id_despacho": d.get("id_despacho"), "provincia": d.get("provincia"), "prioridad": d.get("prioridad"),
                      "distancia_km": d.get("distancia_km"), "intervenir": "SÍ" if m else "no", "motivo": motivo,
                      "origen": "RESPALDO MANUAL (servicio no disponible)",
                      "generada": datetime.now().isoformat(timespec="minutes")})
    with open(a.salida, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    marcados = sum(f["intervenir"] == "SÍ" for f in filas)
    print(f"Lista de respaldo en {a.salida}")
    print(f"{marcados} de {len(filas)} despachos marcados con la regla de respaldo; cada uno requiere decisión de la jefatura")


if __name__ == "__main__":
    main()
