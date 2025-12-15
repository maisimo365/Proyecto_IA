import re

def limpiar_texto(texto):
    if not texto:
        return ""
        
    texto = str(texto).lower()
    texto = re.sub(r'https?://\S+|www\.\S+', '', texto)
    texto = re.sub(r'[^a-záéíóúñ\s]', '', texto)
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    return texto