from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from src.database import obtener_dataset_entrenamiento
from src.utils import limpiar_texto

class SpamDetector:
    def __init__(self):
        self.pipeline = Pipeline([
            ('tfidf', TfidfVectorizer()),
            ('clf', LogisticRegression(solver='liblinear'))
        ])
        self.entrenado = False

    def entrenar(self):
        """Entrena el modelo con los datos de Supabase"""
        df = obtener_dataset_entrenamiento()
        X = df['texto_limpio']
        y = df['es_spam']
        self.pipeline.fit(X, y)
        self.entrenado = True
        return len(df)

    def predecir(self, texto_crudo):
        """Retorna (1/0, probabilidad)"""
        if not self.entrenado:
            self.entrenar()
            
        texto_limpio = limpiar_texto(texto_crudo)
        prediccion = self.pipeline.predict([texto_limpio])[0]
        probabilidad = self.pipeline.predict_proba([texto_limpio])[0][1]
        
        return int(prediccion), float(probabilidad)