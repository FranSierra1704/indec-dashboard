# 📊 Dashboard de indicadores económicos de Argentina

Tablero interactivo con los principales indicadores del INDEC: inflación, salarios, canasta básica, actividad económica, empleo y pobreza.

**Pregunta central:** ¿Como se comportaron las principales variables macroeconómicas en este año?

**Link para poder acceder:**
    https://indec-dashboard-n9ycdk4cf56pb9kp8opafl.streamlit.app/

## Qué muestra
- **KPIs:** última inflación mensual, variación de salarios y Canasta Básica Total.
- **Precios:** inflación mensual y evolución de la canasta básica.
- **Ingresos:** salarios vs. inflación, mes a mes.
- **Actividad:** EMAE original vs. desestacionalizado, y variación interanual.
- **Trabajo y pobreza:** desocupación, informalidad, pobreza e indigencia (EPH).

## Cómo funciona
1. `descargar_datos.py` se conecta a la API oficial del INDEC (autenticación JWT), filtra y pagina los datos, y los guarda en CSV.
2. `app.py` lee esos CSV y arma el tablero con Streamlit y Plotly.

## Tecnologías
Python · requests · pandas · Streamlit · Plotly · API del INDEC

## Qué aprendí
- Autenticarme en una API con token, guardado en `.env` y fuera del repo.
- Resolver la paginación (máximo 1000 filas por pedido) y filtrar desde la API.
- Detectar series mezcladas (índice vs. variación, original vs. desestacionalizada).
- Manejar datos con distinta frecuencia: mensual, trimestral y semestral.

## Cómo correrlo
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
Para actualizar los datos, creá un `.env` con `INDEC_TOKEN=tu_token` y corré `python descargar_datos.py`.

## Próximos pasos
- Actualización automática mensual con GitHub Actions.
- Agente con la API de Claude que responda preguntas sobre los datos.

---
Fuente de datos: INDEC (api.indec.gob.ar). Construido con asistencia de IA.
    
    
