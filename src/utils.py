import re

def limpiar_texto(texto):
    """
    Normaliza el texto: minúsculas, elimina caracteres especiales y espacios extra.
    """
    if not texto:
        return ""
    # Convertir a minúsculas
    texto = str(texto).lower()
    # Eliminar caracteres que no sean letras o espacios
    texto = re.sub(r'[^a-záéíóúñ\s]', '', texto)
    # Eliminar espacios múltiples
    texto = re.sub(r'\s+', ' ', texto).strip()
    return texto