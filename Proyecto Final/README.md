# ⛏️ Craft RAG — Asistente Inteligente de Crafteos de Minecraft

**Craft RAG** es una solución de consulta técnica basada en **Generación Aumentada por Recuperación (RAG)** diseñada para ofrecer recetas de fabricación (*crafteos*) de Minecraft en español con precisión verificable y cero alucinaciones.

A diferencia de un chatbot convencional, el sistema ancla cada respuesta exclusivamente en documentación oficial indexada, entrega **citas rastreables `[n]`** con puntajes de similitud coseno, renderiza visualmente la **mesa de crafteo 3×3** con íconos locales y se abstiene automáticamente ante preguntas fuera de su base de conocimiento.

**Equipo de desarrollo:** López Carrillo José Luis, May Juarez Andros Alberto y Ordoñez Aviles Gael de Jesus  
**Institución:** Facultad de Matemáticas — Universidad Autónoma de Yucatán (Inteligencia Artificial)

---

## 🎥 Video de Demostración

* **Enlace en YouTube:** [Ver demostración completa de Craft RAG](https://1drv.ms/v/c/ed61dec6ead6db5f/IQBwYfWFtv2aTLMR1SKNU38pAYlll20kQHhVKVMPtmDAza0?e=2uYW9Z)
* **Contenido del video:**
  1. Consulta en **Streamlit** (`http://localhost:8501`) mostrando la receta generada, renderizado de mesa 3×3, citas `[1]` y puntajes de similitud (*scores*).
  2. Validación de la misma consulta directamente en **FastAPI Swagger** (`http://127.0.0.1:8000/docs` mediante `POST /query`).
  3. Prueba de **abstención fuera de dominio** ante preguntas sin respaldo en el corpus.

---

## 1. Arquitectura y Funcionamiento del Producto

El sistema opera bajo una arquitectura desacoplada cliente-servidor dividida en cuatro componentes principales:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│  FRONTEND — Streamlit (Puerto 8501)                                     │
│  • Interfaz temática, botones de prueba rápida y carga de documentos    │
│  • Renderizado visual de cuadrícula 3×3 con sprites PNG (ui/assets/)    │
│  • Panel desplegable de evidencia (fragmentos fuente y scores)          │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ HTTP / JSON (REST)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  BACKEND — FastAPI + Uvicorn (Puerto 8000)                              │
│  • GET  /health  → Estado del servicio y conteo de chunks indexados     │
│  • POST /ingest  → Extracción, particionado e indexación de documentos  │
│  • POST /query   → Orquestación RAG, umbral de abstención y respuesta   │
└──────────┬────────────────────────┬─────────────────────────┬───────────┘
           │                        │                         │
           ▼                        ▼                         ▼
┌────────────────────┐   ┌────────────────────┐   ┌───────────────────────┐
│  Google AI         │   │  ChromaDB          │   │  Google AI            │
│  Embeddings        │   │  Índice Vectorial  │   │  Generación           │
│  gemini-embedding- │   │  Persistencia en   │   │  gemini-3.5-flash-    │
│  001               │   │  disco (chroma/)   │   │  lite                 │
└────────────────────┘   └────────────────────┘   └───────────────────────┘
```

### Roles de cada tecnología en el flujo de datos

| Componente | Módulo | Función dentro del sistema |
| :--- | :--- | :--- |
| **UI en Streamlit** | `ui/streamlit_app.py` | Actúa estrictamente como cliente HTTP de FastAPI (sin acceso directo a la base vectorial ni a los modelos). Envía consultas, muestra citas `[n]`, alertas de abstención, puntajes de similitud y dibuja la mesa 3×3 a partir del JSON estructurado. |
| **API en FastAPI** | `app/main.py` | Orquesta todo el ciclo de vida: valida entradas con Pydantic, ejecuta la auto-indexación inicial al arrancar y expone documentación interactiva en `/docs`. |
| **Google AI (Embeddings)** | `app/embed.py` | Utiliza **`gemini-embedding-001`** para transformar tanto los fragmentos del corpus como las preguntas del usuario en vectores densos dentro del mismo espacio semántico. |
| **ChromaDB (Índice)** | `app/store.py` | Administra la colección persistente en disco (`chroma/`) bajo métrica coseno (`hnsw:space: cosine`), almacenando texto, metadatos (`source`, `title`, `chunk_index`) y vectores calculados por Google AI para ejecutar búsquedas rápidas de vecinos más cercanos (*top-k*). |
| **Google AI (Generación)** | `app/generate.py` | Utiliza **`gemini-3.5-flash-lite`** para redactar respuestas concisas en español basadas únicamente en los *top-k* fragmentos recuperados, insertando citas `[n]` y el bloque JSON de la cuadrícula 3×3. |

---

## 2. Corpus Oficial, Particionado e Indexación (`data_oficial/` y `chroma/`)

* **Fuente oficial del corpus:** 10 documentos Markdown incluidos en `data_oficial/` (más de 16,000 palabras organizadas por categorías), extraídos desde la API pública de la Wiki oficial de Minecraft (`https://es.minecraft.wiki/api.php`) mediante `descargar_oficial.py`.
* **Descarga / actualización opcional:** Para volver a extraer los `.md` directamente desde la API de la wiki, ejecutar:
  ```powershell
  python descargar_oficial.py --forzar
  ```
* **Estrategia híbrida de particionado (`app/chunk.py`):**
  1. *Particionado semántico por receta (`##`):* Divide los `.md` por encabezados de segundo nivel (`## Objeto`), conservando cada receta completa en un solo chunk (hasta **450 palabras**) para no separar los materiales de su cuadrícula 3×3.
  2. *Ventana deslizante con solape (`250` palabras / `50` de overlap):* Se aplica si una sección supera las 450 palabras o al subir archivos planos (`.txt`, `.pdf`) desde `/ingest`, manteniendo continuidad entre fragmentos consecutivos.
* **Generación automática de `chroma/` en disco:** Tanto `chroma/` (índice binario local) como `.env` (claves privadas) están excluidos en `.gitignore` y no se suben al repositorio. Al iniciar FastAPI con `uvicorn` por primera vez, el servidor lee automáticamente los 10 archivos de `data_oficial/`, los divide en **138 chunks**, solicita sus embeddings a Google AI y guarda el índice persistente en `chroma/`.

---

## 3. Obtener `GOOGLE_API_KEY` en Google AI Studio

1. Ingresa a [Google AI Studio](https://aistudio.google.com/) e inicia sesión con tu cuenta de Google.
2. En el menú lateral, selecciona **Get API key** → **Create API key**.
3. Copia la clave generada para configurarla en tu archivo `.env` local.

---

## 4. Instalación y Ejecución

### 1. Crear entorno virtual (`venv`) e instalar dependencias

**En Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**En Windows (Git Bash):**
```bash
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
```

**En Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Crear `.env` y exportar la clave
Copia la plantilla `.env.example` (este archivo no se sube a Git):
* **Windows (PowerShell / CMD):** `copy .env.example .env`
* **Linux / macOS / Git Bash:** `cp .env.example .env`

Edita `.env` con tu clave de Google AI Studio:
```env
GOOGLE_API_KEY=tu_clave_de_google_ai_studio
GEMINI_MODEL=gemini-3.5-flash-lite
EMBEDDING_MODEL=gemini-embedding-001
```
*(Opcional en sesión de PowerShell: `$env:GOOGLE_API_KEY="tu_clave"`, o en Bash: `export GOOGLE_API_KEY="tu_clave"`).*

### 3. Levantar API (FastAPI) y UI (Streamlit)
En la **Terminal 1** (con `venv` activo), levanta FastAPI para indexar el corpus y servir la API:
```bash
uvicorn app.main:app --reload --port 8000
```

> **Nota sobre el primer arranque:** Como la carpeta `chroma/` se genera localmente y no se incluye en el repositorio, la primera vez que ejecutes `uvicorn` el servidor tardará entre **1 y 2 minutos** mientras vectoriza los **138 chunks** y realiza pausas automáticas por el límite de tokens por minuto de la capa gratuita de la API antes de abrir el puerto `8000`. Los arranques posteriores serán inmediatos.

En una **Terminal 2** (con `venv` activo), levanta la interfaz web:
```bash
streamlit run ui/streamlit_app.py
```
* **Interfaz de usuario (Streamlit):** `http://localhost:8501`
* **Documentación interactiva de la API (Swagger):** `http://127.0.0.1:8000/docs`

---

## 5. Criterio de Abstención y Pruebas de Validación

* **Regla de abstención en dos capas (`app/generate.py`):**
  1. *Umbral de similitud coseno (`min_score = 0.55`):* Si ningún fragmento recuperado por ChromaDB alcanza al menos **`0.55`** de similitud con la pregunta, la API interrumpe el flujo, marca `abstained = True` y se abstiene sin consumir llamadas al modelo generativo.
  2. *Anclaje estricto en el prompt:* Si una consulta ajena supera el umbral por coincidencia léxica general, las instrucciones del sistema obligan a Gemini a responder únicamente con evidencia textual del contexto recuperado y a emitir *"No tengo evidencia suficiente en los documentos indexados para responder esa pregunta"* cuando no exista la receta.
* **Consultas de prueba:**
  * **En dominio:** *"¿Cómo se craftea un pico de diamante?"* → Devuelve materiales, citas `[1]`, scores y cuadrícula 3×3.
  * **Fuera de dominio:** *"¿Cómo se derrota al Dragón del End?"* → Activa la abstención (`abstained = True`) sin inventar información.