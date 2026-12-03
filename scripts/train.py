"""Entrena el modelo de la semana 9 desde el archivo original y lo guarda con pickle.

Uso:  uv run python scripts/train.py
Lee datos/Datos_Empresariales.csv, aplica la limpieza L1-L8, repite la búsqueda de la regresión logística,
comprueba que da los mismos resultados de la semana 9 y guarda modelo/modelo_incidencias.bin y modelo/metadatos.json.
"""
import hashlib
import json
import pickle
import platform
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from piloto.limpieza import limpiar  # noqa: E402
from piloto.preparacion import CAT, ENTRADA, NUM, crear_pipeline  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)
SEMILLA = 42
UMBRAL = 0.40          # elegido por costo en validación (semana 9, fase 6)
C_FN, C_INT = 120.0, 18.0
# Versión del MODELO, independiente de la del servicio. Solo cambia si cambian los datos, las variables, los
# hiperparámetros o el umbral, con la solicitud de cambio aprobada por la jefatura de logística (ver README).
# Antes estaba atada a la versión del servicio y el archivo cambiaba de huella sin que cambiara el modelo.
VERSION_MODELO = "1.0.0"
DATOS, MODELO = RAIZ / "datos", RAIZ / "modelo"


def metricas(y, prob, umbral):
    yh = (prob >= umbral).astype(int)
    vn, fp, fn, vp = confusion_matrix(y, yh).ravel()
    return {"umbral": umbral, "exactitud": round(accuracy_score(y, yh), 4),
            "precision": round(precision_score(y, yh, zero_division=0), 4), "recall": round(recall_score(y, yh), 4),
            "f1": round(f1_score(y, yh, zero_division=0), 4), "balanced_accuracy": round(balanced_accuracy_score(y, yh), 4),
            "auc_roc": round(roc_auc_score(y, prob), 4), "VP": int(vp), "FP": int(fp), "FN": int(fn), "VN": int(vn),
            "costo_por_despacho": round((fn * C_FN + (vp + fp) * C_INT) / len(y), 2)}


def main():
    # 1. Datos: original -> limpio (y se comprueba que coincide con el archivo limpio de la semana 9)
    crudo = pd.read_csv(DATOS / "Datos_Empresariales.csv", encoding="utf-8")
    datos, bitacora = limpiar(crudo)
    s9 = pd.read_csv(DATOS / "Datos_Limpios.csv", encoding="utf-8-sig", parse_dates=["fecha_despacho"])
    pd.testing.assert_frame_equal(datos.reset_index(drop=True), s9, check_dtype=False)
    print(f"Limpieza: {len(crudo)} filas originales -> {len(datos)} limpias (igual al archivo de la semana 9)")

    # 2. Partición cronológica 70/15/15 por días completos
    datos = datos.sort_values(["fecha_despacho", "id_transaccion"]).reset_index(drop=True)
    dias = datos.fecha_despacho.drop_duplicates().reset_index(drop=True)
    corte_val, corte_prueba = dias[int(len(dias) * .70)], dias[int(len(dias) * .85)]
    m_tr = datos.fecha_despacho < corte_val
    m_tv = datos.fecha_despacho < corte_prueba
    m_te = ~m_tv
    X, y = datos[ENTRADA], datos.incidencia

    # 3. Búsqueda de hiperparámetros, igual a la semana 9
    g = GridSearchCV(crear_pipeline(LogisticRegression(class_weight="balanced", max_iter=5000)),
                     {"preparar__usar_dia": [True, False], "modelo__C": [0.01, 0.03, 0.1, 0.3, 1, 3]},
                     cv=TimeSeriesSplit(n_splits=4), scoring="balanced_accuracy").fit(X[m_tr], y[m_tr])
    print("Mejores parámetros:", g.best_params_, "| BA en CV:", round(g.best_score_, 4))
    assert g.best_params_ == {"modelo__C": 0.03, "preparar__usar_dia": True}, "No coincide con la semana 9"

    # 4. Modelo final: entrenamiento + validación; la prueba se usa solo para comprobar
    final = sklearn.base.clone(g.best_estimator_).fit(X[m_tv], y[m_tv])
    prob = final.predict_proba(X[m_te])[:, 1]
    prueba = {"umbral_0.50": metricas(y[m_te], prob, 0.50), f"umbral_{UMBRAL:.2f}": metricas(y[m_te], prob, UMBRAL)}
    m40 = prueba[f"umbral_{UMBRAL:.2f}"]
    print(f"Prueba con umbral {UMBRAL}: VP {m40['VP']}, FP {m40['FP']}, FN {m40['FN']}, VN {m40['VN']}, "
          f"costo B/. {m40['costo_por_despacho']} por despacho")
    assert (m40["VP"], m40["FP"], m40["FN"], m40["VN"]) == (8, 18, 0, 19), "La matriz no coincide con la semana 9"

    # 5. Persistencia con pickle + metadatos con la huella del archivo (control C-07)
    MODELO.mkdir(exist_ok=True)
    ruta_bin = MODELO / "modelo_incidencias.bin"
    with open(ruta_bin, "wb") as f:
        pickle.dump({"pipeline": final, "umbral": UMBRAL, "version": VERSION_MODELO}, f)
    huella = hashlib.sha256(ruta_bin.read_bytes()).hexdigest()

    rango_prov = datos.groupby("provincia").distancia_km.agg(["min", "max"]).round(0)
    meta = {
        "version_modelo": VERSION_MODELO,
        "modelo": "Regresión logística (C = 0.03, class_weight balanced) con día de la semana",
        "umbral": UMBRAL,
        "sha256": huella,
        "entrenado_con": {"desde": str(datos.fecha_despacho[m_tv].min().date()),
                          "hasta": str(datos.fecha_despacho[m_tv].max().date()), "despachos": int(m_tv.sum()),
                          "incidencias": int(y[m_tv].sum())},
        "prueba": {"desde": str(corte_prueba.date()), "hasta": str(datos.fecha_despacho.max().date()),
                   "despachos": int(m_te.sum()), "incidencias": int(y[m_te].sum()), **prueba},
        "variables_entrada": ENTRADA, "variables_numericas": NUM, "variables_categoricas": CAT,
        "dominio": {"provincias": sorted(datos.provincia.unique().tolist()),
                    "productos": sorted(datos.producto.unique().tolist()),
                    "prioridades": sorted(datos.prioridad.unique().tolist()),
                    "distancia_por_provincia": {p: [float(r["min"]), float(r["max"])] for p, r in rango_prov.iterrows()}},
        "versiones": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
                      "scikit-learn": sklearn.__version__},
        "semilla": SEMILLA,
        "fecha_entrenamiento": pd.Timestamp.now().isoformat(timespec="seconds"),
    }
    (MODELO / "metadatos.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame(bitacora).to_csv(MODELO / "bitacora_limpieza.csv", index=False, encoding="utf-8-sig")
    print(f"Guardado {ruta_bin.relative_to(RAIZ)} ({ruta_bin.stat().st_size / 1024:.1f} KB), sha256 {huella[:16]}...")


if __name__ == "__main__":
    main()
