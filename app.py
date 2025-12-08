import streamlit as st
import pandas as pd
import time
import os
from dotenv import load_dotenv

# Importamos nuestros módulos locales
from src.etl import sincronizar_inbox
# AQUI AGREGAMOS: obtener_dataset_entrenamiento
from src.database import obtener_correos, actualizar_prediccion, obtener_dataset_entrenamiento
from src.model import SpamDetector
from src.utils import limpiar_texto 
from src.sender import enviar_correo_prueba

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
    
    usuario_imap = os.getenv('IMAP_USER')
    if not usuario_imap:
        st.error("⚠️ Error: No se detectó IMAP_USER en el .env")
        st.stop()
        
    st.info(f"📧 **Monitoreando:**\n{usuario_imap}")
    
    st.markdown("### ⚡ Acciones Rápidas")
    
    col_sinc, col_train = st.columns(2)
    with col_sinc:
        if st.button("🔄 Sincronizar", help="Descarga correos"):
            with st.spinner(f"Conectando..."):
                nuevos = sincronizar_inbox()
            if nuevos > 0:
                st.success(f"+{nuevos} msjs")
                time.sleep(1)
                st.rerun()
            else:
                st.toast("No hay correos nuevos")
                
    with col_train:
        if st.button("🧠 Entrenar", help="Re-entrenar Modelo"):
            with st.spinner("Entrenando..."):
                count = st.session_state.modelo.entrenar()
            st.success(f"Listo ({count})")

    st.markdown("---")
    
    # === GENERADOR DE PRUEBAS ===
    st.markdown("### 🧪 Enviar Prueba (Servineo)")
    with st.expander("Redactar Correo", expanded=False):
        test_asunto = st.text_input("Asunto", placeholder="Ej: Ganaste un premio")
        test_cuerpo = st.text_area("Mensaje", placeholder="Ej: Click aquí para reclamar...")
        
        if st.button("📧 Enviar a Sideral", type="secondary"):
            if test_asunto and test_cuerpo:
                with st.spinner("Enviando correo..."):
                    exito, msg = enviar_correo_prueba(test_asunto, test_cuerpo)
                
                if exito:
                    st.success(msg)
                    st.toast("Correo enviado. Espera unos segundos y Sincroniza.")
                else:
                    st.error(msg)
            else:
                st.warning("Escribe un asunto y un mensaje.")

    st.markdown("---")
    st.caption("Proyecto de IA - Detección de Spam")

# --- 4. ÁREA PRINCIPAL ---
st.title("🛡️ Dashboard de Detección de Spam")
st.markdown("Sistema inteligente basado en **Regresión Logística + TF-IDF** (MySQL Backend).")

# Obtener datos de MySQL
df = obtener_correos()

# --- 5. MÉTRICAS SUPERIORES ---
if not df.empty:
    col1, col2, col3, col4 = st.columns(4)
    
    total = len(df)
    
    if 'es_spam_prediccion' in df.columns:
        spam = len(df[df['es_spam_prediccion'] == 1])
        ham = len(df[df['es_spam_prediccion'] == 0])
    else:
        spam, ham = 0, 0
        
    if 'procesado' in df.columns:
        pendientes = len(df[(df['procesado'] == 0) | (df['procesado'] == False)])
    else:
        pendientes = 0
    
    col1.metric("Total Correos", total)
    col2.metric("Spam Detectado 🚨", spam, delta_color="inverse")
    col3.metric("Correos Legítimos ✅", ham)
    col4.metric("Pendientes de Análisis", pendientes)
else:
    st.info("La base de datos está vacía. Usa el botón 'Sincronizar' para empezar.")
    pendientes = 0

st.divider()

# --- 6. SECCIÓN DE ANÁLISIS (IA) ---
col_btn, col_info = st.columns([1, 4])
hay_pendientes = (pendientes > 0)

with col_btn:
    analyze_btn = st.button("🚀 Analizar Pendientes", type="primary", disabled=not hay_pendientes)

if analyze_btn:
    correos_pendientes = df[(df['procesado'] == 0) | (df['procesado'] == False)]
    
    if not correos_pendientes.empty:
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        for i, index in enumerate(correos_pendientes.index):
            row = correos_pendientes.loc[index]
            id_correo = int(row['id'])
            cuerpo_safe = row['cuerpo'] if row['cuerpo'] else ""
            texto_analisis = f"{row['asunto']} {cuerpo_safe}"
            
            # 🤖 PREDICCIÓN
            prediccion, probabilidad = st.session_state.modelo.predecir(texto_analisis)
            
            actualizar_prediccion(id_correo, prediccion, probabilidad)
            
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
        return 'background-color: #ffcccc; color: black;' # Rojo
    elif val == 0:
        return 'background-color: #ccffcc; color: black;' # Verde
    return 'background-color: #f0f0f0; color: gray;'     # Gris

if not df.empty:
    df_view = df[['id', 'remitente', 'asunto', 'cuerpo', 'fecha_recepcion', 'es_spam_prediccion', 'probabilidad', 'procesado']].copy()
    
    # Limpieza visual
    df_view['cuerpo'] = df_view['cuerpo'].fillna("")
    df_view['asunto'] = df_view['asunto'].fillna("")
    
    # Aplicar limpieza para mostrar
    df_view['cuerpo'] = df_view['cuerpo'].apply(limpiar_texto)
    df_view['asunto'] = df_view['asunto'].apply(limpiar_texto)

    df_view.loc[(df_view['procesado'] == 0) | (df_view['procesado'] == False), 'es_spam_prediccion'] = -1
    df_view['es_spam_prediccion'] = df_view['es_spam_prediccion'].fillna(-1)

    st.dataframe(
        df_view.style.map(color_filas, subset=['es_spam_prediccion']),
        width=2000,
        column_config={
            "id": st.column_config.NumberColumn("ID", width="small"),
            "remitente": "Remitente",
            "asunto": "Asunto",
            "cuerpo": st.column_config.TextColumn("Mensaje (Limpio)", width="large"),
            "fecha_recepcion": st.column_config.DatetimeColumn("Fecha", format="D MMM YYYY, h:mm a"),
            "es_spam_prediccion": st.column_config.TextColumn("Resultado", help="1=Spam, 0=Legítimo"),
            "probabilidad": st.column_config.ProgressColumn(
                "Confianza IA", 
                format="%.2f", 
                min_value=0, 
                max_value=1
            ),
            "procesado": None
        },
        hide_index=True
    )

# --- 8. NUEVA SECCIÓN: VISOR DE DATASET DE ENTRENAMIENTO ---
st.divider()
st.subheader("🧠 Base de Conocimiento (Dataset)")

with st.expander("📂 Ver mensajes usados para entrenar a la IA"):
    # Obtener datos de la tabla dataset_entrenamiento
    df_train = obtener_dataset_entrenamiento()
    
    if not df_train.empty:
        # Métricas rápidas
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Ejemplos", len(df_train))
        c2.metric("Ejemplos SPAM (1)", len(df_train[df_train['es_spam']==1]))
        c3.metric("Ejemplos HAM (0)", len(df_train[df_train['es_spam']==0]))
        
        # Mostramos la tabla
        st.dataframe(
            df_train, 
            use_container_width=True,
            column_config={
                "texto_limpio": "Texto Procesado",
                "es_spam": st.column_config.NumberColumn("Etiqueta (1=Spam)", format="%d"),
                "origen": "Fuente"
            }
        )
    else:
        st.warning("No hay datos de entrenamiento disponibles en la base de datos.")