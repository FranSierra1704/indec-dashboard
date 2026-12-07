import os
import requests
from dotenv import load_dotenv

load_dotenv()                          # lee el .env
token = os.getenv("INDEC_TOKEN")

url = "https://api.indec.gob.ar/v1/ipc_nacional"
headers = {"Authorization": f"Bearer {token}"}

r = requests.get(url, headers=headers)

print("Status:", r.status_code)
print(r.text[:1000])                   # primeros 1000 caracteres

import pandas as pd

params = {
    "region": "eq.Nacional",
    "tipo_de_indicador": "eq.v_m",
    "limit": 1000,
    "offset": 0,
}
r = requests.get(url, headers=headers, params=params)
df = pd.DataFrame(r.json())
print(df.shape)
print(df["descripcion"].value_counts())

df = pd.DataFrame(r.json())
print(df.shape)     # cuántas filas y columnas
pd.set_option("display.max_columns", None)   # mostrar todas las columnas

print(df.columns.tolist())                    # nombres de las columnas
print(df["descripcion"].value_counts())       # qué rubros hay
print(df["region"].value_counts())            # qué regiones hay
print(df["tipo_de_indicador"].value_counts()) # qué tipos de indicador hay

def traer_todo(endpoint, filtros=None):
    url = f"https://api.indec.gob.ar/v1/{endpoint}"
    filas = []
    offset = 0
    while True:
        params = {"limit": 1000, "offset": offset, **(filtros or {})}
        r = requests.get(url, headers=headers, params=params)
        pagina = r.json()
        filas.extend(pagina)          # suma esta página a la lista
        if len(pagina) < 1000:        # última página: ya no hay más
            break
        offset += 1000                # siguiente página
    return pd.DataFrame(filas)

df_ipc = traer_todo("ipc_nacional",
                    {"region": "eq.Nacional", "tipo_de_indicador": "eq.v_m"})
print(df_ipc.shape)
print(df_ipc["periodo"].min(), df_ipc["periodo"].max())