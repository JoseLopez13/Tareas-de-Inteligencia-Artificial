from __future__ import annotations

from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.chunk import chunk_document, extract_text
from app.embed import embed_query, embed_texts
from app.generate import generate_answer
from app.store import add_chunks, query_similar, store_stats

app = FastAPI(
    title="Sistema RAG - Proyecto Final IA",
    description="API REST para ingestar documentos y responder preguntas con citas usando ChromaDB y Google AI.",
    version="1.0.0",
)


@app.on_event("startup")
def auto_indexar_corpus_oficial():
    stats = store_stats()
    if stats.get("indexed_chunks", 0) > 0:
        print(f"[Startup] Base vectorial lista en disco ({stats['indexed_chunks']} chunks).")
        return

    carpeta = Path("data_oficial")
    if not carpeta.exists():
        print("[Startup] No se encontró la carpeta 'data_oficial/'.")
        return

    archivos = sorted(carpeta.glob("*.md"))
    for archivo in archivos:
        text = extract_text(archivo.name, archivo.read_bytes())
        if not text:
            continue
        doc_chunks = chunk_document(
            filename=archivo.name,
            text=text,
            chunk_words=250,
            overlap=50,
        )
        if doc_chunks:
            print(f"[Startup] Indexando {archivo.name} ({len(doc_chunks)} chunks)...")
            vectors = embed_texts([c.text for c in doc_chunks])
            add_chunks(doc_chunks, vectors)

    total = store_stats().get("indexed_chunks", 0)
    print(f"[Startup] Indexación inicial completada. Total en ChromaDB: {total} chunks.")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, description="Pregunta del usuario")
    top_k: int = Field(default=3, ge=1, le=10, description="Cantidad de chunks a recuperar")
    min_score: float = Field(default=0.55, ge=0.0, le=1.0, description="Similitud coseno mínima")


class CitationItem(BaseModel):
    rank: int
    source: str
    title: str
    chunk_index: int
    text: str
    score: float


class QueryResponse(BaseModel):
    answer: str
    citations: list[CitationItem]
    abstained: bool


@app.get("/health")
def health():
    try:
        stats = store_stats()
        return {"status": "ok", "chroma": "connected", **stats}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Error conectando a ChromaDB: {exc}")


@app.post("/ingest")
async def ingest(
    files: list[UploadFile] = File(...),
    chunk_words: int = Form(default=250),
    overlap: int = Form(default=50),
):
    if not files:
        raise HTTPException(status_code=400, detail="Debes enviar al menos un archivo.")
    if overlap >= chunk_words:
        raise HTTPException(status_code=400, detail="overlap debe ser menor que chunk_words.")

    all_chunks = []
    processed_files: list[str] = []

    try:
        for file in files:
            raw_bytes = await file.read()
            text = extract_text(file.filename or "documento.txt", raw_bytes)
            if not text:
                continue
            doc_chunks = chunk_document(
                filename=file.filename or "documento.txt",
                text=text,
                chunk_words=chunk_words,
                overlap=overlap,
            )
            all_chunks.extend(doc_chunks)
            processed_files.append(file.filename or "documento.txt")

        if not all_chunks:
            raise HTTPException(
                status_code=400,
                detail="No se pudo extraer texto válido (verifica que los PDF no sean solo imágenes escaneadas).",
            )

        vectors = embed_texts([c.text for c in all_chunks])
        indexed_count = add_chunks(all_chunks, vectors)

        return {
            "documents_indexed": len(processed_files),
            "chunks_indexed": indexed_count,
            "files": processed_files,
        }
    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error durante la ingesta: {exc}")


@app.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="La pregunta no puede estar en blanco.")

    try:
        q_vec = embed_query(question)
        hits = query_similar(q_vec, top_k=payload.top_k)
        result = generate_answer(
            question=question,
            chunks=hits,
            min_score=payload.min_score,
        )
        return QueryResponse(**result)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error procesando la consulta: {exc}")