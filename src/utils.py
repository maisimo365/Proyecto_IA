import re

def limpiar_texto(texto):
    """
    Normaliza el texto para el modelo de IA:
    1. Convierte a minúsculas.
    2. ELIMINA LINKS (URLs http/https/www).
    3. Elimina caracteres especiales y números.
    4. Elimina espacios extra.
    """
    if not texto:
        return ""
        
    # 1. Convertir a minúsculas (Redundante si n8n ya lo hace, pero seguro)
    texto = str(texto).lower()
    
    # 2. OBVIAR LINKS: Eliminar cualquier cosa que parezca una URL
    # Busca http, https o www seguido de cualquier cosa que no sea un espacio
    texto = re.sub(r'https?://\S+|www\.\S+', '', texto)
    
    # 3. Eliminar caracteres que no sean letras (a-z, ñ, tildes) o espacios
    # Esto termina de limpiar símbolos raros
    texto = re.sub(r'[^a-záéíóúñ\s]', '', texto)
    
    # 4. Eliminar espacios múltiples y recortar extremos
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    return texto