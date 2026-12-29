import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Indicadores INDEC", layout="wide")
st.title("Indicadores económicos de Argentina")
st.caption("Fuente: INDEC · api.indec.gob.ar · mensual, salvo que se indique otra frecuencia")


def leer(archivo):
    df = pd.read_csv(f"datos/{archivo}")
    df["periodo"] = pd.to_datetime(df["periodo"].astype(str), format="%Y%m", errors="coerce")
    return df.sort_values("periodo")


def periodo_mensual(df):
    return df["periodo"].iloc[-1].strftime("%m/%Y")


def variacion_reciente(df, columna):
    valores = df[columna].dropna()
    if len(valores) < 2:
        return "sin comparación previa"
    cambio = float(valores.iloc[-1] - valores.iloc[-2])
    if abs(cambio) < 0.05:
        return "se mantuvo"
    return "subió" if cambio > 0 else "bajó"


ipc = leer("ipc.csv")
ipc = ipc[ipc["codigo"] == "0"]

sal = leer("salarios.csv")
sal = sal[(sal["descripcion"] == "Nivel general") & (sal["tipo_de_indicador"] == "v_m")]

cbt = leer("canastas.csv")
cbt = cbt[(cbt["descripcion"] == "Canasta Basica Total") & (cbt["tipo_de_indicador"] == "CBT")]

# La comparación se alinea por mes para evitar contrastar períodos distintos.
comp = pd.merge(
    ipc[["periodo", "valor"]].rename(columns={"valor": "Inflación"}),
    sal[["periodo", "valor"]].rename(columns={"valor": "Salarios"}),
    on="periodo",
).sort_values("periodo")
ultimo = comp.iloc[-1]
brecha = float(ultimo["Salarios"] - ultimo["Inflación"])
mes_comun = ultimo["periodo"].strftime("%m/%Y")

if brecha > 0:
    respuesta = "Sí: los salarios le ganaron a la inflación ese mes."
elif brecha < 0:
    respuesta = "No: los salarios quedaron por debajo de la inflación ese mes."
else:
    respuesta = "Empataron: salarios e inflación variaron lo mismo ese mes."

with st.container(border=True):
    st.subheader("¿Le ganan los salarios a la inflación?")
    st.markdown(f"### {respuesta}")
    st.write(
        f"En {mes_comun}, los salarios variaron **{ultimo['Salarios']:.2f}%** "
        f"y los precios **{ultimo['Inflación']:.2f}%**: una diferencia de "
        f"**{brecha:+.2f} puntos porcentuales**. Es una comparación mensual y nominal."
    )

# --- Indicadores de contexto ---
k1, k2, k3 = st.columns(3)
k1.metric(
    f"Inflación · {periodo_mensual(ipc)}",
    f"{ipc['valor'].iloc[-1]:.2f}%",
    f"{ipc['valor'].iloc[-1] - ipc['valor'].iloc[-2]:.1f} pp",
    delta_color="inverse",
)
k2.metric(
    f"Salarios · {periodo_mensual(sal)}",
    f"{sal['valor'].iloc[-1]:.2f}%",
    f"{sal['valor'].iloc[-1] - sal['valor'].iloc[-2]:.1f} pp",
)
k3.metric(f"Canasta básica total por adulto · {periodo_mensual(cbt)}", f"${cbt['valor'].iloc[-1]:,.0f}")
st.caption("Los períodos de cada indicador aparecen en su etiqueta; salarios e inflación pueden publicarse en meses distintos.")

# El control conserva su alcance original: gráficos de series mensuales.
meses = st.slider("Meses a mostrar en los gráficos mensuales", 6, 60, 12)
desde = ipc["periodo"].max() - pd.DateOffset(months=meses)


def grafico_mensual(df, y, titulo, color=None, porcentaje=True):
    fig = px.line(
        df[df["periodo"] >= desde],
        x="periodo",
        y=y,
        color=color,
        title=titulo,
        markers=True,
        color_discrete_sequence=["#0072BB", "#F39200", "#5BA4D6"],
    )
    fig.update_layout(
        xaxis_title="",
        yaxis_title="",
        legend_title="",
        height=360,
        margin=dict(l=12, r=12, t=72, b=12),
        legend=dict(orientation="h", y=1.12, x=0),
    )
    fig.update_xaxes(tickformat="%b\n%Y", automargin=True)
    if porcentaje:
        fig.update_yaxes(ticksuffix="%", automargin=True)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# --- Pestañas ---
t1, t2, t3, t4 = st.tabs(["Precios", "Ingresos", "Actividad", "Trabajo y pobreza"])

with t1:
    ultimo_ipc = ipc.iloc[-1]
    grafico_mensual(
        ipc,
        "valor",
        f"La inflación mensual fue {ultimo_ipc['valor']:.2f}% en {periodo_mensual(ipc)}",
    )
    ultimo_cbt = cbt.iloc[-1]
    grafico_mensual(
        cbt,
        "valor",
        f"La canasta básica total por adulto llegó a ${ultimo_cbt['valor']:,.0f} en {periodo_mensual(cbt)}",
        porcentaje=False,
    )

with t2:
    if brecha > 0:
        titulo_comparacion = f"En {mes_comun}, los salarios superaron a la inflación por {brecha:.2f} pp"
    elif brecha < 0:
        titulo_comparacion = f"En {mes_comun}, los salarios quedaron {abs(brecha):.2f} pp debajo de la inflación"
    else:
        titulo_comparacion = f"En {mes_comun}, salarios e inflación variaron lo mismo"
    grafico_mensual(
        comp,
        ["Inflación", "Salarios"],
        titulo_comparacion,
    )

with t3:
    emae = leer("emae.csv")
    niveles = emae[emae["tipo_de_indicador_descripcion"].isin(
        ["Índice serie original", "Índice serie desestacionalizada"]
    )]
    ultimo_nivel = niveles[niveles["tipo_de_indicador_descripcion"] == "Índice serie desestacionalizada"].iloc[-1]
    grafico_mensual(
        niveles,
        "valor",
        f"El nivel desestacionalizado del EMAE llegó a {ultimo_nivel['valor']:.1f} en {periodo_mensual(niveles[niveles['tipo_de_indicador_descripcion'] == 'Índice serie desestacionalizada'])}",
        color="tipo_de_indicador_descripcion",
        porcentaje=False,
    )

    interanual = emae[emae["tipo_de_indicador_descripcion"] == "Var % interanual serie original"]
    ultimo_interanual = interanual.iloc[-1]
    grafico_mensual(
        interanual,
        "valor",
        f"El EMAE varió {ultimo_interanual['valor']:.1f}% interanual en {periodo_mensual(interanual)}",
    )

with t4:
    area = "T_31_A"  # Total 31 aglomerados urbanos

    trab = pd.read_csv("datos/trabajo.csv")
    trab["fecha"] = pd.to_datetime(
        trab["anio"].astype(str) + "-" + (trab["trimestre"] * 3).astype(str) + "-01"
    )
    t = trab[trab["area_geografica_nom"] == area].sort_values("fecha")
    ultimo_trab = t.iloc[-1]
    periodo_trab = f"T{int(ultimo_trab['trimestre'])} de {int(ultimo_trab['anio'])}"

    pob = pd.read_csv("datos/pobreza.csv")
    pob["fecha"] = pd.to_datetime(
        pob["anio"].astype(str) + "-" + (pob["semestre"] * 6).astype(str) + "-01"
    )
    p = pob[pob["area_geografica_nom"] == area].sort_values("fecha")
    ultimo_pob = p.iloc[-1]
    periodo_pob = f"S{int(ultimo_pob['semestre'])} de {int(ultimo_pob['anio'])}"

    st.caption("Total de 31 aglomerados urbanos · Encuesta Permanente de Hogares (EPH)")

    st.subheader("Trabajo: desocupación e informalidad")
    st.caption(f"Datos trimestrales · último período: {periodo_trab} · cada tasa usa su población de referencia")
    m1, m2 = st.columns(2)
    m1.metric("Desocupación", f"{ultimo_trab['tasa_de_desocupacion']:.1f}%")
    m2.metric("Empleo informal", f"{ultimo_trab['tasa_de_empleo_informal']:.1f}%")

    etiqueta_trabajo = {
        "tasa_de_desocupacion": "Desocupación",
        "tasa_de_empleo_informal": "Empleo informal",
    }
    titulo_trabajo = (
        f"En el último trimestre, la desocupación {variacion_reciente(t, 'tasa_de_desocupacion')} "
        f"y el empleo informal {variacion_reciente(t, 'tasa_de_empleo_informal')}"
    )
    fig_trab = px.line(
        t,
        x="fecha",
        y=["tasa_de_desocupacion", "tasa_de_empleo_informal"],
        title=titulo_trabajo,
        labels=etiqueta_trabajo,
        markers=True,
        color_discrete_sequence=["#0072BB", "#F39200"],
    )
    fig_trab.for_each_trace(lambda tr: tr.update(name=etiqueta_trabajo.get(tr.name, tr.name)))
    fig_trab.update_layout(
        xaxis_title="",
        yaxis_title="Porcentaje",
        legend_title="",
        legend=dict(orientation="h", y=1.12, x=0),
        height=360,
        margin=dict(l=12, r=12, t=72, b=12),
    )
    fig_trab.update_xaxes(tickformat="%b\n%Y", automargin=True)
    fig_trab.update_yaxes(ticksuffix="%", automargin=True)
    st.plotly_chart(fig_trab, use_container_width=True, config={"displayModeBar": False})

    st.divider()
    st.subheader("Hogares: pobreza e indigencia")
    st.caption(
        f"Datos semestrales · último período: {periodo_pob} · porcentaje de personas; "
        "la indigencia forma parte de la pobreza."
    )
    m3, m4 = st.columns(2)
    m3.metric("Pobreza", f"{ultimo_pob['tasa_pobreza_personas']:.1f}%")
    m4.metric("Indigencia", f"{ultimo_pob['tasa_indigencia_personas']:.1f}%")

    etiqueta_pobreza = {
        "tasa_pobreza_personas": "Pobreza",
        "tasa_indigencia_personas": "Indigencia",
    }
    titulo_pobreza = (
        f"En el último semestre, la pobreza {variacion_reciente(p, 'tasa_pobreza_personas')} "
        f"y la indigencia {variacion_reciente(p, 'tasa_indigencia_personas')}"
    )
    fig_pob = px.line(
        p,
        x="fecha",
        y=["tasa_pobreza_personas", "tasa_indigencia_personas"],
        title=titulo_pobreza,
        labels=etiqueta_pobreza,
        markers=True,
        color_discrete_sequence=["#0072BB", "#F39200"],
    )
    fig_pob.for_each_trace(lambda tr: tr.update(name=etiqueta_pobreza.get(tr.name, tr.name)))
    fig_pob.update_layout(
        xaxis_title="",
        yaxis_title="Porcentaje de personas",
        legend_title="",
        legend=dict(orientation="h", y=1.12, x=0),
        height=360,
        margin=dict(l=12, r=12, t=72, b=12),
    )
    fig_pob.update_xaxes(tickformat="%b\n%Y", automargin=True)
    fig_pob.update_yaxes(ticksuffix="%", automargin=True)
    st.plotly_chart(fig_pob, use_container_width=True, config={"displayModeBar": False})
