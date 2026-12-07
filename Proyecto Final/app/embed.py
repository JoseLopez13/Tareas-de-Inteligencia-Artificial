from __future__ import annotations

import os
import time
from dotenv import load_dotenv, find_dotenv
from google import genai
from google.genai.errors import ClientError, ServerError

load_dotenv(find_dotenv())

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")


def _get_client() -> genai.Client:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Falta GOOGLE_API_KEY en el archivo .env.")
    return genai.Client(api_key=api_key)


def _embed_batch_with_retry(client: genai.Client, batch: list[str]) -> list[list[float]]:
    for attempt in range(4):
        try:
            response = client.models.embed_content(
                model=EMBEDDING_MODEL,
                contents=batch,
            )
            return [item.values for item in response.embeddings]
        except (ClientError, ServerError) as exc:
            if "429" in str(exc) or "503" in str(exc):
                if attempt == 3:
                    raise
                print(f"[Embed] Límite de tokens/minuto alcanzado. Esperando {25 * (attempt + 1)}s...")
                time.sleep(25 * (attempt + 1))
            else:
                raise
    return []


def embed_texts(texts: list[str], batch_size: int = 10) -> list[list[float]]:
    if not texts:
        return []
    client = _get_client()
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        all_embeddings.extend(_embed_batch_with_retry(client, batch))
        if i + batch_size < len(texts):
            time.sleep(5)  # Pausa entre lotes de 10 chunks para no saturar los 30k tokens/min

    return all_embeddings


def embed_query(query: str) -> list[float]:
    client = _get_client()
    return _embed_batch_with_retry(client, [query])[0]