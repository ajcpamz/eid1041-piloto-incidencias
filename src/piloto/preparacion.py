"""Transformaciones y pipeline del modelo (mismas de la semana 9, celda 62 del notebook).

Esta clase debe poder importarse desde `piloto.preparacion` para que pickle recupere el modelo guardado.
"""
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Variables originales que recibe el modelo (las 8 del contrato de datos)
ENTRADA = ["fecha_despacho", "provincia", "producto", "unidades", "descuento_pct",
           "prioridad", "distancia_km", "dias_comprometidos"]
NUM = ["unidades", "distancia_km", "descuento_pct", "dias_comprometidos", "km_por_dia", "urgente_lejano"]
CAT = ["provincia", "producto", "prioridad", "dia_semana"]


class PrepararDespacho(BaseEstimator, TransformerMixin):
    """Imputa la distancia con la mediana de la provincia (aprendida en entrenamiento) y crea las variables derivadas."""

    def __init__(self, usar_dia=True):
        self.usar_dia = usar_dia

    def fit(self, X, y=None):
        self.mediana_prov_ = X.groupby("provincia").distancia_km.median()
        self.mediana_global_ = X.distancia_km.median()
        return self

    def transform(self, X):
        X = X.copy()
        X["distancia_km"] = X.distancia_km.fillna(X.provincia.map(self.mediana_prov_)).fillna(self.mediana_global_)
        X["km_por_dia"] = X.distancia_km / X.dias_comprometidos
        X["urgente_lejano"] = ((X.prioridad == "Urgente") & (X.distancia_km > 200)).astype(int)
        X["dia_semana"] = X.fecha_despacho.dt.dayofweek.astype(str) if self.usar_dia else "sin_dato"
        return X


def crear_pipeline(modelo) -> Pipeline:
    columnas = ColumnTransformer([
        ("num", Pipeline([("imputar", SimpleImputer(strategy="median")), ("escalar", StandardScaler())]), NUM),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CAT)])
    return Pipeline([("preparar", PrepararDespacho()), ("columnas", columnas), ("modelo", modelo)])


def a_dataframe(registros: list[dict]) -> pd.DataFrame:
    """Convierte registros del contrato de datos al formato que espera el pipeline."""
    df = pd.DataFrame(registros)[ENTRADA]
    df["fecha_despacho"] = pd.to_datetime(df.fecha_despacho)
    for c in ["unidades", "descuento_pct", "distancia_km"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("float")
    df["dias_comprometidos"] = df.dias_comprometidos.astype("int64")
    return df
