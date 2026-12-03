"""Limpieza del archivo de la empresa: pasos L1 a L8 de la semana 9, sin cambios de criterio."""
import numpy as np
import pandas as pd

MAPA_PROVINCIA = {"panama oeste": "Panamá Oeste"}


def limpiar(crudo: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Devuelve el archivo limpio y la bitácora de pasos aplicados."""
    bitacora = []

    def registrar(cod, accion, filas):
        bitacora.append({"codigo": cod, "accion": accion, "registros_afectados": int(filas)})

    df = crudo.copy().rename(columns={"precio_unitario_b/.": "precio_unitario_bal"})
    registrar("L1", "Renombrar precio_unitario_b/. a precio_unitario_bal", 0)

    ids_dup = df.loc[df.duplicated(), "id_transaccion"].tolist()
    df = df.drop_duplicates().reset_index(drop=True)
    registrar("L2", f"Eliminar duplicados exactos {ids_dup}", len(ids_dup))

    antes = df.provincia.copy()
    df["provincia"] = df.provincia.str.strip().apply(lambda s: MAPA_PROVINCIA.get(s.lower(), s))
    registrar("L3", "Normalizar provincia (espacios, mayúsculas, tilde)", (antes != df.provincia).sum())

    for c in ["categoria", "producto", "prioridad"]:
        df[c] = df[c].str.strip()
    df["fecha_despacho"] = pd.to_datetime(df.fecha_despacho, format="%Y-%m-%d")
    registrar("L4", "Convertir fecha_despacho a fecha y recortar espacios en texto", 0)

    df["flag_descuento_anomalo"] = df.descuento_pct > 100
    df.loc[df.flag_descuento_anomalo, "descuento_pct"] = np.nan
    registrar("L5", "Descuento 105 % (fuera de dominio) a nulo, con bandera", df.flag_descuento_anomalo.sum())

    df["flag_unidades_anomala"] = df.unidades > 200
    df["unidades"] = df.unidades.astype("float")
    df.loc[df.flag_unidades_anomala, "unidades"] = np.nan
    registrar("L6", "Unidades 1 250 a nulo, con bandera", df.flag_unidades_anomala.sum())

    df["flag_descuento_nulo"] = df.descuento_pct.isna()
    df["flag_distancia_nula"] = df.distancia_km.isna()
    registrar("L7", "Marcar nulos de descuento y distancia; se imputan dentro del pipeline",
              df.flag_descuento_nulo.sum() + df.flag_distancia_nula.sum())

    registrar("L8", "dias_entrega se conserva solo para auditoría; excluida de predictores por fuga", len(df))

    assert df.id_transaccion.is_unique
    assert df.provincia.nunique() == 8
    assert df.descuento_pct.dropna().between(0, 100).all()
    assert df.unidades.dropna().max() <= 200
    return df, bitacora
