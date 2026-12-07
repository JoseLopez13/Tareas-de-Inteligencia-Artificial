from __future__ import annotations

import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from pypdf import PdfReader


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    title: str
    chunk_index: int
    text: str


def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    if suffix in {".txt", ".md"}:
        return content.decode("utf-8", errors="ignore").strip()
    raise ValueError(f"Formato no soportado: {suffix}. Usa .pdf, .txt o .md")


def split_words(words: list[str], chunk_words: int, overlap: int) -> list[list[str]]:
    if not words:
        return []
    if len(words) <= chunk_words:
        return [words]
    step = max(1, chunk_words - overlap)
    windows: list[list[str]] = []
    i = 0
    while i < len(words):
        windows.append(words[i : i + chunk_words])
        if i + chunk_words >= len(words):
            break
        i += step
    return windows


def chunk_document(
    filename: str,
    text: str,
    chunk_words: int = 250,
    overlap: int = 50,
) -> list[Chunk]:
    title = Path(filename).stem
    chunks: list[Chunk] = []

    # Si el Markdown está dividido por recetas (## Nombre del objeto), mantener cada receta intacta
    if re.search(r"^##\s+", text, flags=re.MULTILINE):
        sections = [s.strip() for s in re.split(r"\n(?=##\s+)", text) if s.strip()]
        idx = 0
        for sec in sections:
            sec = re.sub(r"\n+---\s*$", "", sec).strip()
            if sec.startswith("# ") and "\n## " not in sec:
                continue
            words = sec.split()
            if len(words) <= 450:
                chunks.append(
                    Chunk(
                        id=f"{filename}::chunk_{idx}",
                        source=filename,
                        title=title,
                        chunk_index=idx,
                        text=sec,
                    )
                )
                idx += 1
            else:
                for window in split_words(words, chunk_words=chunk_words, overlap=overlap):
                    chunks.append(
                        Chunk(
                            id=f"{filename}::chunk_{idx}",
                            source=filename,
                            title=title,
                            chunk_index=idx,
                            text=" ".join(window),
                        )
                    )
                    idx += 1
        return chunks

    words = text.split()
    windows = split_words(words, chunk_words=chunk_words, overlap=overlap)
    for idx, window in enumerate(windows):
        chunks.append(
            Chunk(
                id=f"{filename}::chunk_{idx}",
                source=filename,
                title=title,
                chunk_index=idx,
                text=" ".join(window),
            )
        )
    return chunks