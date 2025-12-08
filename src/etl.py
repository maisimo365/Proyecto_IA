import os
from imap_tools import MailBox, AND
from src.database import guardar_correo
from src.utils import limpiar_texto
from dotenv import load_dotenv

load_dotenv()

def sincronizar_inbox():
    """
    Conecta al correo de Sideral (IMAP) y descarga los mensajes a Supabase.
    """
    # Usamos las credenciales de SIDERAL definidas en el .env
    host = os.getenv("IMAP_HOST")
    user = os.getenv("IMAP_USER") # sideral237482@gmail.com
    password = os.getenv("IMAP_PASS") # bksa bnnf xlqf zlio
    
    correos_nuevos = 0
    
    print(f"🔌 Conectando a {user} para leer correos...")
    
    try:
        with MailBox(host).login(user, password) as mailbox:
            # Descargamos los últimos 10 correos (leídos o no leídos)
            # Puedes cambiar limit=10 a lo que necesites
            for msg in mailbox.fetch(limit=10, reverse=True):
                
                # Preparamos el objeto para la base de datos
                datos = {
                    "uid_imap": str(msg.uid),
                    "remitente": msg.from_,
                    "asunto": msg.subject,
                    "cuerpo": msg.text or msg.html or "",
                    "fecha_recepcion": msg.date.isoformat(),
                    # 'procesado' se deja en False por defecto en la BD
                    # 'es_spam_prediccion' se deja null hasta que la IA corra
                }
                
                # Guardamos en Supabase
                guardar_correo(datos)
                correos_nuevos += 1
                
        print(f"✅ Sincronización terminada. {correos_nuevos} correos procesados.")
        return correos_nuevos

    except Exception as e:
        print(f"❌ Error al conectar con Gmail: {e}")
        return 0