"""Genera los secretos del servicio fuera del código (K-09, K-10): la clave del seudónimo y una clave de API por usuario.

Uso:
  uv run python scripts/crear_claves.py                       # usuarios de demostración, uno por rol
  uv run python scripts/crear_claves.py --usuario jl.gomez:jefatura --usuario d.rios:despacho

Escribe en secretos/ (carpeta excluida de git y de la imagen Docker):
  seudonimo.key            clave HMAC del seudónimo; no se rota sin migrar los registros (rotación anual, K-09)
  claves_api.json          lo que lee el servicio: usuario, rol y huella SHA-256 de cada clave (nunca la clave)
  claves_para_entregar.json  las claves en claro, para entregarlas a cada persona y BORRAR este archivo después
Si seudonimo.key ya existe no se reemplaza, para no perder la relación con los registros anteriores.
"""
import argparse
import json
import secrets
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from piloto.acceso import ROLES, huella  # noqa: E402

DEMO = ["despacho.demo:despacho", "jefatura.demo:jefatura", "auditoria.demo:auditoria"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--usuario", action="append", help="usuario:rol (rol en despacho, jefatura, auditoria)")
    ap.add_argument("--dir", default=str(RAIZ / "secretos"))
    a = ap.parse_args()
    destino = Path(a.dir)
    destino.mkdir(exist_ok=True)

    ruta_seud = destino / "seudonimo.key"
    if ruta_seud.exists():
        print(f"{ruta_seud.name} ya existe; se conserva")
    else:
        ruta_seud.write_text(secrets.token_hex(32), encoding="utf-8")
        print(f"{ruta_seud.name} creada (64 caracteres hexadecimales)")

    registradas, entregar = [], {}
    for item in a.usuario or DEMO:
        usuario, rol = item.split(":")
        if rol not in ROLES:
            raise SystemExit(f"Rol inválido: {rol}. Use uno de {ROLES}")
        clave = "pk_" + secrets.token_urlsafe(24)
        registradas.append({"usuario": usuario, "rol": rol, "sha256": huella(clave), "activa": True,
                            "emitida": date.today().isoformat()})
        entregar[usuario] = {"rol": rol, "clave": clave}

    (destino / "claves_api.json").write_text(json.dumps({"claves": registradas}, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
    (destino / "claves_para_entregar.json").write_text(json.dumps(entregar, ensure_ascii=False, indent=2),
                                                      encoding="utf-8")
    for u, d in entregar.items():
        print(f"{u:20} {d['rol']:10} clave en claves_para_entregar.json")
    print("Entregue cada clave a su dueño por un canal seguro y borre claves_para_entregar.json.")


if __name__ == "__main__":
    main()
