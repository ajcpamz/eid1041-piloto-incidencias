"""Copia diaria de los registros (K-07): verifica la cadena de cada archivo, lo copia a una carpeta con la fecha
y agrega una línea al manifiesto encadenada a la del día anterior.

Uso:  uv run python scripts/copiar_registros.py --origen registros --destino respaldo_registros
En producción el destino es almacenamiento de solo agregar de TI (K-14); aquí es una carpeta local.
Si alguna cadena está rota no copia nada y termina con error, para que el incidente se atienda primero.
"""
import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from piloto.registros import Registro, verificar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--origen", default=str(RAIZ / "registros"))
    ap.add_argument("--destino", default=str(RAIZ / "respaldo_registros"))
    a = ap.parse_args()
    origen, destino = Path(a.origen), Path(a.destino)
    archivos = sorted(origen.glob("*.jsonl"))
    revisados = [verificar(f) for f in archivos]
    rotos = [r for r in revisados if not r["integro"]]
    if rotos:
        for r in rotos:
            print(f"CADENA ROTA en {r['archivo']}, línea {r['rota_en_linea']}: {r['motivo']}")
        raise SystemExit(1)

    ahora = datetime.now()
    carpeta = destino / ahora.strftime("%Y-%m-%d_%H%M%S")
    carpeta.mkdir(parents=True)
    copias = {}
    for f, r in zip(archivos, revisados):
        shutil.copy2(f, carpeta / f.name)
        copias[f.name] = {"lineas": r["lineas"], "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    manifiesto = Registro(destino / "manifiesto.jsonl")
    fila = manifiesto.agregar({"fecha_hora": ahora.isoformat(timespec="seconds"), "carpeta": carpeta.name,
                               "archivos": copias})
    for nombre, c in copias.items():
        print(f"{nombre:20} {c['lineas']:6} líneas  sha256 {c['sha256'][:12]}")
    print(f"Copia en {carpeta}; manifiesto encadenado, huella {fila['huella'][:12]}")


if __name__ == "__main__":
    main()
