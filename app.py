import os
import json
from datetime import datetime
import urllib.parse
import streamlit as st
import pandas as pd
import google.generativeai as genai

st.set_page_config(page_title="Amazon Seller IA - Suite Completa", layout="wide")

CARPETA_INFORMES = "Informes_Guardados"
os.makedirs(CARPETA_INFORMES, exist_ok=True)

# Inicializar memoria de sesión
if "resultados_busqueda" not in st.session_state:
    st.session_state.resultados_busqueda = []
if "productos_seleccionados" not in st.session_state:
    st.session_state.productos_seleccionados = []

st.title("🚀 Asistente IA para Amazon Seller")
st.markdown("Busca hasta 50 productos, selecciona tus favoritos entre categorías y genera un único informe final.")

clave_guardada = ""
for nombre_archivo in os.listdir("."):
    if nombre_archivo.lower().startswith("clave_api"):
        with open(nombre_archivo, "r", encoding="utf-8") as f:
            clave_guardada = f.read().strip()
        break

with st.sidebar:
    st.header("⚙️ Configuración")
    api_key = st.text_input("Tu API Key de Google AI Studio:", value=clave_guardada, type="password")
    if clave_guardada:
        st.caption("✅ Clave cargada automáticamente")

    st.divider()
    st.header("🔍 Filtros de Oportunidad")
    precio_min = st.number_input("Precio mínimo (€)", value=18.0, step=1.0)
    precio_max = st.number_input("Precio máximo (€)", value=65.0, step=1.0)
    max_resenas = st.number_input("Máximo de reseñas (competencia)", value=150, step=10)
    min_ventas = st.number_input("Ventas mensuales mínimas", value=300, step=50)

    st.divider()
    st.metric("⭐ Productos en tu selección", len(st.session_state.productos_seleccionados))

MODELO_IA = "gemini-3.5-flash-lite"

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 CSV Helium 10",
    "💡 Buscador (Hasta 50)",
    f"⭐ Mi Selección ({len(st.session_state.productos_seleccionados)})",
    "🏭 Proveedores",
    "📂 Informes Guardados"
])

# --- PESTAÑA 1: ANALIZADOR CSV ---
with tab1:
    st.subheader("Sube tu exportación de Helium 10 (Black Box)")
    archivo = st.file_uploader("Sube un archivo CSV (o usa los datos de ejemplo abajo)", type=["csv"])

    if archivo is not None:
        df = pd.read_csv(archivo)
    else:
        st.caption("ℹ️ Mostrando datos de ejemplo de Amazon.es:")
        df = pd.DataFrame({
            "Producto": (
                "Organizador Cables Escritorio Bambú",
                "Botella Agua Térmica 1L Acero",
                "Almohada Cervical Espuma Memoria",
                "Kit Cultivo Bonsái Principiantes",
                "Soporte Portátil Aluminio Plegable"
            ),
            "Precio": (24.99, 29.50, 39.90, 22.00, 34.00),
            "Ventas_Mensuales": (450, 820, 610, 340, 510),
            "Resenas": (85, 320, 140, 65, 110),
            "Valoracion": (4.3, 4.6, 4.1, 4.5, 4.4)
        })

    st.dataframe(df, use_container_width=True)
    try:
        cols = {c.lower(): c for c in df.columns}
        col_precio = cols.get("precio") or cols.get("price")
        col_resenas = cols.get("resenas") or cols.get("reviews") or cols.get("review count")
        col_ventas = cols.get("ventas_mensuales") or cols.get("monthly sales") or cols.get("sales")

        if col_precio and col_resenas and col_ventas:
            df_filtrado = df[
                (df[col_precio] >= precio_min) & (df[col_precio] <= precio_max) &
                (df[col_resenas] <= max_resenas) & (df[col_ventas] >= min_ventas)
                ]
            st.write("### 🎯 Filtrados")
            st.dataframe(df_filtrado, use_container_width=True)
        else:
            df_filtrado = df
    except Exception as e:
        df_filtrado = df
        st.error(f"Error al filtrar: {e}")

    if st.button("🤖 Analizar filtrados con IA"):
        if not api_key:
            st.error("Introduce tu API Key en la barra lateral.")
        elif not df_filtrado.empty:
            with st.spinner("Analizando..."):
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(MODELO_IA)
                prompt = (
                    "Experto Amazon FBA España. Analiza estos productos filtrados:\n"
                    f"{df_filtrado.to_string()}\n"
                    "Indica oportunidad, riesgos logísticos, mejora para diferenciarse y keyword en inglés para Alibaba."
                )
                st.markdown(model.generate_content(prompt).text)

# --- PESTAÑA 2: BUSCADOR MULTI-CATEGORÍA CON SELECCIÓN ---
with tab2:
    st.subheader("Explorador de Nichos (Selecciona tus favoritos)")
    col1, col2 = st.columns((3, 1))
    with col1:
        categorias_predef = st.multiselect(
            "Categorías a explorar:",
            ["Hogar y Cocina", "Mascotas", "Deporte y Aire Libre", "Jardín", "Oficina y Papelería", "Bebé", "Bricolaje",
             "Automoción"],
            default=["Hogar y Cocina", "Mascotas"]
        )
        categorias_extra = st.text_input("Otras categorías (separadas por comas):")
    with col2:
        num_ideas = st.slider("Cantidad de productos:", min_value=5, max_value=50, value=15, step=5)

    todas_categorias = list(categorias_predef)
    if categorias_extra:
        todas_categorias.extend([c.strip() for c in categorias_extra.split(",") if c.strip()])

    if st.button("🔍 Buscar Productos"):
        if not api_key:
            st.error("Introduce tu API Key en la izquierda.")
        elif not todas_categorias:
            st.warning("Elige al menos una categoría.")
        else:
            cats_texto = ", ".join(todas_categorias)
            with st.spinner(f"Generando {num_ideas} ideas de productos en {cats_texto}..."):
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(
                    MODELO_IA,
                    generation_config={"response_mime_type": "application/json"}
                )
                prompt = (
                    f"Eres un experto en Amazon FBA España (Amazon.es). Genera exactamente {num_ideas} ideas de productos Marca Privada "
                    f"repartidas entre estas categorías: {cats_texto}. "
                    f"Requisitos: precio entre {precio_min}€ y {precio_max}€, ligeros, no frágiles, sin electrónica compleja. "
                    "Devuelve ÚNICAMENTE una lista JSON donde cada objeto tenga exactamente estas claves: "
                    '"nombre" (nombre del producto en español), '
                    '"categoria" (categoría a la que pertenece), '
                    '"keyword_es" (palabra clave principal de búsqueda en Amazon.es), '
                    '"keyword_en" (3 palabras clave en inglés para buscar en Alibaba), '
                    '"estacionalidad" (Baja, Media o Alta), '
                    '"riesgo_devolucion" (Bajo, Medio o Alto), '
                    '"puntuacion" (número entero del 1 al 10), '
                    '"diferenciacion" (idea breve de mejora para ganar a la competencia).'
                )
                try:
                    raw_text = model.generate_content(prompt).text
                    lista_prods = json.loads(raw_text)
                    for p in lista_prods:
                        kw_es_url = urllib.parse.quote_plus(p.get("keyword_es", p.get("nombre", "")))
                        kw_en_url = urllib.parse.quote_plus(p.get("keyword_en", ""))
                        p["Seleccionar"] = False
                        p["Amazon_ES"] = f"https://amazon.es{kw_es_url}"
                        p["Alibaba"] = f"https://alibaba.com{kw_en_url}&assessedSupplier=true&tradeAssurance=true"
                    st.session_state.resultados_busqueda = lista_prods
                except Exception as e:
                    st.error(f"Error al procesar la respuesta de la IA: {e}")

    # Mostrar tabla interactiva si hay resultados
    if st.session_state.resultados_busqueda:
        st.write("### ☑️ Marca los productos que quieras guardar y pulsa el botón inferior")
        df_res = pd.DataFrame(st.session_state.resultados_busqueda)
        columnas_orden = ["Seleccionar", "nombre", "categoria", "puntuacion", "estacionalidad", "riesgo_devolucion",
                          "keyword_es", "diferenciacion", "Amazon_ES", "Alibaba"]
        df_res = df_res[[c for c in columnas_orden if c in df_res.columns]]

        df_editado = st.data_editor(
            df_res,
            column_config={
                "Seleccionar": st.column_config.CheckboxColumn("Guardar", default=False),
                "Amazon_ES": st.column_config.LinkColumn("Ver en Amazon.es", display_text="Abrir Amazon"),
                "Alibaba": st.column_config.LinkColumn("Ver en Alibaba", display_text="Abrir Alibaba"),
                "puntuacion": st.column_config.NumberColumn("Nota (1-10)", format="%d ⭐")
            },
            disabled=[c for c in df_res.columns if c != "Seleccionar"],
            hide_index=True,
            use_container_width=True,
            key="editor_productos"
        )

        if st.button("➕ Añadir productos marcados a Mi Selección"):
            marcados = df_editado[df_editado["Seleccionar"] == True].to_dict(orient="records")
            if not marcados:
                st.warning("No has marcado ninguna casilla todavía.")
            else:
                nombres_ya_guardados = {item["nombre"] for item in st.session_state.productos_seleccionados}
                nuevos = 0
                for m in marcados:
                    if m["nombre"] not in nombres_ya_guardados:
                        m_limpio = {k: v for k, v in m.items() if k != "Seleccionar"}
                        st.session_state.productos_seleccionados.append(m_limpio)
                        nuevos += 1
                st.success(
                    f"✅ Se han añadido {nuevos} productos nuevos a tu selección. Ya puedes buscar en otras categorías.")
                st.rerun()

# --- PESTAÑA 3: MI SELECCIÓN Y REPORTE FINAL ---
with tab3:
    st.subheader("⭐ Productos Seleccionados en esta Sesión")

