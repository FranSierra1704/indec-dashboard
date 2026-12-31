import os
import re
from io import BytesIO
from urllib.parse import urljoin

import pandas as pd
import requests
from dotenv import load_dotenv

INDEC_PAGE_PBI = "https://www.indec.gob.ar/Nivel4/Tema/3/9/47"


def traer_todo(endpoint, filtros=None):
    url = f"https://api.indec.gob.ar/v1/{endpoint}"
    filas = []
    offset = 0
    while True:
        params = {"limit": 1000, "offset": offset, **(filtros or {})}
        r = requests.get(url, headers=headers, params=params, timeout=60)
        r.raise_for_status()
        pagina = r.json()
        filas.extend(pagina)
        if len(pagina) < 1000:
            break
        offset += 1000
    return pd.DataFrame(filas)


def descargar_pbi():
    """Lee el último cuadro trimestral de oferta y demanda publicado por INDEC."""
    pagina = requests.get(INDEC_PAGE_PBI, timeout=60)
    pagina.raise_for_status()
    enlaces = re.findall(r'href=["\']([^"\']*sh_oferta_demanda_[^"\']*\.xls)["\']', pagina.text, flags=re.I)
    enlaces = [urljoin(INDEC_PAGE_PBI, enlace) for enlace in enlaces if "desest" not in enlace.lower()]
    if not enlaces:
        raise RuntimeError("No se encontró el Excel trimestral de PBI en la página del INDEC.")

    def clave(enlace):
        m = re.search(r"_(\d{1,2})_(\d{2,4})\.xls$", enlace, flags=re.I)
        if not m:
            return (0, 0)
        mes, anio = int(m.group(1)), int(m.group(2))
        return (anio if anio > 99 else 2000 + anio, mes)

    url = max(enlaces, key=clave)
    archivo = requests.get(url, timeout=120)
    archivo.raise_for_status()
    cuadro = pd.read_excel(BytesIO(archivo.content), sheet_name="cuadro 1", header=None, engine="xlrd")
    filas_pbi = cuadro[cuadro.iloc[:, 0].astype(str).str.strip().eq("B1b")]
    if filas_pbi.empty:
        raise RuntimeError("No se encontró la fila Producto Interno Bruto (B1b) en el Excel del INDEC.")
    fila = filas_pbi.iloc[0]
    anio = None
    datos = []
    for columna in range(2, cuadro.shape[1]):
        encabezado_anio = cuadro.iloc[3, columna]
        if pd.notna(encabezado_anio):
            match_anio = re.search(r"\b(19|20)\d{2}\b", str(encabezado_anio))
            if match_anio:
                anio = int(match_anio.group(0))
        encabezado_trimestre = str(cuadro.iloc[4, columna])
        match_trimestre = re.search(r"([1-4]).*trimestre", encabezado_trimestre, flags=re.I)
        valor = pd.to_numeric(fila.iloc[columna], errors="coerce")
        if anio and match_trimestre and pd.notna(valor):
            trimestre = int(match_trimestre.group(1))
            datos.append({
                "anio": anio,
                "trimestre": trimestre,
                "periodo": f"{anio}T{trimestre}",
                "pbi_millones_precios_2004": float(valor),
            })
    df = pd.DataFrame(datos).drop_duplicates(["anio", "trimestre"]).sort_values(["anio", "trimestre"])
    if df.empty:
        raise RuntimeError("El Excel del INDEC no produjo observaciones trimestrales de PBI.")
    df.to_csv("datos/pbi.csv", index=False)
    print("pbi:", df.shape, "fuente:", url)


load_dotenv()
headers = {"Authorization": f"Bearer {os.getenv('INDEC_TOKEN', '').strip()}"}
os.makedirs("datos", exist_ok=True)

df_ipc = traer_todo("ipc_nacional", {"region": "eq.Nacional", "tipo_de_indicador": "eq.v_m"}).drop_duplicates()
df_ipc.to_csv("datos/ipc.csv", index=False)
print("IPC:", df_ipc.shape)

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

descargar_pbi()
