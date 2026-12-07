# ⛏️ Craft RAG — Asistente de Crafteos de Minecraft

Sistema RAG (**Streamlit + FastAPI + ChromaDB + Google AI**) para consultar recetas de fabricación (*crafteos*) de Minecraft con citas verificables `[n]` y mesa de trabajo 3×3.

**Equipo:** López Carrillo José Luis, May Juarez Andros Alberto y Ordoñez Aviles Gael de Jesus.

## 1. Corpus e Indexación (`data_oficial/` y `chroma/`)
* **Fuente del corpus:** 10 documentos Markdown incluidos en `data_oficial/`, obtenidos desde la API pública de la Wiki oficial de Minecraft (`https://es.minecraft.wiki/api.php`) con `descargar_oficial.py`.
* **Descarga opcional:** Para volver a descargar los `.md` desde la API de la wiki, ejecutar:
  ```powershell
  python descargar_oficial.py --forzar
  ```
* **Creación de `chroma/` en disco:** Tanto `chroma/` como `.env` están en `.gitignore` y no se suben al repositorio. Al ejecutar `uvicorn` por primera vez, FastAPI lee automáticamente los `.md` de `data_oficial/`, los divide en chunks, genera sus embeddings con Google AI (`gemini-embedding-001`) y guarda el índice vectorial persistente en `chroma/` dentro del disco local.

## 2. Obtener `GOOGLE_API_KEY` en Google AI Studio
1. Ingresa a [Google AI Studio](https://aistudio.google.com/) con tu cuenta de Google.
2. Selecciona **Get API key** → **Create API key**.
3. Copia la clave generada para configurarla en tu archivo `.env`.

## 3. Instalación y Ejecución

### Crear entorno virtual (`venv`) e instalar dependencias
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Crear `.env` y exportar la clave
```powershell
copy .env.example .env
```
Edita `.env` con tu clave (este archivo no se sube a Git):
```env
GOOGLE_API_KEY=tu_clave_de_google_ai_studio
GEMINI_MODEL=gemini-3.5-flash-lite
EMBEDDING_MODEL=gemini-embedding-001
```
*(Opcional en sesión de PowerShell: `$env:GOOGLE_API_KEY="tu_clave"`).*

### Levantar API (FastAPI) y UI (Streamlit)
En la **Terminal 1** (con `venv` activo), levanta FastAPI para indexar y servir la API:
```powershell
uvicorn app.main:app --reload --port 8000
```

En una **Terminal 2** (con `venv` activo), levanta la interfaz web:
```powershell
streamlit run ui/streamlit_app.py
```
Abre `http://localhost:8501` en el navegador (y `http://127.0.0.1:8000/docs` para probar los endpoints en Swagger).

## 4. Criterio de Abstención y Pruebas
* **Regla de abstención:** Se aplica un umbral de similitud coseno **`min_score = 0.55`**. Si ningún chunk recuperado alcanza ese puntaje, la API se abstiene automáticamente (`abstained = True`) sin invocar al modelo generativo. Además, el prompt instruye estrictamente a Gemini a responder *"No tengo evidencia suficiente en los documentos indexados para responder esa pregunta"* si el contexto recuperado no cubre la consulta.
* **Probar una pregunta:**
  * **En dominio:** *"¿Cómo se craftea un pico de diamante?"* (devuelve la receta con citas `[1]`, scores y cuadrícula 3×3).
  * **Fuera de dominio:** *"¿Cómo se derrota al Dragón del End?"* (activa la abstención sin inventar información).