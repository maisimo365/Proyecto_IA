import os
import pandas as pd
from supabase import create_client, Client
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configuración de conexión
URL = os.getenv("SUPABASE_URL")
KEY = os.getenv("SUPABASE_KEY")

if not URL or not KEY:
    raise ValueError("❌ Error: Faltan SUPABASE_URL o SUPABASE_KEY en el archivo .env")

# Cliente de Supabase
supabase: Client = create_client(URL, KEY)

def guardar_correo(datos_dict):
    """
    Guarda un correo nuevo en la base de datos.
    Se usa desde el script ETL cuando descargamos de Gmail.
    """
    try:
        # Usamos upsert para evitar errores si el correo ya existe (basado en uid_imap)
        supabase.table('correos').upsert(datos_dict, on_conflict='uid_imap').execute()
        return True
    except Exception as e:
        print(f"❌ Error guardando en BD: {e}")
        return False

def obtener_correos():
    """
    Obtiene todos los correos ordenados por fecha para el Dashboard.
    """
    try:
        # Traemos los últimos 50 correos para que sea rápido
        response = supabase.table('correos') \
            .select("*") \
            .order('fecha_recepcion', desc=True) \
            .limit(50) \
            .execute()
        
        # Convertir a DataFrame de Pandas
        df = pd.DataFrame(response.data)
        return df
    except Exception as e:
        print(f"Error obteniendo correos: {e}")
        return pd.DataFrame() # Retorna vacío si falla

def obtener_dataset_entrenamiento():
    """
    Descarga los datos etiquetados para entrenar el modelo (Regresión Logística).
    """
    try:
        response = supabase.table('dataset_entrenamiento').select("*").execute()
        df = pd.DataFrame(response.data)
        
        # COLD START: Si la tabla está vacía, retornamos datos de ejemplo para que no falle
        if df.empty or len(df) < 5:
            print("⚠️ Dataset vacío. Usando datos de ejemplo (Cold Start).")
            return pd.DataFrame([
                {"texto_limpio": "gana dinero rapido oferta urgente", "es_spam": 1},
                {"texto_limpio": "felicidades has ganado un premio", "es_spam": 1},
                {"texto_limpio": "reunion de trabajo mañana lunes", "es_spam": 0},
                {"texto_limpio": "informe adjunto del proyecto", "es_spam": 0},
                {"texto_limpio": "compra bitcoin ahora mismo", "es_spam": 1},
                {"texto_limpio": "saludos cordiales familia", "es_spam": 0},
                {"texto_limpio": "factura pendiente de pago", "es_spam": 1},
                {"texto_limpio": "confirmacion de cita medica", "es_spam": 0}
            ])
        return df
    except Exception as e:
        print(f"Error obteniendo dataset: {e}")
        return pd.DataFrame()

def actualizar_prediccion(id_correo, es_spam, probabilidad):
    """
    Actualiza el resultado del análisis de IA en la base de datos.
    """
    try:
        supabase.table('correos').update({
            "es_spam_prediccion": int(es_spam),
            "probabilidad": float(probabilidad),
            "procesado": True
        }).eq('id', id_correo).execute()
    except Exception as e:
        print(f"Error actualizando predicción: {e}")