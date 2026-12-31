import pandas as pd
import streamlit as st
import plotly.express as px

NAVY = "#123B5D"
TEAL = "#12A89D"
ORANGE = "#F39200"
BLUE = "#5BA4D6"
PALETTE = [NAVY, TEAL, ORANGE, BLUE]

st.set_page_config(page_title="Argentina en datos | INDEC", page_icon="📊", layout="wide")
st.title("Argentina en datos")
st.caption("Indicadores económicos oficiales · Fuente: INDEC · Datos mensuales, trimestrales y semestrales, según cada serie")


def leer(archivo):
    df = pd.read_csv(f"datos/{archivo}")
    if "periodo" in df.columns:
        df["periodo"] = pd.to_datetime(df["periodo"].astype(str), format="%Y%m", errors="coerce")
        df = df.dropna(subset=["periodo"]).sort_values("periodo")
    return df


def periodo_mensual(df):
    return df["periodo"].max().strftime("%m/%Y")


def variacion_reciente(df, columna):
    valores = df[columna].dropna()
    if len(valores) < 2:
        return "sin comparación previa"
    cambio = float(valores.iloc[-1] - valores.iloc[-2])
    if abs(cambio) < 0.05:
        return "se mantuvo"
    return "subió" if cambio > 0 else "bajó"


def grafico(df, x, y, titulo, *, color=None, porcentaje=True, frecuencia="mensual", height=370):
    fig = px.line(
        df, x=x, y=y, color=color, title=titulo, markers=True,
        color_discrete_sequence=PALETTE,
    )
    fig.update_layout(
        template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif", color=NAVY, size=13),
        xaxis_title="", yaxis_title="", legend_title="", height=height,
        margin=dict(l=8, r=10, t=78, b=10),
        legend=dict(orientation="h", y=1.15, x=0),
        title=dict(font=dict(size=17, color=NAVY)),
    )
    fig.update_xaxes(showgrid=False, automargin=True, tickformat="%b\n%Y" if frecuencia == "mensual" else None)
    if x == "mes":
        fig.update_xaxes(tickmode="array", tickvals=list(range(1, 13)), ticktext=["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"])
    elif x == "trimestre":
        fig.update_xaxes(tickmode="array", tickvals=[1, 2, 3, 4], ticktext=["T1", "T2", "T3", "T4"])
    fig.update_yaxes(showgrid=True, gridcolor="#E5ECF2", zeroline=False, automargin=True)
    if porcentaje:
        fig.update_yaxes(ticksuffix="%")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def comparacion_anual(df, periodo_col, valor_col, metodo, etiqueta):
    """Crea la serie YTD por año y su comparación homogénea con el año previo."""
    # Conservamos columnas auxiliares como trimestre para los ejes y etiquetas.
    d = df.dropna(subset=[periodo_col, valor_col]).copy().sort_values(periodo_col)
    d["anio"] = d[periodo_col].dt.year
    d["mes"] = d[periodo_col].dt.month
    if metodo == "ipc":
        d["ytd"] = d.groupby("anio")[valor_col].transform(lambda x: ((1 + x / 100).cumprod() - 1) * 100)
    elif metodo == "acumulado":
        # La API ya publica v_acum como acumulado desde diciembre para cada mes.
        d["ytd"] = d[valor_col]
    elif metodo == "promedio":
        d["promedio_ytd"] = d.groupby("anio")[valor_col].transform(lambda x: x.expanding().mean())
        d["base_anterior"] = d["promedio_ytd"].shift(12)
        d["ytd"] = (d["promedio_ytd"] / d["base_anterior"] - 1) * 100
    elif metodo == "suma":
        d["ytd"] = d.groupby("anio")[valor_col].cumsum()
    else:
        raise ValueError("Método de acumulación desconocido")
    max_anio = int(d["anio"].max())
    mes_comun = int(d.loc[d["anio"] == max_anio, "mes"].max())
    actual = d[(d["anio"] == max_anio) & (d["mes"] <= mes_comun)].copy()
    previo = d[(d["anio"] == max_anio - 1) & (d["mes"] <= mes_comun)].copy()
    if actual.empty or previo.empty:
        return None, None, None
    actual["serie"] = str(max_anio)
    previo["serie"] = str(max_anio - 1)
    vista = pd.concat([previo, actual], ignore_index=True)
    ultimo_actual = float(actual["ytd"].iloc[-1])
    ultimo_previo = float(previo["ytd"].iloc[-1])
    return vista, ultimo_actual, ultimo_previo


ipc = leer("ipc.csv")
ipc = ipc[ipc["codigo"] == "0"].drop_duplicates().copy()
salarios_raw = leer("salarios.csv")
sal = salarios_raw[(salarios_raw["descripcion"] == "Nivel general") & (salarios_raw["tipo_de_indicador"] == "v_m")].copy()
sal_acum = salarios_raw[(salarios_raw["descripcion"] == "Nivel general") & (salarios_raw["tipo_de_indicador"] == "v_acum")].copy()
cbt = leer("canastas.csv")
cbt = cbt[(cbt["descripcion"] == "Canasta Basica Total") & (cbt["tipo_de_indicador"] == "CBT")].copy()

# Comparación del último mes común: ambos indicadores conservan su cálculo original.
comp = pd.merge(
    ipc[["periodo", "valor"]].rename(columns={"valor": "Inflación"}),
    sal[["periodo", "valor"]].rename(columns={"valor": "Salarios"}), on="periodo",
).sort_values("periodo")
ultimo = comp.iloc[-1]
brecha = float(ultimo["Salarios"] - ultimo["Inflación"])
mes_comun = ultimo["periodo"].strftime("%m/%Y")
if brecha > 0:
    respuesta = "Sí, los salarios le ganaron a la inflación ese mes."
elif brecha < 0:
    respuesta = "No, los salarios quedaron por debajo de la inflación ese mes."
else:
    respuesta = "Empataron: salarios e inflación variaron lo mismo ese mes."

st.markdown("## ¿Le ganan los salarios a la inflación?")
st.subheader(respuesta)
st.write(
    f"En **{mes_comun}**, los salarios variaron **{ultimo['Salarios']:.2f}%** y los precios **{ultimo['Inflación']:.2f}%**. "
    f"La diferencia fue **{brecha:+.2f} puntos porcentuales**. Esta comparación es mensual y nominal."
)

k1, k2, k3 = st.columns(3)
k1.metric(f"Inflación · {periodo_mensual(ipc)}", f"{ipc['valor'].iloc[-1]:.2f}%")
k2.metric(f"Salarios · {periodo_mensual(sal)}", f"{sal['valor'].iloc[-1]:.2f}%")
k3.metric(f"Canasta básica total por adulto · {periodo_mensual(cbt)}", f"${cbt['valor'].iloc[-1]:,.0f}")
st.caption("Los indicadores pueden publicarse en meses distintos; la respuesta compara el último mes disponible en ambas series.")
st.divider()

rangos_mensuales = {
    "\u00daltimos 6 meses": 6,
    "\u00daltimo a\u00f1o": 12,
    "\u00daltimos 2 a\u00f1os": 24,
    "\u00daltimos 3 a\u00f1os": 36,
    "\u00daltimos 5 a\u00f1os": 60,
}
periodo_elegido = st.selectbox(
    "Per\u00edodo de los gr\u00e1ficos mensuales",
    options=list(rangos_mensuales),
    index=1,
    help="Eleg\u00ed cu\u00e1ntos meses recientes quer\u00e9s ver. Las comparaciones acumuladas conservan enero hasta el \u00faltimo mes disponible.",
)
meses = rangos_mensuales[periodo_elegido]
# Restar meses - 1 muestra exactamente el rango elegido, incluido el mes mas reciente.
desde = ipc["periodo"].max() - pd.DateOffset(months=meses - 1)
t1, t2, t3, t4 = st.tabs(["Precios", "Ingresos", "Actividad", "Trabajo y pobreza"])

with t1:
    st.subheader("Precios")
    st.caption("IPC: variación mensual. Canasta básica: pesos corrientes por adulto equivalente. Frecuencia mensual.")
    ultimo_ipc = ipc.iloc[-1]
    grafico(ipc[ipc["periodo"] >= desde], "periodo", "valor", f"La inflación mensual fue {ultimo_ipc['valor']:.2f}% en {periodo_mensual(ipc)}")
    ultimo_cbt = cbt.iloc[-1]
    grafico(cbt[cbt["periodo"] >= desde], "periodo", "valor", f"La canasta básica total por adulto llegó a ${ultimo_cbt['valor']:,.0f} en {periodo_mensual(cbt)}", porcentaje=False)
    ytd_ipc, ipc_actual, ipc_previo = comparacion_anual(ipc, "periodo", "valor", "ipc", "IPC")
    if ytd_ipc is not None:
        grafico(ytd_ipc, "mes", "ytd", f"IPC acumulado desde enero a {periodo_mensual(cbt)}: {ipc_actual:.1f}% este año vs. {ipc_previo:.1f}% el anterior", color="serie", frecuencia="mensual")
        st.caption("Acumulado calculado por composición de las variaciones mensuales; comparación enero al mismo mes de cada año.")

with t2:
    st.subheader("Ingresos")
    st.caption("Variaciones nominales del índice de salarios · frecuencia mensual · nivel general.")
    titulo_comparacion = (f"En {mes_comun}, salarios superaron a inflación por {brecha:.2f} pp" if brecha > 0 else
                          f"En {mes_comun}, salarios quedaron {abs(brecha):.2f} pp debajo de inflación" if brecha < 0 else
                          f"En {mes_comun}, salarios e inflación variaron lo mismo")
    grafico(comp[comp["periodo"] >= desde], "periodo", ["Inflación", "Salarios"], titulo_comparacion)
    ytd_sal, sal_actual, sal_previo = comparacion_anual(sal_acum, "periodo", "valor", "acumulado", "Salarios")
    if ytd_sal is not None:
        grafico(ytd_sal, "mes", "ytd", f"Salarios acumularon {sal_actual:.1f}% a la fecha vs. {sal_previo:.1f}% en el mismo período anterior", color="serie", frecuencia="mensual")
        st.caption("Se usa la variación acumulada desde diciembre publicada por INDEC; importes nominales, no ajustados por inflación.")

with t3:
    st.subheader("Actividad económica")
    st.caption("EMAE mensual (serie original y desestacionalizada). PBI trimestral real, a precios constantes de 2004.")
    emae = leer("emae.csv")
    niveles = emae[emae["tipo_de_indicador_descripcion"].isin(["Índice serie original", "Índice serie desestacionalizada"])].copy()
    desest = niveles[niveles["tipo_de_indicador_descripcion"] == "Índice serie desestacionalizada"]
    if not desest.empty:
        u = desest.iloc[-1]
        grafico(niveles[niveles["periodo"] >= desde], "periodo", "valor", f"El EMAE desestacionalizado llegó a {u['valor']:.1f} en {periodo_mensual(desest)}", color="tipo_de_indicador_descripcion", porcentaje=False)
    interanual = emae[emae["tipo_de_indicador_descripcion"] == "Var % interanual serie original"].copy()
    if not interanual.empty:
        u = interanual.iloc[-1]
        grafico(interanual[interanual["periodo"] >= desde], "periodo", "valor", f"El EMAE varió {u['valor']:.1f}% interanual en {periodo_mensual(interanual)}")
    emae_original = niveles[niveles["tipo_de_indicador_descripcion"] == "Índice serie original"].copy()
    ytd_emae, emae_actual, emae_previo = comparacion_anual(emae_original, "periodo", "valor", "promedio", "EMAE")
    if ytd_emae is not None:
        mes_emae = int(ytd_emae[ytd_emae["serie"] == str(ytd_emae["anio"].max())]["mes"].max())
        nombre_mes_emae = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"][mes_emae - 1]
        grafico(ytd_emae, "mes", "ytd", f"EMAE acumulado hasta {nombre_mes_emae}: {emae_actual:+.1f}% vs. {emae_previo:+.1f}% interanual", color="serie")
        st.caption("Acumulado como promedio del índice original entre enero y el último mes disponible, comparado con igual tramo anterior.")

    pbi = pd.read_csv("datos/pbi.csv")
    pbi["fecha"] = pd.to_datetime(pbi["anio"].astype(str) + "-" + ((pbi["trimestre"] * 3).astype(int)).astype(str) + "-01")
    pbi = pbi.sort_values("fecha")
    ytd_pbi, pbi_actual, pbi_previo = comparacion_anual(pbi, "fecha", "pbi_millones_precios_2004", "suma", "PBI")
    if ytd_pbi is not None:
        tr_actual = int(ytd_pbi[ytd_pbi["serie"] == str(ytd_pbi["anio"].max())]["trimestre"].max())
        grafico(ytd_pbi, "trimestre", "ytd", f"PBI real acumulado hasta el T{tr_actual}: {pbi_actual / pbi_previo * 100 - 100:+.1f}% vs. igual período anterior", color="serie", frecuencia="trimestral", porcentaje=False)
        st.caption("Suma del PBI trimestral a precios constantes de 2004, comparada con los mismos trimestres del año previo. Unidad: millones de pesos de 2004.")

with t4:
    area = "T_31_A"
    trab = pd.read_csv("datos/trabajo.csv")
    trab["fecha"] = pd.to_datetime(trab["anio"].astype(str) + "-" + (trab["trimestre"] * 3).astype(str) + "-01")
    t = trab[trab["area_geografica_nom"] == area].sort_values("fecha")
    ultimo_trab = t.iloc[-1]
    periodo_trab = f"T{int(ultimo_trab['trimestre'])} de {int(ultimo_trab['anio'])}"
    pob = pd.read_csv("datos/pobreza.csv")
    pob["fecha"] = pd.to_datetime(pob["anio"].astype(str) + "-" + (pob["semestre"] * 6).astype(str) + "-01")
    p = pob[pob["area_geografica_nom"] == area].sort_values("fecha")
    ultimo_pob = p.iloc[-1]
    periodo_pob = f"S{int(ultimo_pob['semestre'])} de {int(ultimo_pob['anio'])}"

    st.caption("Total de 31 aglomerados urbanos · Encuesta Permanente de Hogares (EPH)")
    st.subheader("Trabajo: desocupación e informalidad")
    st.caption(f"Datos trimestrales · último período: {periodo_trab} · tasas con poblaciones de referencia distintas")
    c1, c2 = st.columns(2)
    c1.metric("Desocupación", f"{ultimo_trab['tasa_de_desocupacion']:.1f}%")
    c2.metric("Empleo informal", f"{ultimo_trab['tasa_de_empleo_informal']:.1f}%")
    g1, g2 = st.columns(2)
    g1.write("**Desocupación**")
    grafico(t, "fecha", "tasa_de_desocupacion", f"La desocupación {variacion_reciente(t, 'tasa_de_desocupacion')} y quedó en {ultimo_trab['tasa_de_desocupacion']:.1f}%", height=330)
    g2.write("**Empleo informal**")
    grafico(t, "fecha", "tasa_de_empleo_informal", f"La informalidad laboral {variacion_reciente(t, 'tasa_de_empleo_informal')} y quedó en {ultimo_trab['tasa_de_empleo_informal']:.1f}%", height=330)
    st.caption("Gráficos con escalas independientes para facilitar la lectura de la evolución de cada tasa.")

    st.divider()
    st.subheader("Hogares: pobreza e indigencia")
    st.caption(f"Datos semestrales · último período: {periodo_pob} · porcentaje de personas; la indigencia está incluida dentro de la pobreza.")
    c3, c4 = st.columns(2)
    c3.metric("Pobreza", f"{ultimo_pob['tasa_pobreza_personas']:.1f}%")
    c4.metric("Indigencia", f"{ultimo_pob['tasa_indigencia_personas']:.1f}%")
    et = {"tasa_pobreza_personas": "Pobreza", "tasa_indigencia_personas": "Indigencia"}
    grafico(p, "fecha", ["tasa_pobreza_personas", "tasa_indigencia_personas"],
            f"En el último semestre, pobreza {variacion_reciente(p, 'tasa_pobreza_personas')} e indigencia {variacion_reciente(p, 'tasa_indigencia_personas')}", color=None, height=350)
