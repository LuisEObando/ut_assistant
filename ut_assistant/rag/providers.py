# rag/providers.py
import os
import numpy as np

EMB_DIM = int(os.getenv("EMBEDDINGS_DIM", "1536"))
EMBED_PROVIDER = os.getenv("EMBEDDINGS_PROVIDER", "openai")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")


class Embeddings:
    _local_model = None

    @staticmethod
    def embed_texts(texts):
        if EMBED_PROVIDER == "openai":
            from openai import OpenAI
            client = OpenAI()
            model = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")
            out = client.embeddings.create(model=model, input=texts)
            return [np.array(e.embedding, dtype="float32") for e in out.data]
        else:
            # LOCAL (sentence-transformers)
            if Embeddings._local_model is None:
                from sentence_transformers import SentenceTransformer
                # Modelo pequeño, rápido y suficiente (dim=384)
                Embeddings._local_model = SentenceTransformer(
                    os.getenv("LOCAL_EMBED_MODEL", "all-MiniLM-L6-v2")
                )
            vecs = Embeddings._local_model.encode(texts, normalize_embeddings=True)
            out = []
            for v in vecs:
                v = np.array(v, dtype="float32")
                # Ajustar dimensión a EMB_DIM (1536 por defecto en tu DB):
                if v.shape[0] < EMB_DIM:
                    v = np.pad(v, (0, EMB_DIM - v.shape[0]))   # rellena con ceros
                elif v.shape[0] > EMB_DIM:
                    v = v[:EMB_DIM]                            # recorta
                out.append(v)
            return out

class LLM:
    @staticmethod
    def chat(messages):
        if LLM_PROVIDER == "openai":
            from openai import OpenAI
            client = OpenAI()
            model = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
            resp = client.chat.completions.create(model=model, messages=messages, temperature=0.2)
            return resp.choices[0].message.content
        # Fallback (por ahora no lo usamos en el pipeline de assistant)
        return "[dummy] LLM desactivado (usa retrieval + plantilla)."
