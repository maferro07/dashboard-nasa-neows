"""Tablero de aproximaciones a la Tierra con datos de NASA Asteroids NeoWs."""

from datetime import date, timedelta

import altair as alt
import pandas as pd
import requests
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

FEED = "https://api.nasa.gov/neo/rest/v1/feed"
INICIO = date(2026, 10, 19)
FIN = date(2026, 11, 29)
DIAS = 7
VENTANAS = {}
for desplazamiento in range(0, (FIN - INICIO).days + 1, DIAS):
    inicio_semana = INICIO + timedelta(days=desplazamiento)
    fin_semana = min(inicio_semana + timedelta(days=DIAS - 1), FIN)
    VENTANAS[f"{inicio_semana:%d/%m} al {fin_semana:%d/%m}"] = (inicio_semana, fin_semana)

GRUPOS = ["Sin clasificación de peligro", "Potencialmente peligroso"]
AZUL = "#1C4C9A"
GRIS = "#B9C3D1"
NARANJA = "#E69F00"
DIAMETRO = "Diámetro máximo (m)"
VELOCIDAD = "Velocidad relativa (km/h)"
DISTANCIA = "Distancia a la Tierra (km)"
NUMERICAS = [DIAMETRO, VELOCIDAD, DISTANCIA]
COLUMNAS = ["ID", "Asteroide", "Fecha", *NUMERICAS, "Clasificación"]


def transformar(registros):
    """Conserva el evento que coincide con la fecha del feed y limpia sus datos."""
    filas = []
    for fecha_feed, asteroide in registros:
        peligro = asteroide.get("is_potentially_hazardous_asteroid")
        diametro = asteroide.get("estimated_diameter", {}).get("meters", {})
        for evento in asteroide.get("close_approach_data", []):
            if evento.get("close_approach_date") != fecha_feed:
                continue
            filas.append({
                "ID": asteroide.get("id"),
                "Asteroide": asteroide.get("name"),
                "Fecha": fecha_feed,
                DIAMETRO: diametro.get("estimated_diameter_max"),
                VELOCIDAD: evento.get("relative_velocity", {}).get("kilometers_per_hour"),
                DISTANCIA: evento.get("miss_distance", {}).get("kilometers"),
                "Clasificación": {False: GRUPOS[0], True: GRUPOS[1]}.get(peligro),
            })

    tabla = pd.DataFrame(filas, columns=COLUMNAS)
    tabla["Fecha"] = pd.to_datetime(tabla["Fecha"], errors="coerce")
    for columna in NUMERICAS:
        tabla[columna] = pd.to_numeric(tabla[columna], errors="coerce")
    validas = tabla[NUMERICAS].gt(0) & tabla[NUMERICAS].lt(float("inf"))
    return tabla.loc[validas.all(axis=1)].dropna().drop_duplicates(["ID", "Fecha"])


@st.cache_data(ttl=3600, show_spinner=False)
def consultar_nasa(clave):
    """Consulta las seis semanas una vez por hora y por llave configurada."""
    registros = []
    for inicio, fin in VENTANAS.values():
        try:
            respuesta = requests.get(
                FEED,
                params={"start_date": inicio, "end_date": fin, "api_key": clave},
                timeout=18,
            )
        except requests.RequestException:
            raise ValueError("No se pudo conectar con NASA. Intenta recargar en unos minutos.") from None

        if respuesta.status_code == 429:
            raise ValueError("NASA alcanzó el límite de consultas. Intenta más tarde.")
        if respuesta.status_code in (401, 403):
            raise ValueError("NASA rechazó la llave. Revisa mi_token en Secrets.")
        if not respuesta.ok:
            raise ValueError(f"NASA respondió con el código HTTP {respuesta.status_code}. Intenta más tarde.")

        try:
            grupos = respuesta.json()["near_earth_objects"]
            registros.extend(
                (fecha, asteroide)
                for fecha, asteroides in grupos.items()
                for asteroide in asteroides
            )
        except (KeyError, TypeError, AttributeError, ValueError):
            raise ValueError("NASA devolvió datos en un formato inesperado.") from None

    try:
        return transformar(registros)
    except (TypeError, AttributeError, ValueError):
        raise ValueError("NASA devolvió datos en un formato inesperado.") from None


def numero(valor, decimales=0):
    return f"{valor:,.{decimales}f}"


def frecuencia(tabla):
    corte = 100
    porcentaje = 100 * tabla[DIAMETRO].lt(corte).mean()
    titulo = f"El {numero(porcentaje, 1)} % tiene un diámetro máximo estimado menor a {corte} m"
    if porcentaje == 0:
        titulo = f"Todos los diámetros estimados alcanzan {corte} m"

    datos = tabla.assign(desde=(tabla[DIAMETRO] // 50) * 50)
    intervalos = datos.groupby("desde").size().rename("Aproximaciones").reset_index()
    intervalos["hasta"] = intervalos["desde"] + 50
    grafica = alt.Chart(intervalos).mark_bar().encode(
        x=alt.X("desde:Q", title=DIAMETRO, axis=alt.Axis(tickCount=7)),
        x2="hasta:Q",
        y2=alt.Y2(datum=0),
        y=alt.Y("Aproximaciones:Q", title="Número de aproximaciones", axis=alt.Axis(tickMinStep=1)),
        color=alt.condition(alt.datum.desde < corte, alt.value(AZUL), alt.value(GRIS)),
        tooltip=[alt.Tooltip("desde:Q", title="Desde (m)"), alt.Tooltip("hasta:Q", title="Hasta (m)"),
                 "Aproximaciones:Q"],
    )
    return titulo, grafica


def comparacion(tabla):
    grupos = tabla.groupby("Clasificación", as_index=False)[VELOCIDAD].median()
    mayor = grupos.loc[grupos[VELOCIDAD].idxmax()]
    if len(grupos) == 1:
        titulo = f"La clase visible tiene una mediana de {numero(mayor[VELOCIDAD])} km/h"
    elif grupos[VELOCIDAD].nunique() == 1:
        titulo = "Las dos clases tienen la misma velocidad mediana"
    elif mayor["Clasificación"] == GRUPOS[1]:
        titulo = "Los potencialmente peligrosos tienen mayor velocidad mediana"
    else:
        titulo = "La clase sin peligro tiene mayor velocidad mediana"
    grafica = alt.Chart(grupos).mark_bar(cornerRadiusEnd=4, size=27).encode(
        x=alt.X(f"{VELOCIDAD}:Q", title="Velocidad mediana (km/h)"),
        y=alt.Y("Clasificación:N", sort=GRUPOS, axis=alt.Axis(labelLimit=185)),
        color=alt.condition(alt.datum.Clasificación == mayor["Clasificación"], alt.value(AZUL), alt.value(GRIS)),
        tooltip=["Clasificación:N", alt.Tooltip(f"{VELOCIDAD}:Q", title="Mediana (km/h)", format=",.0f")],
    )
    return titulo, grafica


def relacion(tabla):
    correlacion = tabla[DIAMETRO].corr(tabla[VELOCIDAD]) if len(tabla) > 1 else float("nan")
    if pd.isna(correlacion):
        titulo = "Los datos visibles no permiten estimar una correlación"
    else:
        fuerza = "débil" if abs(correlacion) < 0.3 else "moderada" if abs(correlacion) < 0.7 else "fuerte"
        titulo = f"Relación lineal {fuerza} entre tamaño y velocidad (r = {numero(correlacion, 2)})"
    grafica = alt.Chart(tabla).mark_circle(size=58, opacity=0.73).encode(
        x=alt.X(f"{DIAMETRO}:Q", scale=alt.Scale(type="log"), title="Diámetro máximo (m, escala logarítmica)"),
        y=alt.Y(f"{VELOCIDAD}:Q", axis=alt.Axis(tickCount=5, format=",.0f")),
        color=alt.Color("Clasificación:N", scale=alt.Scale(domain=GRUPOS, range=[AZUL, NARANJA]),
                        legend=alt.Legend(title=None, orient="bottom", columns=2, labelLimit=210)),
        tooltip=["Asteroide:N", "Clasificación:N", alt.Tooltip(f"{DIAMETRO}:Q", format=",.1f"),
                 alt.Tooltip(f"{VELOCIDAD}:Q", format=",.0f")],
    )
    return titulo, grafica


def evolucion(tabla, periodo):
    fechas = pd.date_range(*periodo)
    diario = tabla.groupby("Fecha").size().reindex(fechas, fill_value=0)
    datos = diario.rename("Aproximaciones").rename_axis("Fecha").reset_index()
    maximo = diario.max()
    picos = diario[diario.eq(maximo)]
    if len(picos) == 1:
        titulo = f"El {picos.index[0]:%d/%m} concentra el pico de {maximo} aproximaciones"
    else:
        titulo = f"{len(picos)} días comparten el máximo de {maximo} aproximaciones"
    base = alt.Chart(datos).encode(
        x=alt.X("Fecha:T", axis=alt.Axis(format="%d/%m", tickCount=7)),
        y=alt.Y("Aproximaciones:Q", title="Número de aproximaciones", axis=alt.Axis(tickMinStep=1)),
        tooltip=[alt.Tooltip("Fecha:T", format="%d/%m/%Y"), "Aproximaciones:Q"],
    )
    grafica = base.mark_line(color=AZUL, point=True) + base.transform_filter(
        alt.datum.Aproximaciones == int(maximo)
    ).mark_circle(color=NARANJA, size=83)
    return titulo, grafica


def mostrar_graficas(tabla, periodo):
    primera, segunda = st.columns(2)
    tercera, cuarta = st.columns(2)
    resultados = [frecuencia(tabla), comparacion(tabla), relacion(tabla), evolucion(tabla, periodo)]
    for columna, (titulo, grafica) in zip((primera, segunda, tercera, cuarta), resultados):
        with columna:
            st.markdown(f"**{titulo}**")
            st.altair_chart(grafica.properties(height=215), width="stretch", theme=None)


st.set_page_config(page_title="Asteroides cerca de la Tierra", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1360px; padding-top: 2.2rem; padding-bottom: 1.5rem;}
[data-testid="stMetric"] {border: 1px solid #B9C3D1; border-radius: 12px; padding: 10px 14px;}
</style>
""", unsafe_allow_html=True)
st.title("Asteroides cerca de la Tierra")

with st.sidebar:
    st.header("Filtros")
    periodo = st.date_input("Fechas de aproximación", (INICIO, FIN), min_value=INICIO,
                            max_value=FIN, format="DD/MM/YYYY")
    seleccion = st.selectbox("Clasificación NASA", ["Todas", *GRUPOS])
    semana = st.selectbox("Semana de aproximación", ["Todas", *VENTANAS])

try:
    TOKEN = st.secrets["mi_token"]
except (KeyError, StreamlitSecretNotFoundError):
    TOKEN = ""
except (ValueError, TypeError):
    st.error("Revisa el formato de Secrets. Guarda mi_token entre comillas.")
    st.stop()
if not isinstance(TOKEN, str) or TOKEN.strip() in ("", "AQUI_VA_TU_TOKEN"):
    st.error("Falta la llave de NASA. Configura mi_token en Secrets para cargar el tablero.")
    st.stop()

if len(periodo) != 2:
    st.info("Selecciona una fecha de inicio y una fecha final.")
    st.stop()

try:
    with st.spinner("Consultando aproximaciones de NASA…"):
        tabla = consultar_nasa(TOKEN.strip())
except ValueError as error:
    st.error(str(error))
    st.stop()

base_total = len(tabla)
if semana != "Todas":
    inicio_semana, fin_semana = VENTANAS[semana]
    periodo = (max(periodo[0], inicio_semana), min(periodo[1], fin_semana))
tabla = tabla.loc[tabla["Fecha"].between(pd.Timestamp(periodo[0]), pd.Timestamp(periodo[1]))]
if seleccion != "Todas":
    tabla = tabla.loc[tabla["Clasificación"].eq(seleccion)]
if tabla.empty:
    st.info("No hay aproximaciones para los filtros seleccionados.")
    st.stop()

st.caption(f"NASA / JPL · Asteroids NeoWs · {periodo[0]:%d/%m/%Y} al {periodo[1]:%d/%m/%Y} · "
           f"{base_total} registros limpios en el periodo de consulta")
total, riesgo, cercana, rapida = st.columns(4)
total.metric("Aproximaciones visibles", numero(len(tabla)))
riesgo.metric("Potencialmente peligrosos", numero(tabla["Clasificación"].eq(GRUPOS[1]).sum()))
cercana.metric("Distancia mínima", f"{numero(tabla[DISTANCIA].min())} km")
rapida.metric("Velocidad máxima", f"{numero(tabla[VELOCIDAD].max())} km/h")

mostrar_graficas(tabla, periodo)
