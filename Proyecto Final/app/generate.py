from __future__ import annotations

import os
from typing import Any
from dotenv import load_dotenv, find_dotenv
from google import genai
from google.genai.errors import ClientError, ServerError

load_dotenv(find_dotenv())

PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODELS = [
    PRIMARY_MODEL,
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.8-flash",
]
ABSTENTION_TEXT = "No tengo evidencia suficiente en los documentos indexados para responder esa pregunta."


def _get_client() -> genai.Client:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Falta GOOGLE_API_KEY en el archivo .env.")
    return genai.Client(api_key=api_key)


def build_prompt(question: str, chunks: list[dict[str, Any]]) -> str:
    context_lines = []
    for c in chunks:
        context_lines.append(
            f"[{c['rank']}] (Fuente: {c['source']}, fragmento {c['chunk_index']})\n{c['text']}"
        )
    context_block = "\n\n".join(context_lines)

    return f"""Eres un asistente especializado EXCLUSIVAMENTE en la fabricación de objetos (crafteos) de Minecraft. Respondes preguntas ÚNICAMENTE con base en el contexto proporcionado.

Reglas estrictas:
1. Responde siempre en español, de forma clara, completa y bien estructurada.
2. Usa SOLO la información que aparece en los fragmentos del contexto. No uses conocimiento externo ni supongas datos.
3. Si la pregunta NO trata sobre cómo fabricar un objeto en Minecraft (por ejemplo, si preguntan sobre pociones, encantamientos, jefes o combate) o si el contexto NO contiene la receta, responde exactamente:
"{ABSTENTION_TEXT}"
4. Cita tus fuentes usando corchetes con el número del fragmento, por ejemplo [1] o [1][2], después de cada afirmación.

Estructura obligatoria de tu respuesta (cuando sí exista la receta en el contexto):
### Materiales necesarios
Redacta un párrafo explicando qué es el objeto, a qué categoría pertenece y para qué se utiliza en Minecraft según el contexto [1]. A continuación, presenta una lista con viñetas indicando la cantidad exacta de cada material necesario (aclarando si acepta cualquier tipo de madera, roca/adoquín o lana) y la cantidad de objetos que se obtienen al fabricarlo [1].

### Origen de los materiales
Para cada ingrediente necesario, redacta un punto detallado explicando dónde se encuentra, cómo se recolecta, mina o fabrica y qué herramientas se requieren según el contexto recuperado [1].

### Datos de cuadrícula
Incluye SIEMPRE al final de tu respuesta un bloque de código JSON exacto con las 9 posiciones de la mesa de crafteo tomadas del contexto (de izquierda a derecha y de arriba a abajo). Usa `"vacio"` para las casillas sin objeto y mantén exactamente los mismos identificadores del contexto (ejemplo: `"tablones_de_madera"`, `"roca"`, `"lingote_de_hierro"`, `"palo"`).

```json
{{
  "grid": [
    "pos1", "pos2", "pos3",
    "pos4", "pos5", "pos6",
    "pos7", "pos8", "pos9"
  ],
  "resultado": "nombre_del_objeto_final"
}}
```

Contexto recuperado:
{context_block}

Pregunta del usuario:
{question}
"""


def generate_answer(
    question: str,
    chunks: list[dict[str, Any]],
    min_score: float = 0.55,
) -> dict[str, Any]:
    if not chunks or chunks[0]["score"] < min_score:
        return {
            "answer": ABSTENTION_TEXT,
            "citations": chunks,
            "abstained": True,
        }

    client = _get_client()
    prompt = build_prompt(question, chunks)

    models_to_try = list(dict.fromkeys(FALLBACK_MODELS))
    response = None
    last_error = None

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            break
        except (ClientError, ServerError) as exc:
            last_error = exc
            continue

    if response is None:
        raise RuntimeError(
            f"Cuota agotada en los modelos configurados. Genera una API Key en un proyecto nuevo de Google AI Studio. Detalle: {last_error}"
        )

    answer_text = "".join(
        part.text
        for part in response.candidates[0].content.parts
        if getattr(part, "text", None)
    ).strip()

    abstained = (
        not answer_text
        or "no tengo evidencia suficiente" in answer_text.lower()
    )

    return {
        "answer": answer_text or ABSTENTION_TEXT,
        "citations": chunks,
        "abstained": abstained,
    }