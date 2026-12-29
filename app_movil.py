import streamlit as st
import os
from dotenv import load_dotenv
from supabase import create_client
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="Marianadoce Móvil",
    page_icon="logo.jpg",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .stApp { background-color: #1A120B !important; color: #90EE90 !important; }
    html, body, [class*="css"] { color: #90EE90 !important; }
    .main-header { font-size: 1.6rem; font-weight: 700; color: #7CFC00 !important; }
    .sub-header { font-size: 0.9rem; color: #A8F0A8 !important; margin-bottom: 0.8rem; }
    .stTabs [data-baseweb="tab"] { background-color: #2B1B12; color: #90EE90; border-radius: 8px; padding: 6px 12px; }
    .stTabs [aria-selected="true"] { background-color: #7CFC00 !important; color: #1A120B !important; }
    .stButton > button { background-color: #3B2314 !important; color: #90EE90 !important; border: 1px solid #7CFC00 !important; }
    .stButton > button:hover { background-color: #7CFC00 !important; color: #1A120B !important; }
    input, textarea, select { background-color: #2B1B12 !important; color: #90EE90 !important; }
    header[data-testid="stHeader"] { background: rgba(0,0,0,0); }
</style>
""", unsafe_allow_html=True)

load_dotenv()
try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
except Exception:
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

@st.cache_data(ttl=120, show_spinner=False)
def cargar_tabla(tabla):
    return supabase.table(tabla).select("*").execute().data

clientes = cargar_tabla("clientes")
ingredientes = cargar_tabla("ingredientes")
productos = cargar_tabla("productos")
ventas = cargar_tabla("ventas")
paquetes = cargar_tabla("paquetes")
detalle_ventas = cargar_tabla("detalle_ventas")

# Encabezado con logo
c1, c2 = st.columns([1, 4])
with c1:
    try:
        st.image("logo.jpg", width=80)
    except Exception:
        st.write("🍫")
with c2:
    st.markdown('<div class="main-header">Marianadoce Móvil</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Gestión rápida desde tu teléfono</div>', unsafe_allow_html=True)

# Pestañas
tab_dash, tab_clientes, tab_productos, tab_stock = st.tabs([
    "📊 Dashboard", "👥 Clientes", "🍫 Productos", "⚠️ Stock / Faltantes"
])

# =========================================================
# DASHBOARD
# =========================================================
with tab_dash:
    hoy = datetime.now().date()
    df_v = pd.DataFrame(ventas) if ventas else pd.DataFrame()
    df_det = pd.DataFrame(detalle_ventas) if detalle_ventas else pd.DataFrame()

    if not df_v.empty:
        df_v["fecha"] = pd.to_datetime(df_v["fecha"])
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        inicio_mes = hoy.replace(day=1)
        ventas_semana = df_v[df_v["fecha"].dt.date >= inicio_semana]
        ventas_mes = df_v[df_v["fecha"].dt.date >= inicio_mes]
    else:
        ventas_semana = pd.DataFrame()
        ventas_mes = pd.DataFrame()

    total_semana = ventas_semana["total"].sum() if not ventas_semana.empty else 0
    cant_semana = len(ventas_semana)
    total_mes = ventas_mes["total"].sum() if not ventas_mes.empty else 0
    cant_mes = len(ventas_mes)
    pendientes = df_v[df_v["estado"] == "pendiente"]["total"].sum() if not df_v.empty else 0

    c1, c2 = st.columns(2)
    c1.metric("📅 Semana", f"R$ {total_semana:.2f}", f"{cant_semana} pedidos")
    c2.metric("🗓️ Mes", f"R$ {total_mes:.2f}", f"{cant_mes} pedidos")
    c3, c4 = st.columns(2)
    c3.metric("⏳ Por cobrar", f"R$ {pendientes:.2f}")
    c4.metric("👥 Clientes", len(clientes))

    # --- ALERTA DE STOCK BAJO DESTACADA ---
    faltantes = []
    if ingredientes:
        df_ing = pd.DataFrame(ingredientes)
        bajos_i = df_ing[df_ing["stock_actual"] <= df_ing["stock_minimo"]]
        for _, r in bajos_i.iterrows():
            falta = float(r["stock_minimo"]) - float(r["stock_actual"])
            faltantes.append({
                "Tipo": "Ingrediente",
                "Nombre": r["nombre"],
                "Stock actual": float(r["stock_actual"]),
                "Mínimo": float(r["stock_minimo"]),
                "Falta": falta,
                "Unidad": r["unidad"]
            })
    if paquetes:
        df_paq = pd.DataFrame(paquetes)
        bajos_p = df_paq[df_paq["stock_actual"] <= df_paq["stock_minimo"]]
        for _, r in bajos_p.iterrows():
            falta = float(r["stock_minimo"]) - float(r["stock_actual"])
            faltantes.append({
                "Tipo": "Paquete",
                "Nombre": r["nombre"],
                "Stock actual": float(r["stock_actual"]),
                "Mínimo": float(r["stock_minimo"]),
                "Falta": falta,
                "Unidad": r["unidad"]
            })

    st.markdown("---")
    if faltantes:
        st.error(f"⚠️ Tienes {len(faltantes)} ítem(s) por debajo del mínimo. Debes reponer:")
        for f in faltantes:
            st.markdown(f"""
            <div style="background-color:#2B1B12; border-left:5px solid #FF6B6B; border-radius:8px; padding:0.7rem; margin-bottom:0.4rem;">
                <b style="color:#7CFC00;">{f['Nombre']}</b> ({f['Tipo']})<br>
                <span style="color:#FF6B6B;">Faltan {f['Falta']:.1f} {f['Unidad']}</span> — 
                <span style="color:#A8F0A8;">Actual: {f['Stock actual']:.1f} / Mín: {f['Mínimo']:.1f}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.success("✅ Todo el stock está por encima del mínimo.")

# =========================================================
# CLIENTES
# =========================================================
with tab_clientes:
    st.subheader("➕ Nuevo cliente")
    with st.form("nuevo_cliente_movil", clear_on_submit=True):
        nombre = st.text_input("Nombre completo *")
        telefono = st.text_input("Teléfono / WhatsApp")
        direccion = st.text_input("Dirección")
        zona = st.text_input("Zona / Barrio")
        submit = st.form_submit_button("Guardar cliente")
        if submit:
            if not nombre.strip():
                st.error("El nombre es obligatorio.")
            else:
                supabase.table("clientes").insert({
                    "nombre": nombre.strip(), "telefono": telefono.strip(),
                    "direccion": direccion.strip(), "zona": zona.strip()
                }).execute()
                st.cache_data.clear()
                st.success(f"Cliente '{nombre}' guardado. Ya aparece en la app de gestión.")
                st.rerun()

    st.markdown("---")
    st.subheader("📋 Clientes registrados")
    if clientes:
        df_cli = pd.DataFrame(clientes)
        busq = st.text_input("🔍 Buscar cliente")
        if busq:
            f = busq.lower()
            df_cli = df_cli[
                df_cli["nombre"].str.lower().str.contains(f, na=False) |
                df_cli["telefono"].astype(str).str.lower().str.contains(f, na=False) |
                df_cli["zona"].astype(str).str.lower().str.contains(f, na=False)
            ]
        st.dataframe(df_cli[["nombre", "telefono", "zona"]], use_container_width=True, hide_index=True)
    else:
        st.info("Aún no hay clientes registrados.")

# =========================================================
# PRODUCTOS
# =========================================================
with tab_productos:
    st.subheader("➕ Nuevo producto")
    with st.form("nuevo_prod_movil", clear_on_submit=True):
        nombre_p = st.text_input("Nombre del producto *")
        precio = st.number_input("Precio de venta", min_value=0.0, step=0.5)
        submit = st.form_submit_button("Guardar producto")
        if submit:
            if not nombre_p.strip():
                st.error("El nombre es obligatorio.")
            else:
                supabase.table("productos").insert({
                    "nombre": nombre_p.strip(), "precio_venta": precio, "activo": True
                }).execute()
                st.cache_data.clear()
                st.success(f"Producto '{nombre_p}' guardado. Ya aparece en la app de gestión.")
                st.rerun()

    st.markdown("---")
    st.subheader("📋 Productos registrados")
    if productos:
        st.dataframe(pd.DataFrame(productos)[["nombre", "precio_venta"]], use_container_width=True, hide_index=True)
    else:
        st.info("Aún no hay productos registrados.")

# =========================================================
# STOCK / FALTANTES
# =========================================================
with tab_stock:
    st.subheader("⚠️ Stock bajo y faltantes")

    if faltantes:
        df_falt = pd.DataFrame(faltantes)
        st.error("Estos ítems necesitan reposición urgente:")
        st.dataframe(df_falt, use_container_width=True, hide_index=True)
    else:
        st.success("Todo el stock está por encima del mínimo 👍")

    st.markdown("---")
    st.subheader("🧂 Ingredientes actuales")
    if ingredientes:
        df_i = pd.DataFrame(ingredientes)
        df_i["Estado"] = df_i.apply(lambda r: "⚠️ Bajo" if r["stock_actual"] <= r["stock_minimo"] else "✅ OK", axis=1)
        st.dataframe(df_i[["nombre", "stock_actual", "stock_minimo", "unidad", "Estado"]],
                     use_container_width=True, hide_index=True)
    else:
        st.info("Sin ingredientes registrados.")

    st.markdown("---")
    st.subheader("📦 Paquetes actuales")
    if paquetes:
        df_p = pd.DataFrame(paquetes)
        df_p["Estado"] = df_p.apply(lambda r: "⚠️ Bajo" if r["stock_actual"] <= r["stock_minimo"] else "✅ OK", axis=1)
        st.dataframe(df_p[["nombre", "stock_actual", "stock_minimo", "unidad", "Estado"]],
                     use_container_width=True, hide_index=True)
    else:
        st.info("Sin paquetes registrados.")
