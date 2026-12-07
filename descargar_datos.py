import os
import requests
import pandas as pd
from dotenv import load_dotenv

def traer_todo(endpoint, filtros=None):
    url = f"https://api.indec.gob.ar/v1/{endpoint}"
    filas = []
    offset = 0
    while True:
        params = {"limit": 1000, "offset": offset, **(filtros or {})}
        r = requests.get(url, headers=headers, params=params)
        pagina = r.json()
        filas.extend(pagina)
        if len(pagina) < 1000:
            break
        offset += 1000
    return pd.DataFrame(filas)

load_dotenv()
headers = {"Authorization": f"Bearer {os.getenv('INDEC_TOKEN')}"}

# aquí pegás tu función traer_todo (igual que antes)

os.makedirs("datos", exist_ok=True)   # crea la carpeta "datos" si no existe

# df_ipc = traer_todo("ipc_nacional",
#                     {"region": "eq.Nacional", "tipo_de_indicador": "eq.v_m"})
# df_ipc.to_csv("datos/ipc.csv", index=False)
# print("IPC:", df_ipc.shape)

endpoints = {
    "salarios": "indice_salarios",
    "canastas": "valorizacion_canastas_cba_cbt",
    "emae": "estimador-mensual-de-actividad-economica-nivel-general",
    "trabajo": "mercado_trabajo_eph",
    "pobreza": "pobreza_eph",
}

for nombre, endpoint in endpoints.items():
    df = traer_todo(endpoint)
    df.to_csv(f"datos/{nombre}.csv", index=False)
    print(nombre, df.shape)