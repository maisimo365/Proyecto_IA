import streamlit as st
import pandas as pd
import time
import os
from dotenv import load_dotenv

# Importamos nuestros módulos locales
from src.etl import sincronizar_inbox
from src.database import obtener_correos, supabase
from src.model import SpamDetector

# Cargar variables de entorno
load_dotenv()

# --- 1. CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(
    page_title="Spam Filter AI - Proyecto",
    page_icon="🛡️",
    layout="wide"
)

# --- 2. INICIALIZACIÓN DEL ESTADO (MODELO IA) ---
if 'modelo' not in st.session_state:
    with st.spinner("🧠 Inicializando sistema y entrenando modelo..."):
        st.session_state.modelo = SpamDetector()
        st.session_state.modelo.entrenar()
    st.success("Sistema listo.")

# --- 3. BARRA LATERAL (CONTROLES) ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2620/2620578.png", width=60)
    st.title("Panel de Control")
    
    # Verificación de credenciales
    usuario_imap = os.getenv('IMAP_USER')
    if not usuario_imap:
        st.error("⚠️ Error: No se detectó IMAP_USER en el .env")
        st.stop()
        
    st.info(f"📧 **Monitoreando:**\n{usuario_imap}")
    
    st.markdown("### Acciones")
    
    # BOTÓN 1: Sincronizar
    if st.button("🔄 Sincronizar Bandeja", help="Descarga correos nuevos de Gmail"):
        with st.spinner(f"Conectando a {usuario_imap}..."):
            nuevos = sincronizar_inbox()
        
        if nuevos > 0:
            st.success(f"¡{nuevos} correos nuevos descargados!")
            time.sleep(1.5)
            st.rerun()
        else:
            st.warning("No se encontraron correos nuevos.")

    # BOTÓN 2: Re-entrenar
    if st.button("🧠 Re-entrenar IA", help="Mejora el modelo con los datos actuales"):
        with st.spinner("Re-entrenando Regresión Logística..."):
            count = st.session_state.modelo.entrenar()
        st.success(f"Modelo actualizado con {count} ejemplos.")

    st.markdown("---")
    st.caption("Proyecto de IA - Detección de Spam")

# --- 4. ÁREA PRINCIPAL ---
st.title("🛡️ Dashboard de Detección de Spam")
st.markdown("Sistema inteligente basado en **Regresión Logística + TF-IDF**.")

# Obtener datos de Supabase
df = obtener_correos()

# --- 5. MÉTRICAS SUPERIORES ---
if not df.empty:
    col1, col2, col3, col4 = st.columns(4)
    
    total = len(df)
    # Llenar NaN con 0 o valores seguros para evitar errores
    if 'es_spam_prediccion' in df.columns:
        spam = len(df[df['es_spam_prediccion'] == 1])
        ham = len(df[df['es_spam_prediccion'] == 0])
    else:
        spam, ham = 0, 0
        
    if 'procesado' in df.columns:
        pendientes = len(df[df['procesado'] == False])
    else:
        pendientes = 0
    
    col1.metric("Total Correos", total)
    col2.metric("Spam Detectado 🚨", spam, delta_color="inverse")
    col3.metric("Correos Legítimos ✅", ham)
    col4.metric("Pendientes de Análisis", pendientes)
else:
    st.info("La base de datos está vacía. Usa el botón 'Sincronizar Bandeja' en la barra lateral.")

st.divider()

# --- 6. SECCIÓN DE ANÁLISIS (IA) ---
col_btn, col_info = st.columns([1, 4])

# Habilitar botón solo si hay pendientes
hay_pendientes = (pendientes > 0) if 'pendientes' in locals() else False

with col_btn:
    analyze_btn = st.button("🚀 Analizar Pendientes", type="primary", disabled=not hay_pendientes)

if analyze_btn:
    correos_pendientes = df[df['procesado'] == False]
    
    if not correos_pendientes.empty:
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        for i, index in enumerate(correos_pendientes.index):
            row = correos_pendientes.loc[index]
            id_correo = int(row['id'])
            texto_analisis = f"{row['asunto']} {row['cuerpo']}"
            
            # 🤖 PREDICCIÓN
            prediccion, probabilidad = st.session_state.modelo.predecir(texto_analisis)
            
            # Actualizar DB
            from src.database import actualizar_prediccion
            actualizar_prediccion(id_correo, prediccion, probabilidad)
            
            # Feedback visual
            etiqueta = "SPAM" if prediccion == 1 else "HAM"
            status_text.text(f"Analizando: {row['asunto'][:30]}... -> {etiqueta} ({probabilidad:.2f})")
            
            progress_bar.progress((i + 1) / len(correos_pendientes))
            time.sleep(0.1)
            
        st.success("✅ Análisis completado.")
        time.sleep(1)
        st.rerun()

# --- 7. TABLA DE RESULTADOS VISUALES ---
st.subheader("📨 Bandeja de Entrada Clasificada")

def color_filas(val):
    if val == 1:
        return 'background-color: #ffcccc; color: black;'
    elif val == 0:
        return 'background-color: #ccffcc; color: black;'
    return ''

if not df.empty:
    df_view = df[['id', 'remitente', 'asunto', 'fecha_recepcion', 'es_spam_prediccion', 'probabilidad']].copy()
    df_view['es_spam_prediccion'] = df_view['es_spam_prediccion'].fillna(-1)

    # CORRECCIÓN DE WARNINGS: Usamos map en lugar de applymap y width en lugar de use_container_width
    st.dataframe(
        df_view.style.map(color_filas, subset=['es_spam_prediccion']),
        width=2000, # Reemplaza use_container_width=True
        column_config={
            "id": st.column_config.NumberColumn("ID", width="small"),
            "remitente": "Remitente",
            "asunto": "Asunto",
            "fecha_recepcion": st.column_config.DatetimeColumn("Fecha", format="D MMM YYYY, h:mm a"),
            "es_spam_prediccion": st.column_config.TextColumn("Resultado", help="1=Spam, 0=Legítimo"),
            "probabilidad": st.column_config.ProgressColumn(
                "Confianza IA", 
                format="%.2f", 
                min_value=0, 
                max_value=1
            )
        },
        hide_index=True
    )