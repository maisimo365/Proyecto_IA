import os
import mysql.connector
import pandas as pd
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

def get_connection():
    """Crea una conexión a la base de datos MySQL"""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        database=os.getenv("DB_NAME")
    )

def guardar_correo(datos_dict):
    """
    Guarda un correo nuevo en MySQL.
    Usa 'INSERT IGNORE' para evitar duplicados si el uid_imap ya existe.
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        sql = """
        INSERT IGNORE INTO correos 
        (uid_imap, remitente, asunto, cuerpo, fecha_recepcion, procesado) 
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        valores = (
            datos_dict['uid_imap'],
            datos_dict['remitente'],
            datos_dict['asunto'],
            datos_dict['cuerpo'],
            datos_dict['fecha_recepcion'],
            False # procesado
        )
        
        cursor.execute(sql, valores)
        conn.commit()
        return True
    except Exception as e:
        print(f"❌ Error guardando en MySQL: {e}")
        return False
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

def obtener_correos():
    """
    Obtiene los últimos 50 correos para el Dashboard.
    """
    conn = None
    try:
        conn = get_connection()
        # Usamos pandas read_sql para facilitar la conversión a DataFrame
        query = "SELECT * FROM correos ORDER BY fecha_recepcion DESC LIMIT 50"
        df = pd.read_sql(query, conn)
        return df
    except Exception as e:
        print(f"Error obteniendo correos: {e}")
        return pd.DataFrame()
    finally:
        if conn and conn.is_connected():
            conn.close()

def obtener_dataset_entrenamiento():
    """
    Descarga los datos etiquetados para entrenar el modelo.
    """
    conn = None
    try:
        conn = get_connection()
        # Intentamos leer de la tabla de entrenamiento
        # Nota: Si no has creado esta tabla en MySQL, saltará al bloque except
        query = "SELECT * FROM dataset_entrenamiento"
        df = pd.read_sql(query, conn)
        
        # COLD START: Si está vacía, devolvemos datos falsos
        if df.empty or len(df) < 5:
            raise ValueError("Dataset vacío")
            
        return df
        
    except Exception as e:
        print(f"⚠️ Usando datos de ejemplo (Cold Start) debido a: {e}")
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
    finally:
        if conn and conn.is_connected():
            conn.close()

def actualizar_prediccion(id_correo, es_spam, probabilidad):
    """
    Actualiza el resultado de la IA en la base de datos MySQL.
    """
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        sql = """
        UPDATE correos 
        SET es_spam_prediccion = %s, probabilidad = %s, procesado = TRUE 
        WHERE id = %s
        """
        cursor.execute(sql, (int(es_spam), float(probabilidad), int(id_correo)))
        conn.commit()
    except Exception as e:
        print(f"Error actualizando predicción ID {id_correo}: {e}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()