import base64
import json
import os
import re
from pathlib import Path
import requests
import streamlit as st

API_URL = os.getenv("RAG_API_URL", "http://127.0.0.1:8000")
ASSETS_DIR = Path(__file__).parent / "assets"

st.set_page_config(
    page_title="WikiCraft RAG — Crafteos de Minecraft",
    page_icon="⛏️",
    layout="wide",
)

# Inicializar estado de sesión
if "last_response" not in st.session_state:
    st.session_state["last_response"] = None
if "last_question" not in st.session_state:
    st.session_state["last_question"] = ""
if "history" not in st.session_state:
    st.session_state["history"] = []
if "pending_question" not in st.session_state:
    st.session_state["pending_question"] = None
if "search_input" not in st.session_state:
    st.session_state["search_input"] = ""


def _load_sprite_b64(candidates: list[str]) -> str | None:
    """Busca el primer sprite disponible en ui/assets/ y lo devuelve en base64."""
    for name in candidates:
        path = ASSETS_DIR / f"{name}.png"
        if path.exists():
            return base64.b64encode(path.read_bytes()).decode("utf-8")
    if ASSETS_DIR.exists():
        any_png = next(ASSETS_DIR.glob("*.png"), None)
        if any_png:
            return base64.b64encode(any_png.read_bytes()).decode("utf-8")
    return None


def _sprite_img_tag(candidates: list[str], size: int = 36, alt: str = "Sprite") -> str:
    b64 = _load_sprite_b64(candidates)
    if not b64:
        return f'<span style="font-size:{size - 6}px;">⛏️</span>'
    return (
        f'<img src="data:image/png;base64,{b64}" alt="{alt}" '
        f'style="width:{size}px; height:{size}px; image-rendering:pixelated; object-fit:contain;" />'
    )


def _get_item_html(item_id: str) -> str:
    """Devuelve la imagen PNG en base64 si existe en ui/assets/, o una etiqueta limpia."""
    clean_id = item_id.strip().lower()
    if not clean_id or clean_id in ("vacio", "vacío", "none", "null"):
        return ""

    label = clean_id.replace("_", " ").capitalize()
    img_path = ASSETS_DIR / f"{clean_id}.png"

    if img_path.exists():
        b64 = base64.b64encode(img_path.read_bytes()).decode("utf-8")
        return (
            f'<img src="data:image/png;base64,{b64}" alt="{label}" title="{label}" '
            f'style="width:44px; height:44px; image-rendering:pixelated; object-fit:contain;" />'
        )

    return (
        f'<span title="{label}" style="font-size:11px; font-weight:600; color:#1e1e1e; '
        f'text-align:center; line-height:1.1; padding:2px; word-break:break-word;">{label}</span>'
    )


def inject_minecraft_theme() -> None:
    """Inyecta estilos CSS inspirados en la interfaz clásica de Minecraft."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');

        /* Banner principal estilo bloque de césped/piedra */
        .mc-hero {
            background: linear-gradient(180deg, #2b2b2b 0%, #1f1f1f 100%);
            border-top: 6px solid #5D9B3A;
            border-left: 3px solid #4A4A4A;
            border-right: 3px solid #121212;
            border-bottom: 4px solid #121212;
            border-radius: 6px;
            padding: 18px 24px;
            margin-bottom: 18px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.45);
        }
        .mc-hero-left {
            display: flex;
            align-items: center;
            gap: 16px;
        }
        .mc-hero-icon-box {
            width: 62px;
            height: 62px;
            background-color: #8B8B8B;
            border-top: 3px solid #373737;
            border-left: 3px solid #373737;
            border-right: 3px solid #FFFFFF;
            border-bottom: 3px solid #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        .mc-pixel-title {
            font-family: 'Press Start 2P', monospace;
            font-size: 20px;
            color: #FFFFFF;
            text-shadow: 3px 3px 0px #151515;
            margin: 0 0 8px 0;
            line-height: 1.35;
        }
        .mc-pixel-subtitle {
            font-family: 'VT323', monospace;
            font-size: 20px;
            color: #A8E063;
            margin: 0;
            letter-spacing: 0.4px;
        }
        .mc-badge-pill {
            background-color: #373737;
            border: 2px solid #555555;
            color: #E0E0E0;
            font-family: 'VT323', monospace;
            font-size: 18px;
            padding: 6px 12px;
            border-radius: 4px;
            white-space: nowrap;
        }

        /* Botón principal de formulario estilo botón verde de Minecraft */
        div[data-testid="stFormSubmitButton"] button {
            background-color: #3C8527 !important;
            color: #FFFFFF !important;
            font-weight: 700 !important;
            border-radius: 4px !important;
            border-top: 3px solid #6CC349 !important;
            border-left: 3px solid #6CC349 !important;
            border-right: 3px solid #235216 !important;
            border-bottom: 3px solid #235216 !important;
            text-shadow: 1px 1px 0px #1B3F11 !important;
            padding: 0.45rem 1.3rem !important;
            transition: transform 0.08s ease, background-color 0.15s ease !important;
        }
        div[data-testid="stFormSubmitButton"] button:hover {
            background-color: #49A030 !important;
            transform: translateY(-1px);
        }

        /* Tarjetas de información estilo inventario */
        .mc-info-card {
            background-color: #2A2A2A;
            border-top: 3px solid #4E4E4E;
            border-left: 3px solid #4E4E4E;
            border-right: 3px solid #141414;
            border-bottom: 3px solid #141414;
            border-radius: 6px;
            padding: 16px 18px;
            margin-top: 18px;
            height: 100%;
        }
        .mc-info-card h4 {
            font-family: 'VT323', monospace;
            font-size: 23px;
            color: #FFEA61;
            margin: 0 0 6px 0;
        }
        .mc-info-card p {
            font-size: 14px;
            color: #D6D6D6;
            margin: 0;
            line-height: 1.45;
        }

        /* Banner HUD de Creadores (estilo logro / notificación Minecraft) */
        .mc-hud-wrapper {
            display: flex;
            justify-content: flex-end;
            align-items: center;
            gap: 10px;
            margin-top: 28px;
            padding-top: 12px;
            border-top: 1px solid #333333;
        }
        .mc-hud-toast {
            display: inline-flex;
            align-items: stretch;
            background-color: #595655;
            border: 3px solid #181818;
            box-shadow: inset 2px 2px 0px #8C8988, inset -2px -2px 0px #363433, 0 4px 12px rgba(0,0,0,0.45);
        }
        .mc-hud-avatar {
            width: 58px;
            background-color: #F4F4F4;
            border-right: 3px solid #181818;
            box-shadow: inset 2px 2px 0px #FFFFFF, inset -2px -2px 0px #BDBDBD;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 4px;
        }
        .mc-hud-body {
            padding: 8px 16px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .mc-hud-tag {
            font-family: 'VT323', monospace;
            font-size: 18px;
            color: #FFEA61;
            line-height: 1.1;
            letter-spacing: 0.4px;
        }
        .mc-hud-names {
            font-family: 'VT323', monospace;
            font-size: 20px;
            color: #FFFFFF;
            text-shadow: 1px 1px 0px #222222;
            line-height: 1.2;
        }
        .mc-hud-badge {
            width: 48px;
            height: 48px;
            background-color: #3C8527;
            border: 3px solid #181818;
            box-shadow: inset 2px 2px 0px #6CC349, inset -2px -2px 0px #235216;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 22px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header_banner() -> None:
    left_icon = _sprite_img_tag(["mesa_de_trabajo", "pico_de_diamante"], size=46, alt="Mesa de trabajo")
    right_icon = _sprite_img_tag(["pico_de_diamante", "espada_de_diamante"], size=36, alt="Pico de diamante")
    st.markdown(
        f"""
        <div class="mc-hero">
            <div class="mc-hero-left">
                <div class="mc-hero-icon-box">{left_icon}</div>
                <div>
                    <div class="mc-pixel-title">Craft RAG</div>
                    <p class="mc-pixel-subtitle">Asistente Inteligente de Crafteos &amp; Mesa de Trabajo Interactiva</p>
                </div>
            </div>
            <div class="mc-badge-pill">{right_icon} Corpus Oficial • ChromaDB + Gemini</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_crafting_grid(grid_items: list[str], result_item: str) -> None:
    """Dibuja una mesa de crafteo estilo Minecraft en HTML/CSS."""
    padded_grid = (grid_items + ["vacio"] * 9)[:9]
    slots_html = ""
    for item in padded_grid:
        content = _get_item_html(item)
        slots_html += f'<div class="mc-slot">{content}</div>'

    result_html = _get_item_html(result_item)
    result_label = result_item.replace("_", " ").capitalize()

    html_block = f"""
    <style>
        .mc-bench {{
            display: inline-flex;
            align-items: center;
            gap: 18px;
            background-color: #C6C6C6;
            padding: 18px 22px;
            border-radius: 6px;
            border-top: 3px solid #FFFFFF;
            border-left: 3px solid #FFFFFF;
            border-right: 3px solid #555555;
            border-bottom: 3px solid #555555;
            margin: 12px 0 18px 0;
            font-family: sans-serif;
        }}
        .mc-grid-3x3 {{
            display: grid;
            grid-template-columns: repeat(3, 60px);
            grid-template-rows: repeat(3, 60px);
            gap: 4px;
        }}
        .mc-slot {{
            width: 60px;
            height: 60px;
            background-color: #8B8B8B;
            border-top: 2px solid #373737;
            border-left: 2px solid #373737;
            border-right: 2px solid #FFFFFF;
            border-bottom: 2px solid #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
            box-sizing: border-box;
        }}
        .mc-slot-result {{
            width: 72px;
            height: 72px;
            background-color: #8B8B8B;
            border-top: 3px solid #373737;
            border-left: 3px solid #373737;
            border-right: 3px solid #FFFFFF;
            border-bottom: 3px solid #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
            box-sizing: border-box;
        }}
        .mc-arrow {{
            font-size: 32px;
            font-weight: bold;
            color: #555555;
            user-select: none;
        }}
    </style>
    <div class="mc-bench">
        <div class="mc-grid-3x3">
            {slots_html}
        </div>
        <div class="mc-arrow">➔</div>
        <div style="display:flex; flex-direction:column; align-items:center; gap:4px;">
            <div class="mc-slot-result">{result_html}</div>
            <span style="font-size:12px; font-weight:bold; color:#333333;">{result_label}</span>
        </div>
    </div>
    """
    st.markdown(html_block, unsafe_allow_html=True)


def display_structured_answer(raw_answer: str) -> None:
    """Extrae el JSON de la cuadrícula y coloca el grid entre Materiales y Origen."""
    grid_data = None
    json_match = re.search(r"```json\s*(\{.*?\})\s*```", raw_answer, re.DOTALL)

    if json_match:
        try:
            grid_data = json.loads(json_match.group(1))
        except json.JSONDecodeError:
            grid_data = None

    clean_text = re.sub(r"###\s*Datos de cuadr[ií]cula.*", "", raw_answer, flags=re.DOTALL | re.IGNORECASE)
    clean_text = re.sub(r"```json\s*\{.*?\}\s*```", "", clean_text, flags=re.DOTALL).strip()

    parts = re.split(r"(?=###\s*Origen de los materiales)", clean_text, maxsplit=1, flags=re.IGNORECASE)

    st.markdown(parts[0].strip())

    if grid_data and isinstance(grid_data.get("grid"), list):
        render_crafting_grid(grid_data["grid"], grid_data.get("resultado", ""))

    if len(parts) > 1:
        st.markdown(parts[1].strip())


def render_empty_state_showcase() -> None:
    """Muestra las tres tarjetas de arquitectura del sistema en la pantalla inicial."""
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="mc-info-card">
                <h4>📚 Base Documental Oficial</h4>
                <p>Recetas extraídas directamente de <b>es.minecraft.wiki</b> mediante su API, organizadas en 10 archivos Markdown por categoría.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="mc-info-card">
                <h4>🧭 Búsqueda Vectorial (ChromaDB)</h4>
                <p>Cada consulta se transforma con <b>gemini-embedding-001</b> para recuperar los fragmentos más relevantes mediante similitud coseno.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="mc-info-card">
                <h4>🛡️ Citas y Control de Abstención</h4>
                <p>Las respuestas incluyen citas verificables <b>[1]</b>, cuadrícula 3×3 y rechazo automático ante preguntas fuera del corpus.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_creators_hud() -> None:
    """Banner inferior estilo notificación/logro de Minecraft con los creadores."""
    avatar_html = _sprite_img_tag(["ojo_de_ender", "bloque_de_diamante", "mesa_de_trabajo"], size=42, alt="Equipo")
    st.markdown(
        f"""
        <div class="mc-hud-wrapper">
            <div class="mc-hud-toast">
                <div class="mc-hud-avatar">{avatar_html}</div>
                <div class="mc-hud-body">
                    <div class="mc-hud-tag">Proyecto Final • Inteligencia Artificial</div>
                    <div class="mc-hud-names">Andros May &bull; José Luis &bull; Gael Ordoñez</div>
                </div>
            </div>
            <div class="mc-hud-badge" title="WikiCraft RAG v1.0">⛏️</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Aplicar tema visual
inject_minecraft_theme()

# Verificar estado del corpus precargado
indexed_chunks = 0
api_ok = False
try:
    health = requests.get(f"{API_URL}/health", timeout=5).json()
    indexed_chunks = health.get("indexed_chunks", 0)
    api_ok = True
except Exception:
    api_ok = False

with st.sidebar:
    st.header("Estado del Sistema")
    if api_ok and indexed_chunks > 0:
        st.success(f"🟢 Base de conocimiento lista\n\n**{indexed_chunks} fragmentos** indexados de Minecraft Wiki Oficial.")
    elif api_ok:
        st.warning("🟡 API activa, pero sin documentos indexados en `data_oficial/`.")
    else:
        st.error("🔴 API desconectada (enciende FastAPI en el puerto 8000).")

    st.divider()
    top_k = st.slider("Fragmentos de contexto (Top-k)", min_value=1, max_value=8, value=3)
    st.caption("Fuente: es.minecraft.wiki (MediaWiki API)")
    
    st.divider()
    with st.expander("📤 Indexar documentos extra"):
        uploaded_files = st.file_uploader(
            "Sube archivos (.md, .txt, .pdf)",
            type=["md", "txt", "pdf"],
            accept_multiple_files=True,
        )
        if st.button("Indexar en ChromaDB", use_container_width=True):
            if not uploaded_files:
                st.warning("Selecciona al menos un archivo.")
            elif not api_ok:
                st.error("Enciende FastAPI primero.")
            else:
                files_payload = [
                    ("files", (f.name, f.getvalue(), f.type or "application/octet-stream"))
                    for f in uploaded_files
                ]
                with st.spinner("Fragmentando e incrustando..."):
                    r = requests.post(f"{API_URL}/ingest", files=files_payload, timeout=120)
                    if r.status_code == 200:
                        info = r.json()
                        st.success(f"✅ {info['documents_indexed']} doc(s) / {info['chunks_indexed']} chunks indexados.")
                        st.rerun()
                    else:
                        st.error(f"Error: {r.json().get('detail', r.text)}")

    if st.session_state["history"]:
        st.divider()
        st.subheader("🕒 Consultas recientes")
        for idx, item in enumerate(reversed(st.session_state["history"][-6:])):
            if st.button(f"🔎 {item['question']}", key=f"hist_{idx}", use_container_width=True):
                st.session_state["last_question"] = item["question"]
                st.session_state["last_response"] = item["response"]
                st.session_state["pending_question"] = item["question"]
                st.rerun()

# Renderizar encabezado principal
render_header_banner()

# Procesar consulta automática si se pulsó una sugerencia rápida
auto_question: str | None = None
if st.session_state["pending_question"] is not None:
    st.session_state["search_input"] = st.session_state["pending_question"]
    if st.session_state.get("run_pending_query", False):
        auto_question = st.session_state["pending_question"]
        st.session_state["run_pending_query"] = False
    st.session_state["pending_question"] = None

# Cuadro de búsqueda con ícono Minecraft
search_icon = _sprite_img_tag(["catalejo", "brujula", "pico_de_diamante"], size=24, alt="Buscar")
st.markdown(
    f'<div style="display:flex; align-items:center; gap:8px; margin-bottom:4px; font-weight:600;">'
    f'{search_icon} <span>Escribe qué objeto de Minecraft quieres fabricar (presiona Enter o haz clic en Craftear):</span>'
    f"</div>",
    unsafe_allow_html=True,
)

with st.form(key="consulta_crafteo_form", clear_on_submit=False):
    question = st.text_input(
        "Consulta de crafteo",
        key="search_input",
        label_visibility="collapsed",
        placeholder="Ej. ¿Cómo se craftea una puerta, un faro mágico, un ahumador o un pistón?",
    )
    submitted = st.form_submit_button("⚒️ Craftear / Preguntar")

# Botones de sugerencias rápidas + prueba de abstención
st.caption("Consultas rápidas de demostración:")
sug_cols = st.columns([1, 1, 1, 1, 1.35])
sugerencias = [
    ("💎 Pico de diamante", "¿Cómo se craftea un pico de diamante?"),
    ("🌟 Faro mágico", "¿Cómo se fabrica un faro mágico?"),
    ("🟩 Pistón pegajoso", "¿Cómo se hace un pistón pegajoso?"),
    ("📖 Mesa encantamiento", "¿Cómo craftear una mesa de encantamiento?"),
    ("🚫 Probar abstención", "¿Cómo se derrota al Dragón del End?"),
]
for col, (label, prompt_text) in zip(sug_cols, sugerencias):
    with col:
        if st.button(label, use_container_width=True):
            st.session_state["pending_question"] = prompt_text
            st.session_state["run_pending_query"] = True
            st.rerun()

# Ejecutar consulta (manual o por botón rápido)
question_to_run = question.strip() if submitted else (auto_question.strip() if auto_question else "")

if question_to_run:
    if not api_ok or indexed_chunks == 0:
        st.error("El servidor aún no está listo. Verifica la terminal de FastAPI.")
    else:
        with st.spinner("Consultando recetas y preparando mesa de crafteo..."):
            try:
                resp = requests.post(
                    f"{API_URL}/query",
                    json={"question": question_to_run, "top_k": top_k},
                    timeout=60,
                )
                if resp.status_code == 200:
                    payload_resp = resp.json()
                    st.session_state["last_question"] = question_to_run
                    st.session_state["last_response"] = payload_resp
                    if not any(h["question"] == question_to_run for h in st.session_state["history"]):
                        st.session_state["history"].append(
                            {"question": question_to_run, "response": payload_resp}
                        )
                else:
                    st.error(f"Error de la API: {resp.json().get('detail', resp.text)}")
            except Exception as e:
                st.error(f"Error de conexión: {e}")
elif submitted:
    st.warning("Escribe una pregunta primero.")

# Mostrar resultado o pantalla de bienvenida dinámica
if st.session_state["last_response"] is not None:
    data = st.session_state["last_response"]
    st.subheader("Respuesta")
    if data.get("abstained"):
        st.warning(f"⚠️ Abstención: {data['answer']}")
    else:
        display_structured_answer(data["answer"])

    st.subheader("Evidencia recuperada (Chunks y Scores)")
    for c in data.get("citations", []):
        with st.expander(
            f"[{c['rank']}] {c['source']} (chunk #{c['chunk_index']}) — Similitud coseno: {c['score']:.4f}"
        ):
            st.write(c["text"])
else:
    render_empty_state_showcase()

# Banner HUD inferior con los creadores
render_creators_hud()