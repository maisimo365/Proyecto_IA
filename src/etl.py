import os
from imap_tools import MailBox, AND
from src.database import guardar_correo
from src.utils import limpiar_texto
from dotenv import load_dotenv

load_dotenv()

def sincronizar_inbox():
    host = os.getenv("IMAP_HOST")
    user = os.getenv("IMAP_USER")
    password = os.getenv("IMAP_PASS")
    
    correos_nuevos = 0
    
    print(f"🔌 Conectando a {user} para leer correos...")
    
    try:
        with MailBox(host).login(user, password) as mailbox:
            for msg in mailbox.fetch(limit=10, reverse=True):
                datos = {
                    "uid_imap": str(msg.uid),
                    "remitente": msg.from_,
                    "asunto": msg.subject,
                    "cuerpo": msg.text or msg.html or "",
                    "fecha_recepcion": msg.date.isoformat(),
                }
                
                guardar_correo(datos)
                correos_nuevos += 1
                
        print(f"✅ Sincronización terminada. {correos_nuevos} correos procesados.")
        return correos_nuevos

    except Exception as e:
        print(f"❌ Error al conectar con Gmail: {e}")
        return 0