# 📊 Dashboard de indicadores económicos de Argentina

**¿Cómo evolucionan los principales indicadores económicos de Argentina?** El tablero reúne datos oficiales del INDEC sobre precios, ingresos, actividad, empleo y pobreza, y compara sus cambios según la frecuencia de cada serie.

[Ver el tablero en vivo](https://indec-dashboard-n9ycdk4cf56pb9kp8opafl.streamlit.app/)

## Qué muestra

- **Precios e ingresos:** IPC y salarios mes a mes; acumulados del IPC y salarios comparados con el mismo tramo del año anterior.
- **Actividad:** EMAE mensual y PBI real trimestral; sus comparaciones acumuladas respetan la frecuencia de cada serie.
- **Trabajo y pobreza:** desocupación e informalidad trimestrales; pobreza e indigencia semestrales, para los 31 aglomerados urbanos.
- **Canasta básica:** evolución mensual de la Canasta Básica Total por adulto equivalente.

## Cómo funciona

API del INDEC + Excel oficial de PBI → descargar_datos.py → CSV → app.py (Streamlit + Plotly)

El descargador consulta la API con paginación y guarda los datos en CSV. GitHub Actions intenta actualizar esos archivos el día 20 de cada mes. La app lee los CSV publicados; no llama a la API en cada visita.

## Qué demuestra

- Consumo de una API con token, paginación, manejo de duplicados y guardado de credenciales fuera del código.
- Integración de indicadores con frecuencias y unidades distintas, con comparaciones calculadas desde los datos.
- Automatización de la descarga mensual con GitHub Actions.

## Tecnologías

Python · requests · pandas · Streamlit · Plotly · GitHub Actions

## Correrlo localmente

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
~~~

La app usa los CSV incluidos. Para volver a descargarlos localmente, creá un archivo .env con INDEC_TOKEN=tu_token y ejecutá python descargar_datos.py. No subas el token al repositorio.

**Fuente:** [INDEC](https://www.indec.gob.ar/), API de indicadores y cuadro oficial trimestral de PBI.
