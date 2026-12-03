"""Predicción desde la línea de comandos, sin levantar la API.

Uso:
  uv run python scripts/predict.py                      # usa el despacho de ejemplo
  uv run python scripts/predict.py despacho.json        # un despacho o una lista de despachos en JSON
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from pydantic import ValidationError  # noqa: E402

from piloto.contrato import EJEMPLO, Despacho  # noqa: E402
from piloto.modelo import ServicioModelo  # noqa: E402


def main():
    datos = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else EJEMPLO
    datos = datos if isinstance(datos, list) else [datos]
    try:
        despachos = [Despacho.model_validate(d) for d in datos]
    except ValidationError as e:
        print("Rechazado por el contrato de datos:\n", e)
        sys.exit(2)
    servicio = ServicioModelo(RAIZ / "modelo", RAIZ / "registros")
    servicio.cargar()
    if not servicio.disponible:
        print("Modelo no disponible:", servicio.error)
        sys.exit(3)
    for r in servicio.evaluar(despachos):
        print(json.dumps(r.model_dump(mode="json"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
