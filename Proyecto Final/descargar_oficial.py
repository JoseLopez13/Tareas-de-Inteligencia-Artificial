from collections import Counter
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import sys
import time
import unicodedata
from urllib.parse import unquote, urlparse
import requests

API_URL = "https://es.minecraft.wiki/api.php"
HEADERS = {
    "User-Agent": "CraftRAG-ProyectoAcademico/1.0 (Contacto: estudiante@universidad.edu)"
}
ASSETS_DIR = Path("ui") / "assets"

# Catálogo de objetos fabricables (puedes agregar más nombres aquí)
CATEGORIAS_CRAFTEOS = {
    "01_herramientas_y_armas": [
        "Pico de madera", "Pico de piedra", "Pico de hierro", "Pico de oro", "Pico de diamante",
        "Hacha de madera", "Hacha de piedra", "Hacha de hierro", "Hacha de diamante",
        "Pala de madera", "Pala de piedra", "Pala de hierro", "Pala de diamante",
        "Azada de madera", "Azada de piedra", "Azada de hierro", "Azada de diamante",
        "Espada de madera", "Espada de piedra", "Espada de hierro", "Espada de diamante",
        "Arco", "Ballesta", "Flecha", "Escudo", "Caña de pescar", "Mechero", "Tijeras",
        "Cubo", "Brújula", "Reloj", "Mapa vacío", "Rienda", "Catalejo", "Maza",
    ],
    "02_armaduras": [
        "Casco de cuero", "Túnica de cuero", "Pantalones de cuero", "Botas de cuero",
        "Casco de hierro", "Pechera de hierro", "Grebas de hierro", "Botas de hierro",
        "Casco de oro", "Pechera de oro", "Grebas de oro", "Botas de oro",
        "Casco de diamante", "Pechera de diamante", "Grebas de diamante", "Botas de diamante",
    ],
    "03_bloques_y_utilidad": [
        "Mesa de trabajo", "Horno", "Cofre", "Cofre de Ender", "Barril", "Yunque",
        "Mesa de encantamiento", "Afiladora", "Cortapiedras", "Alto horno", "Ahumador",
        "Destilador", "Caldero", "Cama", "Antorcha", "Farol", "Escalera de mano",
        "Librería", "Cartel", "Cuadro", "Marco", "Telar", "Compostador", "Atril",
        "Pararrayos", "Caja de shulker", "Faro mágico", "Canalizador",
    ],
    "04_redstone_y_mecanismos": [
        "Antorcha de redstone", "Palanca", "Botón", "Placa de presión",
        "Repetidor de redstone", "Comparador de redstone", "Pistón", "Pistón pegajoso",
        "Observador", "Dispensador", "Soltador", "Tolva", "Lámpara de redstone",
        "Bloque de redstone", "Dinamita", "Gancho de cuerda", "Sensor de luz solar",
        "Caja de música", "Tocadiscos", "Diana", "Fabricador",
    ],
    "05_transporte_y_alimentos": [
        "Vagoneta", "Vagoneta con cofre", "Vagoneta con tolva", "Vagoneta con horno", "Vagoneta con dinamita",
        "Raíl", "Raíl propulsor", "Raíl detector", "Raíl activador", "Barca", "Barca con cofre",
        "Pan", "Tarta", "Galleta", "Tarta de calabaza", "Manzana dorada", "Zanahoria dorada",
        "Estofado de champiñones", "Estofado de conejo", "Azúcar", "Papel", "Libro", "Libro y pluma",
    ],
    "06_materiales_y_construccion": [
        "Palo", "Tablones", "Puerta", "Trampilla", "Valla", "Puerta de valla",
        "Escaleras", "Losa", "Panel de cristal", "Ojo de Ender", "Cristal del End",
        "Bloque de hierro", "Bloque de oro", "Bloque de diamante", "Bloque de esmeralda",
        "Bloque de carbón", "Bloque de lapislázuli",
    ],
}

# Equivalencias entre nombres de Latinoamérica y España usados en es.minecraft.wiki
ALIAS_LATAM_ESP = {
    "Mapa vacío": "Mapa en blanco",
    "Rienda": "Correa",
    "Túnica de cuero": "Pechera de cuero",
    "Pantalones de cuero": "Grebas de cuero",
    "Mesa de encantamiento": "Mesa de encantamientos",
    "Afiladora": "Piedra de afilar",
    "Destilador": "Soporte para pociones",
    "Librería": "Estantería",
    "Faro mágico": "Faro",
    "Dinamita": "TNT",
    "Caja de música": "Bloque musical",
    "Vagoneta con dinamita": "Vagoneta con TNT",
    "Barca": "Barco",
    "Barca con cofre": "Barco con cofre",
    "Tarta": "Pastel",
    "Estofado de champiñones": "Sopa de champiñones",
    "Escaleras": "Escalera",
    "Libro y pluma": "Libro con pluma",
}

CACHE_PAGINAS: dict[str, tuple[str, str]] = {}
CACHE_ORIGEN: dict[str, str] = {}
IMAGENES_PENDIENTES: dict[str, str] = {}
VOID_TAGS = {
    "img", "br", "hr", "input", "meta", "link", "source",
    "wbr", "col", "embed", "param", "track", "area", "base",
}


def normalizar_id(nombre: str) -> str:
    texto = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-zA-Z0-9]+", "_", texto.strip().lower()).strip("_")
    return texto or "vacio"


def normalizar_comparacion(nombre: str) -> str:
    txt = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii").lower().strip()
    txt = txt.replace("peto", "pechera").replace("tunica", "pechera")
    txt = txt.replace("pantalones", "grebas")
    txt = txt.replace("barco", "barca")
    txt = txt.replace("tnt", "dinamita")
    txt = txt.replace(" del ", " de ")
    return txt


def coincide_receta(objetivos_norm: set[str], out_norm: str) -> bool:
    """Comprueba coincidencia exacta o variante genérica (madera/piedra/color) contra cualquier alias."""
    if not out_norm:
        return False
    for obj in objetivos_norm:
        if obj == out_norm:
            return True
        if out_norm.startswith(obj + " de ") or out_norm.startswith(obj + "s de "):
            if " con " not in obj and " con " in out_norm:
                continue
            return True
        if obj.endswith("s") and out_norm.startswith(obj[:-1] + " de "):
            return True
        if obj == "cama" and out_norm.startswith("cama "):
            return True
        if obj == "barca con cofre" and "barca" in out_norm and "cofre" in out_norm:
            return True
    return False


def agrupar_material_generico(nombre_raw: str) -> tuple[str, str, str]:
    low = unicodedata.normalize("NFKD", nombre_raw).encode("ascii", "ignore").decode("ascii").lower().strip()

    if low.startswith("tablones de ") or low == "tablones":
        return "Tablones de madera (cualquier tipo)", "tablones_de_madera", "Tablones"

    if low in {"roca", "adoquin", "piedra negra", "pizarra profunda labrada"}:
        return "Roca / Adoquín (cualquier tipo)", "roca", "Roca"

    if low.startswith(("tronco de ", "leno de ", "tronco sin corteza", "leno sin corteza", "tallo ", "hifas ")):
        return "Tronco de madera (cualquier tipo)", "tronco_de_madera", "Tronco"

    if low.startswith("lana"):
        return "Lana (cualquier color)", "lana", "Lana"

    if low.startswith("losa de ") and any(
        m in low for m in ("roble", "abeto", "abedul", "jungla", "acacia", "oscuro", "manglar", "cerezo", "bambu", "carmesi", "distorsionad")
    ):
        return "Losa de madera (cualquier tipo)", "losa_de_madera", "Losa"

    return nombre_raw, normalizar_id(nombre_raw), nombre_raw


def limpiar_titulo_item(raw: str) -> str:
    limpio = re.sub(r"&[0-9a-fk-or]", "", raw, flags=re.IGNORECASE)
    limpio = re.sub(r"^(Invicon|Grid)[_\s]+", "", limpio, flags=re.IGNORECASE)
    limpio = re.sub(r"\.(png|gif|webp|jpg|jpeg)$", "", limpio, flags=re.IGNORECASE)
    limpio = limpio.replace("_", " ").split("\n")[0].strip()
    return limpio


def nombre_desde_url_imagen(url: str) -> str | None:
    try:
        path = unquote(urlparse(url).path)
        archivo = Path(path).name
        if not archivo:
            return None
        limpio = limpiar_titulo_item(archivo)
        return limpio if limpio else None
    except Exception:
        return None


class CraftingTableParser(HTMLParser):
    """Extrae mesas de crafteo tolerando sprites CSS sin <img> y auto-enlaces sin <a>."""

    def __init__(self, page_title: str = ""):
        super().__init__()
        self.page_title = page_title
        self.stack: list[str] = []
        self.recipes: list[dict] = []

        self.in_mcui = False
        self.mcui_level = 0
        self.current_table: dict = {}

        self.section: str | None = None
        self.section_level = 0

        self.in_slot = False
        self.slot_level = 0
        self.slot_items: list[dict] = []
        self.fallback_item: dict = {}

        self.in_item = False
        self.item_level = 0
        self.current_item: dict = {}
        self.in_stacksize = False
        self.stacksize_level = 0

    def _extraer_url_img(self, attrs_dict: dict[str, str | None]) -> str | None:
        src = attrs_dict.get("src") or ""
        data_src = attrs_dict.get("data-src") or ""
        url = data_src if (not src or src.startswith("data:")) else src
        if url.startswith("//"):
            url = "https:" + url
        elif url.startswith("/"):
            url = "https://es.minecraft.wiki" + url
        return url if url.startswith("http") else None

    def _finalizar_item(self, item: dict) -> dict | None:
        if not item.get("name") and item.get("text_parts"):
            texto = " ".join(item["text_parts"]).strip()
            if texto and not texto.isdigit():
                item["name"] = limpiar_titulo_item(texto)
        return item if item.get("name") else None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        attrs_dict = dict(attrs)
        classes_raw = (attrs_dict.get("class") or "").split()
        classes_low = {c.lower() for c in classes_raw}

        if tag not in VOID_TAGS:
            self.stack.append(tag)
        level = len(self.stack)

        if not self.in_mcui and any(c.startswith("mcui-crafting") for c in classes_low):
            self.in_mcui = True
            self.mcui_level = level
            self.current_table = {"inputs": [], "output": []}
            return

        if not self.in_mcui:
            return

        if "mcui-input" in classes_low:
            self.section = "input"
            self.section_level = level
        elif "mcui-output" in classes_low:
            self.section = "output"
            self.section_level = level

        if self.section and "invslot" in classes_low and not self.in_slot:
            self.in_slot = True
            self.slot_level = level
            self.slot_items = []
            self.fallback_item = {"name": None, "img": None, "count": "1", "text_parts": []}

        if self.in_slot and "invslot-item" in classes_low and not self.in_item:
            self.in_item = True
            self.item_level = level
            raw_title = (
                attrs_dict.get("data-minetip-title")
                or attrs_dict.get("title")
                or attrs_dict.get("aria-label")
                or ""
            )
            self.current_item = {
                "name": limpiar_titulo_item(raw_title) if raw_title else None,
                "img": None,
                "count": "1",
                "text_parts": [],
            }

        if self.in_slot:
            target = self.current_item if self.in_item else self.fallback_item

            if not target.get("name"):
                raw_title = (
                    attrs_dict.get("data-minetip-title")
                    or attrs_dict.get("title")
                    or attrs_dict.get("aria-label")
                    or ""
                )
                if raw_title and not raw_title.startswith("Archivo:"):
                    target["name"] = limpiar_titulo_item(raw_title)

            if tag == "img":
                if not target.get("name"):
                    alt = attrs_dict.get("alt") or ""
                    if alt:
                        target["name"] = limpiar_titulo_item(alt)
                if not target.get("img"):
                    url = self._extraer_url_img(attrs_dict)
                    if url:
                        target["img"] = url
                        if not target.get("name"):
                            target["name"] = nombre_desde_url_imagen(url)

            if "invslot-stacksize" in classes_low and not self.in_stacksize:
                self.in_stacksize = True
                self.stacksize_level = level

    def handle_data(self, data: str):
        txt = data.strip()
        if not txt or not self.in_slot:
            return
        target = self.current_item if self.in_item else self.fallback_item
        if self.in_stacksize and txt.isdigit():
            target["count"] = txt
        elif not self.in_stacksize:
            target.setdefault("text_parts", []).append(txt)

    def handle_endtag(self, tag: str):
        if tag in VOID_TAGS:
            return
        if tag not in self.stack:
            return

        idx = len(self.stack) - 1 - self.stack[::-1].index(tag)

        if self.in_stacksize and self.stacksize_level > idx:
            self.in_stacksize = False

        if self.in_item and self.item_level > idx:
            finalized = self._finalizar_item(self.current_item)
            if finalized:
                self.slot_items.append(finalized)
            self.in_item = False

        if self.in_slot and self.slot_level > idx:
            if not self.slot_items:
                finalized_fb = self._finalizar_item(self.fallback_item)
                if finalized_fb:
                    self.slot_items.append(finalized_fb)
                elif self.section == "output" and self.page_title:
                    self.slot_items.append({
                        "name": self.page_title,
                        "img": self.fallback_item.get("img"),
                        "count": self.fallback_item.get("count", "1"),
                    })

            if self.section == "input":
                self.current_table["inputs"].append(self.slot_items)
            elif self.section == "output" and not self.current_table["output"]:
                self.current_table["output"] = self.slot_items
            self.in_slot = False

        if self.section and self.section_level > idx:
            self.section = None

        if self.in_mcui and self.mcui_level > idx:
            self._expandir_tabla_animada(self.current_table)
            self.in_mcui = False

        del self.stack[idx:]

    def _colapsar_slot(self, slot: list[dict]) -> list[dict]:
        if not slot:
            return []
        colapsado: list[dict] = []
        for item in slot:
            nombre_gen, item_id, wiki_term = agrupar_material_generico(item["name"])
            if not colapsado or colapsado[-1]["id"] != item_id:
                colapsado.append({
                    "name": nombre_gen,
                    "id": item_id,
                    "wiki_term": wiki_term,
                    "img": item.get("img"),
                    "count": item.get("count", "1"),
                })
        return colapsado

    def _expandir_tabla_animada(self, table: dict):
        raw_inputs = table.get("inputs", [])
        raw_output = table.get("output", [])
        if len(raw_inputs) != 9 or not raw_output:
            return

        inputs = [self._colapsar_slot(s) for s in raw_inputs]
        output = raw_output

        total_frames = max([len(output)] + [len(slot) for slot in inputs])
        for f in range(total_frames):
            frame_inputs = []
            for slot in inputs:
                if not slot:
                    frame_inputs.append({"name": None, "id": "vacio", "wiki_term": "", "img": None, "count": "1"})
                else:
                    frame_inputs.append(slot[f % len(slot)])
            frame_output = output[f % len(output)]
            self.recipes.append({"inputs": frame_inputs, "output": frame_output})


def parsear_pagina_wiki(titulo: str) -> tuple[str, str]:
    clave = titulo.lower().strip()
    if clave in CACHE_PAGINAS:
        return CACHE_PAGINAS[clave]

    params = {
        "action": "parse",
        "format": "json",
        "page": titulo,
        "prop": "text",
        "redirects": 1,
    }
    resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    if "error" in data:
        raise ValueError(f"Artículo no encontrado: {titulo}")

    parse_data = data["parse"]
    titulo_real = parse_data.get("title", titulo)
    html = parse_data["text"]["*"]
    url = f"https://es.minecraft.wiki/w/{titulo_real.replace(' ', '_')}"
    CACHE_PAGINAS[clave] = (html, url)
    return html, url


def buscar_titulos_wiki(termino: str) -> list[str]:
    params = {
        "action": "query",
        "list": "search",
        "srsearch": termino,
        "srlimit": 3,
        "format": "json",
    }
    try:
        r = requests.get(API_URL, params=params, headers=HEADERS, timeout=12)
        resultados = r.json().get("query", {}).get("search", [])
        return [item["title"] for item in resultados if "title" in item]
    except Exception:
        return []


def buscar_icono_wiki_fallback(nombre_busqueda: str) -> str | None:
    """Busca el ícono PNG en la Wiki cuando la casilla usaba un sprite CSS sin <img>."""
    for query in (f'intitle:"Invicon" {nombre_busqueda}', nombre_busqueda):
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": 6,
            "gsrlimit": 1,
            "prop": "imageinfo",
            "iiprop": "url",
            "format": "json",
        }
        try:
            r = requests.get(API_URL, params=params, headers=HEADERS, timeout=12)
            pages = r.json().get("query", {}).get("pages", {})
            for page in pages.values():
                info = page.get("imageinfo", [])
                if info and "url" in info[0]:
                    return info[0]["url"]
        except Exception:
            continue
    return None


def generar_candidatos_pagina(titulo: str) -> list[str]:
    candidatos = [titulo]
    if titulo in ALIAS_LATAM_ESP:
        candidatos.append(ALIAS_LATAM_ESP[titulo])

    low = titulo.lower()
    if "pechera" in low or "tunica" in low or "túnica" in low:
        candidatos.extend(["Pechera", "Peto", "Túnica de cuero", "Armadura"])
    elif "casco" in low:
        candidatos.extend(["Casco", "Armadura"])
    elif "grebas" in low or "pantalones" in low:
        candidatos.extend(["Grebas", "Pantalones", "Armadura"])
    elif "botas" in low:
        candidatos.extend(["Botas", "Armadura"])
    elif low.startswith("vagoneta con "):
        candidatos.append("Vagoneta")
    elif low.startswith("barca con ") or low.startswith("barco con "):
        candidatos.extend(["Barca", "Barco"])
    elif low == "mapa vacío":
        candidatos.append("Mapa")

    base = re.sub(r"\s+de\s+(madera|piedra|hierro|oro|diamante|cuero|netherita)$", "", titulo, flags=re.IGNORECASE).strip()
    if base and base not in candidatos:
        candidatos.append(base)

    return list(dict.fromkeys(candidatos))


def html_a_texto_limpio(html: str) -> str:
    sin_bloques = re.sub(r"<(style|script|table|figure)[^>]*>.*?</\1>", "", html, flags=re.DOTALL | re.IGNORECASE)
    sin_tags = re.sub(r"<[^>]+>", " ", sin_bloques)
    limpio = re.sub(r"\[editar\]|\[\d+\]", "", sin_tags)
    limpio = re.sub(r"[ \t]+", " ", limpio)
    lineas = [l.strip() for l in limpio.splitlines() if l.strip()]
    return "\n".join(lineas)


def obtener_origen_material(nombre_visible: str, wiki_term: str) -> str:
    clave = nombre_visible.lower()
    if clave in CACHE_ORIGEN:
        return CACHE_ORIGEN[clave]

    try:
        html, _ = parsear_pagina_wiki(wiki_term)
        match = re.search(r'id="Obtención".*?</h[23]>(.*?)(?:<h2|$)', html, flags=re.DOTALL | re.IGNORECASE)
        if match:
            texto_sec = html_a_texto_limpio(match.group(1))
            parrafos = [p for p in texto_sec.split("\n") if len(p) > 35]
            if parrafos:
                resumen = " ".join(parrafos[:3])[:520].rstrip()
                CACHE_ORIGEN[clave] = resumen + ("..." if len(resumen) == 520 else "")
                time.sleep(0.15)
                return CACHE_ORIGEN[clave]

        texto_general = html_a_texto_limpio(html)
        parrafos = [p for p in texto_general.split("\n") if len(p) > 40]
        origen = " ".join(parrafos[:2])[:450].rstrip() if parrafos else f"Material obtenido en el mundo de Minecraft ({nombre_visible})."
    except Exception:
        origen = f"Material base o fabricable ({nombre_visible}) obtenido explorando, minando o en la mesa de trabajo."

    CACHE_ORIGEN[clave] = origen
    time.sleep(0.15)
    return origen


def registrar_imagen(item_id: str, img_url: str | None, nombre_busqueda: str = ""):
    if item_id == "vacio":
        return
    if (ASSETS_DIR / f"{item_id}.png").exists() or item_id in IMAGENES_PENDIENTES:
        return
    if img_url:
        IMAGENES_PENDIENTES[item_id] = img_url
    elif nombre_busqueda:
        url_fallback = buscar_icono_wiki_fallback(nombre_busqueda)
        if url_fallback:
            IMAGENES_PENDIENTES[item_id] = url_fallback


def descargar_imagenes_guardadas():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if not IMAGENES_PENDIENTES:
        return
    print(f"\n=== Descargando {len(IMAGENES_PENDIENTES)} íconos PNG nuevos en {ASSETS_DIR} ===")

    for item_id, url in sorted(IMAGENES_PENDIENTES.items()):
        destino = ASSETS_DIR / f"{item_id}.png"
        if destino.exists():
            continue
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 200:
                destino.write_bytes(r.content)
                print(f"[IMG OK] {item_id}.png")
            else:
                print(f"[IMG ERROR HTTP {r.status_code}] {item_id}")
        except Exception as e:
            print(f"[IMG ERROR] {item_id}: {e}")
        time.sleep(0.12)


def buscar_receta_en_candidatos(
    candidatos: list[str], objetivos_norm: set[str]
) -> tuple[dict | None, str, str]:
    for candidato in candidatos:
        try:
            html, url = parsear_pagina_wiki(candidato)
        except Exception:
            continue

        parser = CraftingTableParser(page_title=candidato)
        parser.feed(html)
        if not parser.recipes:
            continue

        for r in parser.recipes:
            out_norm = normalizar_comparacion(r["output"].get("name") or "")
            if coincide_receta(objetivos_norm, out_norm):
                return r, html, url

        if normalizar_comparacion(candidato) in objetivos_norm:
            return parser.recipes[0], html, url

    return None, "", ""


def construir_ficha_markdown(titulo: str, categoria: str) -> str | None:
    objetivos_norm = {normalizar_comparacion(titulo)}
    alias = ALIAS_LATAM_ESP.get(titulo)
    if alias:
        objetivos_norm.add(normalizar_comparacion(alias))

    candidatos = generar_candidatos_pagina(titulo)
    receta_elegida, html_usado, url_usada = buscar_receta_en_candidatos(candidatos, objetivos_norm)

    if not receta_elegida:
        extra_candidatos = [t for t in buscar_titulos_wiki(titulo) if t not in candidatos]
        if extra_candidatos:
            receta_elegida, html_usado, url_usada = buscar_receta_en_candidatos(extra_candidatos, objetivos_norm)

    if not receta_elegida:
        return None

    grid_nombres: list[str] = []
    grid_ids: list[str] = []
    mapa_wiki_terms: dict[str, str] = {}

    for slot in receta_elegida["inputs"]:
        nombre = slot.get("name")
        if nombre:
            item_id = slot["id"]
            wiki_term = slot.get("wiki_term") or nombre
            grid_nombres.append(nombre)
            grid_ids.append(item_id)
            mapa_wiki_terms[nombre] = wiki_term
            registrar_imagen(item_id, slot.get("img"), wiki_term)
        else:
            grid_nombres.append("Vacío")
            grid_ids.append("vacio")

    out_slot = receta_elegida["output"]
    salida_wiki = out_slot.get("name") or titulo
    cantidad_salida = out_slot.get("count") or "1"
    salida_id = normalizar_id(titulo)
    registrar_imagen(salida_id, out_slot.get("img"), salida_wiki)

    conteo = Counter(x for x in grid_nombres if x != "Vacío")
    lista_materiales = ", ".join(f"{cant} {mat}" for mat, cant in conteo.items())

    texto_limpio = html_a_texto_limpio(html_usado)
    parrafos = [p for p in texto_limpio.split("\n") if len(p) > 45]
    descripcion = " ".join(parrafos[:2])[:480].rstrip() if parrafos else f"Objeto fabricable de Minecraft ({titulo})."

    encabezado = f"## {titulo} ({alias})" if alias else f"## {titulo}"
    alias_texto = f" (también llamado {salida_wiki})" if salida_wiki.lower() != titulo.lower() else ""

    lineas_origen = []
    for mat in conteo.keys():
        origen = obtener_origen_material(mat, mapa_wiki_terms[mat])
        lineas_origen.append(f"  - **{mat}:** {origen}")
    bloque_origen = "\n".join(lineas_origen)

    return (
        f"{encabezado}\n"
        f"- **Categoría:** {categoria}\n"
        f"- **Fuente oficial:** {url_usada}\n"
        f"- **Descripción y utilidad:** {descripcion}\n"
        f"- **Materiales necesarios:** {lista_materiales}\n"
        f"- **Cuadrícula de crafteo:**\n"
        f"  - Fila 1: {grid_ids[0]}, {grid_ids[1]}, {grid_ids[2]}\n"
        f"  - Fila 2: {grid_ids[3]}, {grid_ids[4]}, {grid_ids[5]}\n"
        f"  - Fila 3: {grid_ids[6]}, {grid_ids[7]}, {grid_ids[8]}\n"
        f"- **Resultado:** {cantidad_salida} {titulo}{alias_texto} (`{salida_id}`)\n"
        f"- **Origen de los materiales:**\n"
        f"{bloque_origen}\n"
    )


def extraer_fichas_existentes(ruta_md: str) -> dict[str, str]:
    """Lee un archivo .md previo y devuelve un diccionario {titulo_base: bloque_markdown}."""
    if not os.path.exists(ruta_md):
        return {}
    contenido = Path(ruta_md).read_text(encoding="utf-8", errors="ignore")
    bloques = [b.strip() for b in re.split(r"\n(?=##\s+)", contenido) if b.strip().startswith("## ")]
    existentes: dict[str, str] = {}
    for b in bloques:
        primera_linea = b.splitlines()[0].replace("## ", "").strip()
        titulo_base = re.sub(r"\s*\([^)]+\)$", "", primera_linea).strip()
        existentes[titulo_base] = b + "\n"
    return existentes


def main():
    forzar_todo = "--forzar" in sys.argv
    carpeta_salida = "data_oficial"
    os.makedirs(carpeta_salida, exist_ok=True)

    for archivo_nombre, lista_items in CATEGORIAS_CRAFTEOS.items():
        nombre_cat = archivo_nombre.split("_", 1)[1].replace("_", " ").capitalize()
        ruta = os.path.join(carpeta_salida, f"{archivo_nombre}.md")
        existentes = {} if forzar_todo else extraer_fichas_existentes(ruta)
        fichas: list[str] = [f"# Crafteos de Minecraft: {nombre_cat}\n"]

        print(f"\n=== Procesando categoría: {nombre_cat} ===")
        conservados = 0
        for titulo in lista_items:
            if not forzar_todo and titulo in existentes:
                fichas.append(existentes[titulo])
                conservados += 1
                continue

            try:
                ficha = construir_ficha_markdown(titulo, nombre_cat)
                if ficha:
                    fichas.append(ficha)
                    print(f"[OK] {titulo}")
                else:
                    print(f"[OMITIDO] {titulo}")
            except Exception as e:
                print(f"[ERROR] {titulo}: {e}")
            time.sleep(0.15)

        if conservados:
            print(f"[CONSERVADOS] {conservados} recetas previas intactas.")

        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(fichas))
        print(f"--> Guardado: {ruta} ({len(fichas) - 1} recetas)")

    descargar_imagenes_guardadas()


if __name__ == "__main__":
    main()