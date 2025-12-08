import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

def enviar_correo_prueba(asunto, cuerpo):
    """
    Envía un correo desde EMAIL_SENDER (Servineo) hacia IMAP_USER (Sideral).
    Retorna: (Exito: bool, Mensaje: str)
    """
    # Credenciales de envío (Servineo)
    sender_email = os.getenv("EMAIL_SENDER")
    sender_password = os.getenv("EMAIL_SENDER_PASS")
    
    # Destinatario (Sideral)
    receiver_email = os.getenv("IMAP_USER")
    
    # Configuración SMTP (Gmail)
    smtp_server = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", 587))

    # Validaciones básicas
    if not sender_email or not sender_password:
        return False, "❌ Error: Faltan credenciales SMTP (EMAIL_SENDER) en .env"
    
    if not receiver_email:
        return False, "❌ Error: Falta destinatario (IMAP_USER) en .env"

    # Crear el mensaje
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = asunto
    msg.attach(MIMEText(cuerpo, 'plain'))

    try:
        # Conexión Segura con Gmail
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls() # Encriptación TLS
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()
        return True, f"✅ Correo enviado a {receiver_email}"
    except Exception as e:
        return False, f"❌ Error de envío: {str(e)}"