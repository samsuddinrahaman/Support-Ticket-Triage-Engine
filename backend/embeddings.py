import os
from sentence_transformers import SentenceTransformer

class LocalEmbedder:
    def __init__(self):
        print("Loading local Sentence-Transformer model (all-MiniLM-L6-v2)...")
        # Downloads and caches the model on first import/call. 
        # Extremely fast on CPU, creates a 384-dimensional vector.
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        print("Model loaded successfully!")

    def embed(self, text: str) -> list[float]:
        if not text:
            return []
        # Encode text and convert the numpy array to a list of floats
        embedding = self.model.encode(text)
        return embedding.tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        embeddings = self.model.encode(texts)
        return [emb.tolist() for emb in embeddings]

# Singleton instance
embedder = LocalEmbedder()
