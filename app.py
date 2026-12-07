import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Indicadores INDEC", layout="wide")
st.title("📊 Indicadores económicos de Argentina")
st.caption("Fuente: INDEC · api.indec.gob.ar")

def leer(archivo):
    df = pd.read_csv(f"datos/{archivo}")
    df["periodo"] = pd.to_datetime(df["periodo"].astype(str), format="%Y%m", errors="coerce")
    return df.sort_values("periodo")

ipc = leer("ipc.csv")
ipc = ipc[ipc["descripcion"] == "Nivel general"]

sal = leer("salarios.csv")
sal = sal[(sal["descripcion"] == "Nivel general") & (sal["tipo_de_indicador"] == "v_m")]

cbt = leer("canastas.csv")
cbt = cbt[(cbt["descripcion"] == "Canasta Basica Total") & (cbt["tipo_de_indicador"] == "CBT")]

# --- Fila de KPIs ---
k1, k2, k3 = st.columns(3)
k1.metric("Inflación mensual", f"{ipc['valor'].iloc[-1]}%",
          f"{ipc['valor'].iloc[-1] - ipc['valor'].iloc[-2]:.1f} pp", delta_color="inverse")
k2.metric("Salarios (var. mensual)", f"{sal['valor'].iloc[-1]}%",
          f"{sal['valor'].iloc[-1] - sal['valor'].iloc[-2]:.1f} pp")
k3.metric("Canasta Básica Total (adulto)", f"${cbt['valor'].iloc[-1]:,.0f}")

# --- Filtro de período ---
meses = st.slider("Meses a mostrar", 6, 60, 12)
desde = ipc["periodo"].max() - pd.DateOffset(months=meses)

def grafico(df, y, titulo, color=None):
    fig = px.line(df[df["periodo"] >= desde], x="periodo", y=y, color=color,
                  title=titulo, markers=True,
                  color_discrete_sequence=["#0072BB", "#F39200", "#5BA4D6"])
    fig.update_layout(xaxis_title="", yaxis_title="", legend_title="")
    st.plotly_chart(fig, use_container_width=True)

# --- Pestañas ---
t1, t2, t3, t4 = st.tabs(["Precios", "Ingresos", "Actividad", "Trabajo y pobreza"])

with t1:
    grafico(ipc, "valor", "Inflación mensual (%)")
    grafico(cbt, "valor", "Canasta Básica Total por adulto ($)")

with t2:
    comp = pd.merge(ipc[["periodo", "valor"]].rename(columns={"valor": "Inflación"}),
                    sal[["periodo", "valor"]].rename(columns={"valor": "Salarios"}),
                    on="periodo")
    grafico(comp, ["Inflación", "Salarios"], "Salarios vs. inflación (var. mensual %)")

with t3:
    emae = leer("emae.csv")

    niveles = emae[emae["tipo_de_indicador_descripcion"].isin(
        ["Índice serie original", "Índice serie desestacionalizada"])]
    grafico(niveles, "valor", "EMAE: nivel de actividad (base 2004=100)",
            color="tipo_de_indicador_descripcion")

    interanual = emae[emae["tipo_de_indicador_descripcion"] == "Var % interanual serie original"]
    grafico(interanual, "valor", "EMAE: variación interanual (%)")

with t4:
    trab = pd.read_csv("datos/trabajo.csv")
    trab["fecha"] = pd.to_datetime(trab["anio"].astype(str) + "-" + (trab["trimestre"] * 3).astype(str) + "-01")

    pob = pd.read_csv("datos/pobreza.csv")
    pob["fecha"] = pd.to_datetime(pob["anio"].astype(str) + "-" + (pob["semestre"] * 6).astype(str) + "-01")

    area = "T_31_A"   # Total 31 aglomerados urbanos
    st.caption("Total 31 aglomerados urbanos (EPH)")

    etiquetas = {
        "tasa_de_desocupacion": "Desocupación",
        "tasa_de_empleo_informal": "Informalidad",
        "tasa_pobreza_personas": "Pobreza",
        "tasa_indigencia_personas": "Indigencia",
    }

    def nombres(fig):
        fig.for_each_trace(lambda tr: tr.update(name=etiquetas[tr.name]))
        fig.update_layout(xaxis_title="", yaxis_title="", legend_title="")

    # Gráfico 1: desocupación e informalidad
    t = trab[trab["area_geografica_nom"] == area].sort_values("fecha")
    fig1 = px.line(t, x="fecha",
                   y=["tasa_de_desocupacion", "tasa_de_empleo_informal"],
                   title="Desocupación e informalidad (%)", markers=True,
                   color_discrete_sequence=["#0072BB", "#F39200"])
    nombres(fig1)
    st.plotly_chart(fig1, use_container_width=True)

    # Gráfico 2: pobreza e indigencia
    p = pob[pob["area_geografica_nom"] == area].sort_values("fecha")
    fig2 = px.bar(p, x="fecha",
                  y=["tasa_pobreza_personas", "tasa_indigencia_personas"],
                  barmode="group", title="Pobreza e indigencia (% de personas)",
                  color_discrete_sequence=["#0072BB", "#F39200"])
    nombres(fig2)
    st.plotly_chart(fig2, use_container_width=True)