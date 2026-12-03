"""Monitoreo diario y semanal del piloto (condición D1 del memorando; indicadores del expediente de la semana 12).

Lee los registros del servicio y, si existe, el archivo de resultados cerrados (despachos ya entregados, con o sin
incidencia), y compara cada indicador con su umbral de alerta. Termina con código 2 si hay alguna alerta, para que
la tarea programada avise a TI y a la jefatura.

Uso:
  uv run python scripts/monitoreo.py --registros registros --resultados cerrados.csv \
      --clave secretos/seudonimo.key --desde 2026-12-01
cerrados.csv tiene columnas id_despacho, incidencia (1 o 0). El identificador se convierte con la misma clave HMAC
del servicio para cruzarlo con los registros seudonimizados; la clave no sale del equipo.
"""
import argparse
import csv
import hashlib
import hmac
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from piloto.registros import verificar  # noqa: E402

RECALL_MIN, CERRADAS_MIN = 0.60, 5
MARCADOS = (0.40, 0.75)
RECHAZOS_MAX = 0.10


def leer(ruta: Path) -> list[dict]:
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()] if ruta.exists() else []


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--registros", default="registros")
    ap.add_argument("--resultados")
    ap.add_argument("--clave", default="secretos/seudonimo.key")
    ap.add_argument("--desde", default="0000-00-00", help="Solo registros desde esta fecha (AAAA-MM-DD)")
    a = ap.parse_args()
    reg = Path(a.registros)
    alertas, lineas = [], []

    def indicador(nombre, valor, ok, detalle):
        (lineas if ok else alertas).append(f"{'OK    ' if ok else 'ALERTA'} {nombre}: {valor} ({detalle})")

    # 1. Integridad de los registros (K-07)
    for f in sorted(reg.glob("*.jsonl")):
        v = verificar(f)
        indicador(f"cadena {f.name}", "íntegra" if v["integro"] else f"rota en la línea {v['rota_en_linea']}",
                  v["integro"], f"{v['lineas']} líneas")

    pred = [p for p in leer(reg / "predicciones.jsonl") if str(p["fecha_hora"]) >= a.desde]
    fallos = [f for f in leer(reg / "fallos.jsonl") if str(f["fecha_hora"]) >= a.desde]
    dec = {d["id_prediccion"] for d in leer(reg / "decisiones.jsonl")}
    ultimo = {}                                   # la última predicción de cada despacho es la que se usó para decidir
    for p in pred:
        ultimo[p["id_seudonimo"] or p["id_prediccion"]] = p
    vigentes = list(ultimo.values())

    # 2. Tasa de marcados (40 % a 75 %)
    if vigentes:
        marc = sum(p["requiere_decision"] for p in vigentes) / len(vigentes)
        indicador("tasa de marcados", f"{marc:.0%}", MARCADOS[0] <= marc <= MARCADOS[1], f"{len(vigentes)} despachos, meta 40 % a 75 %")
    # 3. Rechazos del contrato (menos de 10 %)
    rech = sum(f.get("rechazados", 1) for f in fallos if f["tipo"] == "rechazo_validacion")
    total = len(pred) + rech
    if total:
        indicador("rechazos del contrato", f"{rech / total:.1%}", rech / total <= RECHAZOS_MAX, f"{rech} de {total}, alerta sobre 10 %")
    for f in fallos:
        if f["tipo"] in ("lote_rechazado", "aviso_lote") and not f.get("publicar_lista", False):
            alertas.append(f"ALERTA lote del {str(f['fecha_hora'])[:16]}: {f.get('avisos') or 'lote rechazado por el contrato'}")
    # 4. Casos de alto riesgo con decisión registrada (meta 100 %)
    req = [p for p in vigentes if p["requiere_decision"]]
    if req:
        con = sum(p["id_prediccion"] in dec for p in req)
        indicador("casos con decisión registrada", f"{con} de {len(req)}", con == len(req), "meta 100 %")
    # 5. Recall sobre incidencias cerradas (0.60 o más con 5 o más cerradas)
    if a.resultados:
        clave = Path(a.clave).read_text(encoding="utf-8").strip().encode()
        seud = lambda i: hmac.new(clave, i.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
        with open(a.resultados, encoding="utf-8-sig") as f:
            cerrados = {seud(r["id_despacho"]): int(r["incidencia"]) for r in csv.DictReader(f)}
        inc = [ultimo[s] for s, v in cerrados.items() if v == 1 and s in ultimo]
        if len(inc) >= CERRADAS_MIN:
            vp = sum(p["requiere_decision"] for p in inc)
            indicador("recall sobre incidencias cerradas", f"{vp / len(inc):.2f} ({vp} de {len(inc)})",
                      vp / len(inc) >= RECALL_MIN, "alerta bajo 0.60: revisar el modelo y aplicar el playbook")
        else:
            lineas.append(f"INFO   recall: solo {len(inc)} incidencias cerradas; se mide con 5 o más")

    for l in lineas + alertas:
        print(l)
    print(f"{len(alertas)} alertas" if alertas else "Sin alertas")
    sys.exit(2 if alertas else 0)


if __name__ == "__main__":
    main()
