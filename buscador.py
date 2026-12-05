"""
Buscador de ofertas en Farfetch México -> avisos por Telegram.

Se ejecuta solo en GitHub Actions cada hora. Lee las páginas de "sale" de
hombre en farfetch.com/mx, filtra por marca, categoría, talla y % de
descuento (ver config.py) y te manda una foto con el precio y el link por
Telegram. Recuerda lo que ya te avisó en estado.json para no repetirse.

Uso local:
    python buscador.py                   # búsqueda normal
    python buscador.py --prueba-telegram # solo manda un mensaje de prueba
    DRY_RUN=1 python buscador.py         # imprime en vez de mandar
"""

import html
import json
import os
import random
import re
import sys
import time
from pathlib import Path

from curl_cffi import requests

import config as C

BASE = "https://www.farfetch.com"
ESTADO = Path(__file__).with_name("estado.json")
DRY_RUN = os.environ.get("DRY_RUN") == "1"
TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
UN_DIA = 24 * 3600

_sesion = None
stats = {"ok": 0, "fallos": 0}


# --------------------------------------------------------------------------
#  Descarga y lectura de Farfetch
# --------------------------------------------------------------------------
def sesion():
    global _sesion
    if _sesion is None:
        _sesion = requests.Session(impersonate="chrome")
        _sesion.headers.update({"Accept-Language": "es-MX,es;q=0.9,en;q=0.8"})
        try:  # visitar la portada primero, como un navegador normal
            _sesion.get(f"{BASE}/{C.PAIS}/", timeout=30)
            time.sleep(3)
        except Exception:
            pass
    return _sesion


def descargar(url):
    """Devuelve el HTML o None. Reintenta si Farfetch pide ir más lento."""
    for intento in range(3):
        time.sleep(C.SEGUNDOS_ENTRE_PETICIONES + random.uniform(0, 3))
        try:
            r = sesion().get(url, timeout=40)
        except Exception as e:
            print(f"  ! error de red: {e}")
            continue
        if r.status_code == 200:
            return r.text
        if r.status_code == 429:
            espera = 60 * (intento + 1)
            print(f"  ! 429 (demasiado rápido), espero {espera}s")
            time.sleep(espera)
            continue
        print(f"  ! HTTP {r.status_code} en {url}")
        return None
    return None


RE_ESTADO = re.compile(r'window\.__HYDRATION_STATE__=(".*?");</script>', re.S)


def leer_productos(pagina_html):
    """Extrae los productos del estado que Farfetch mete en la página."""
    m = RE_ESTADO.search(pagina_html)
    if not m:
        return None, False
    estado = json.loads(json.loads(m.group(1)))["apolloInitialState"]
    raiz = estado["ROOT_QUERY"]
    clave = next((k for k in raiz if k.startswith("productCatalog")), None)
    if not clave:
        return None, False
    catalogo = raiz[clave]
    productos = []
    for edge in catalogo.get("edges") or []:
        n = edge.get("node") or {}
        precio = n.get("price") or {}
        desc = ((precio.get("discountPercentage") or {}).get("raw")) or 0
        final = (precio.get("value") or {}).get("raw")
        original = (precio.get("fullPriceValue") or {}).get("raw") or final
        marca_ref = (n.get("brand") or {}).get("__ref", "")
        marca = (estado.get(marca_ref) or {}).get("name", "").strip()
        tallas = []
        for prop in n.get("variationProperties") or []:
            for v in prop.get("values") or []:
                tallas.append(str(v.get("description") or v.get("id") or "").strip())
        imagenes = n.get("images") or []
        foto = ((imagenes[0].get("size480") or {}).get("url")) if imagenes else None
        ruta = (n.get("resourceIdentifier") or {}).get("path", "")
        productos.append({
            "id": str(n.get("id")),
            "marca": marca,
            "nombre": n.get("shortDescription") or "",
            "descuento": int(desc),
            "precio": final,
            "precio_original": original,
            "tallas": tallas,
            "foto": foto,
            "url": f"{BASE}/{C.PAIS}{ruta}" if ruta else "",
        })
    hay_mas = bool((catalogo.get("pageInfo") or {}).get("hasNextPage"))
    return productos, hay_mas


def buscar(categoria, max_paginas, designer=None, nuevos_primero=False):
    """Recorre las páginas de una búsqueda y regresa todos los productos."""
    todos = []
    for pagina in range(1, max_paginas + 1):
        params = []
        if designer:
            params.append(f"designer={designer}")
        if nuevos_primero:
            params.append("sort=2")  # recién agregados al sale
        if pagina > 1:
            params.append(f"page={pagina}")
        url = f"{BASE}/{C.PAIS}/shopping/men/sale/{categoria}/items.aspx"
        if params:
            url += "?" + "&".join(params)
        contenido = descargar(url)
        productos, hay_mas = leer_productos(contenido) if contenido else (None, False)
        if productos is None:
            stats["fallos"] += 1
            break
        stats["ok"] += 1
        todos.extend(productos)
        if not hay_mas:
            break
    return todos


# --------------------------------------------------------------------------
#  Filtros
# --------------------------------------------------------------------------
TALLA_UNICA = {"os", "one size", "talla única", "unique", "u", "tu"}
LETRAS = {"XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL", "2XL", "3XL"}


def normaliza(t):
    return t.upper().replace(" EU", "").replace(" IT", "").strip()


def tiene_talla(producto, permitidas):
    tallas = producto["tallas"]
    if not tallas or any(t.lower() in TALLA_UNICA for t in tallas):
        return True
    permitidas = {normaliza(p) for p in permitidas}
    return any(normaliza(t) in permitidas for t in tallas)


def talla_general(producto):
    """Para 'abismales': ropa con letras -> S/M; zapatos -> 41-42; lo demás pasa."""
    tallas = [normaliza(t) for t in producto["tallas"]]
    if not tallas:
        return True
    if any(t in LETRAS for t in tallas):
        return tiene_talla(producto, C.TALLAS_ROPA)
    return tiene_talla(producto, C.TALLAS_TENIS | C.TALLAS_ROPA)


def es_quarter_zip(p):
    nombre = p["nombre"].lower()
    return any(k in nombre for k in C.PALABRAS_QUARTER_ZIP)


def es_tarjetero(p):
    nombre = p["nombre"].lower()
    return "card" in nombre or "tarjeter" in nombre


# --------------------------------------------------------------------------
#  Telegram
# --------------------------------------------------------------------------
def telegram(metodo, datos):
    if DRY_RUN or not TOKEN:
        print(f"[DRY RUN] {metodo}: {datos.get('caption') or datos.get('text')}\n")
        return True
    try:
        r = requests.post(f"https://api.telegram.org/bot{TOKEN}/{metodo}", data=datos, timeout=30)
        if r.status_code != 200:
            print(f"  ! Telegram {r.status_code}: {r.text[:200]}")
        return r.status_code == 200
    except Exception as e:
        print(f"  ! Telegram error: {e}")
        return False


def pesos(x):
    return f"${x:,.0f}" if isinstance(x, (int, float)) else "?"


def avisar(p, motivo):
    tallas_ok = [t for t in p["tallas"] if normaliza(t) in {normaliza(x) for x in C.TALLAS_ROPA | C.TALLAS_TENIS}]
    texto = (
        f"🔥 <b>-{p['descuento']}%</b> · {html.escape(motivo)}\n"
        f"<b>{html.escape(p['marca'])}</b> — {html.escape(p['nombre'])}\n"
        f"<s>{pesos(p['precio_original'])}</s> → <b>{pesos(p['precio'])} MXN</b>\n"
        f"Tallas: {html.escape(', '.join(tallas_ok or p['tallas'] or ['única']))}\n"
        f'<a href="{p["url"]}">Ver en Farfetch</a>'
    )
    if p["foto"]:
        ok = telegram("sendPhoto", {"chat_id": CHAT_ID, "photo": p["foto"], "caption": texto, "parse_mode": "HTML"})
        if ok:
            return True
    return telegram("sendMessage", {"chat_id": CHAT_ID, "text": texto, "parse_mode": "HTML"})


# --------------------------------------------------------------------------
#  Programa principal
# --------------------------------------------------------------------------
def cargar_estado():
    if ESTADO.exists():
        return json.loads(ESTADO.read_text())
    return {"avisados": {}, "ultimo_aviso_error": 0}


def main():
    if "--prueba-telegram" in sys.argv:
        ok = telegram("sendMessage", {"chat_id": CHAT_ID, "text": "✅ El buscador de ofertas de Farfetch está conectado."})
        print("Mensaje enviado" if ok else "No se pudo enviar")
        return

    estado = cargar_estado()
    avisados = estado["avisados"]
    encontrados = {}  # id -> (producto, motivo)

    def considerar(productos, minimo, motivo, filtro):
        for p in productos:
            if p["descuento"] >= minimo and filtro(p) and p["id"] not in encontrados:
                encontrados[p["id"]] = (p, motivo)

    ropa = [C.CAT_PLAYERAS, C.CAT_SUDADERAS, C.CAT_HOODIES, C.CAT_SUETERES]
    ropa_talla = lambda p: tiene_talla(p, C.TALLAS_ROPA)

    # 1) Ropa de tus marcas
    for marca, id_marca in C.MARCAS.items():
        for cat in ropa:
            print(f"→ {marca} / {cat}")
            considerar(buscar(cat, C.MAX_PAGINAS_MARCA, designer=id_marca),
                       C.DESC_ROPA_MARCAS, f"{marca}", ropa_talla)

    # 2) Tenis Golden Goose, Off-White, On
    for marca in ("Golden Goose", "Off-White", "On"):
        print(f"→ {marca} / tenis")
        considerar(buscar(C.CAT_TENIS, C.MAX_PAGINAS_MARCA, designer=C.MARCAS[marca]),
                   C.DESC_TENIS, f"Tenis {marca}", lambda p: tiene_talla(p, C.TALLAS_TENIS))

    # 3) Tarjeteros de marcas reconocidas
    print("→ tarjeteros")
    considerar(buscar(C.CAT_TARJETEROS, C.MAX_PAGINAS_GENERAL, nuevos_primero=True),
               C.DESC_TARJETEROS, "Tarjetero",
               lambda p: es_tarjetero(p) and p["marca"].lower() in C.MARCAS_TARJETEROS)

    # 4) Quarter zips de cualquier marca
    for cat in (C.CAT_SUETERES, C.CAT_SUDADERAS):
        print(f"→ quarter zips / {cat}")
        considerar(buscar(cat, C.MAX_PAGINAS_GENERAL, nuevos_primero=True),
                   C.DESC_QUARTER_ZIP, "Quarter zip",
                   lambda p: es_quarter_zip(p) and ropa_talla(p))

    # 5) Descuentos abismales en cualquier marca (lo más reciente del sale)
    print("→ descuentos abismales")
    considerar(buscar("all", C.MAX_PAGINAS_GENERAL, nuevos_primero=True),
               C.DESC_ABISMAL, "Descuento abismal", talla_general)

    print(f"\nPáginas leídas: {stats['ok']} · fallidas: {stats['fallos']} · ofertas que cumplen: {len(encontrados)}")

    # Si Farfetch bloqueó todo, avisar (máximo una vez al día)
    if stats["ok"] == 0:
        if time.time() - estado.get("ultimo_aviso_error", 0) > UN_DIA:
            telegram("sendMessage", {"chat_id": CHAT_ID, "text":
                     "⚠️ El buscador no pudo leer Farfetch en esta revisión (posible bloqueo). "
                     "Seguirá intentando cada hora; solo te aviso de esto una vez al día."})
            estado["ultimo_aviso_error"] = time.time()
        ESTADO.write_text(json.dumps(estado, indent=1, ensure_ascii=False))
        return

    # Mandar solo lo nuevo o lo que bajó todavía más
    nuevos = [(p, m) for p, m in encontrados.values()
              if p["id"] not in avisados
              or p["descuento"] >= avisados[p["id"]] + C.REAVISAR_SI_BAJA_PUNTOS]
    nuevos.sort(key=lambda x: -x[0]["descuento"])
    print(f"Avisos nuevos: {len(nuevos)}")

    LIMITE = 40  # para no inundarte el chat (sobre todo la primera vez)
    for p, motivo in nuevos[:LIMITE]:
        if avisar(p, motivo):
            avisados[p["id"]] = p["descuento"]
        time.sleep(1.2)
    resto = nuevos[LIMITE:]
    if resto:
        lineas = [f"…y {len(resto)} ofertas más:"]
        for p, motivo in resto:
            lineas.append(f'-{p["descuento"]}% {html.escape(p["marca"])} {html.escape(p["nombre"])} '
                          f'{pesos(p["precio"])} <a href="{p["url"]}">link</a>')
            avisados[p["id"]] = p["descuento"]
        for i in range(0, len(lineas), 30):
            telegram("sendMessage", {"chat_id": CHAT_ID, "text": "\n".join(lineas[i:i + 30]),
                                     "parse_mode": "HTML", "disable_web_page_preview": "true"})
            time.sleep(1.2)

    estado["avisados"] = avisados
    ESTADO.write_text(json.dumps(estado, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
