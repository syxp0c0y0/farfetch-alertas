# =====================================================================
#  CONFIGURACIÓN — aquí cambias marcas, tallas y qué tan bueno debe ser
#  el descuento para que te avise. No necesitas tocar buscador.py.
# =====================================================================

PAIS = "mx"  # precios en pesos mexicanos

# IDs internos de Farfetch para cada marca (sacados de farfetch.com/mx)
MARCAS = {
    "AMI Paris": "228660",
    "Golden Goose": "353940",
    "Polo Ralph Lauren": "22775",
    "Off-White": "1205035",
    "On": "13219949",
}

# Categorías de hombre en Farfetch (parte de la URL)
CAT_PLAYERAS = "t-shirts-vests-2"         # playeras y long sleeve
CAT_SUDADERAS = "sweatshirts-2"           # sudaderas / crewnecks
CAT_HOODIES = "hoodies-2"
CAT_SUETERES = "sweaters-knitwear-2"      # suéteres y punto
CAT_TENIS = "trainers-2"
CAT_TARJETEROS = "wallets-cardholders-2"

# ---------------------------------------------------------------------
#  Descuento mínimo (%) para que te avise en cada búsqueda
# ---------------------------------------------------------------------
DESC_ROPA_MARCAS = 40        # playeras/hoodies/suéteres de tus 5 marcas
DESC_TENIS = 40              # tenis Golden Goose, Off-White y On
DESC_TARJETEROS = 40         # tarjeteros de marcas reconocidas
DESC_QUARTER_ZIP = 40        # quarter zips de cualquier marca
DESC_ABISMAL = 60            # "descuentos abismales" en cualquier marca

# Si un producto que ya te avisé baja todavía más (al menos estos puntos
# de %), te vuelve a avisar. Ej: estaba en -40% y ahora está en -55%.
REAVISAR_SI_BAJA_PUNTOS = 10

# ---------------------------------------------------------------------
#  Tallas
# ---------------------------------------------------------------------
TALLAS_ROPA = {"S", "M"}
# Tenis: 41-42 EU, 27 MX. También acepta 8.5 / 9 (escala US) porque
# algunas marcas (como On) publican la talla en US.
TALLAS_TENIS = {"41", "41.5", "41 1/2", "42", "27", "27 MX", "8.5", "9", "9 US", "8.5 US"}

# ---------------------------------------------------------------------
#  Tarjeteros: solo estas marcas cuentan como "reconocidas"
# ---------------------------------------------------------------------
MARCAS_TARJETEROS = {
    "prada", "saint laurent", "gucci", "bottega veneta", "loewe", "celine",
    "burberry", "balenciaga", "givenchy", "valentino garavani", "valentino",
    "dior", "dior homme", "fendi", "thom browne", "maison margiela",
    "off-white", "ami paris", "moncler", "montblanc", "tom ford",
    "alexander mcqueen", "dolce & gabbana", "versace", "ferragamo",
    "jacquemus", "acne studios", "palm angels", "stone island",
    "polo ralph lauren", "ralph lauren purple label", "golden goose",
    "amiri", "marni", "miu miu", "jil sander", "berluti", "zegna",
    "maison kitsuné", "a.p.c.", "coach", "michael kors", "hugo boss", "boss",
}

# ---------------------------------------------------------------------
#  Quarter zip: palabras que lo identifican en el nombre del producto
# ---------------------------------------------------------------------
PALABRAS_QUARTER_ZIP = [
    "quarter-zip", "quarter zip", "1/4 zip", "1/4-zip", "half-zip", "half zip",
    "zip-neck", "zip neck", "zip-up collar", "troyer", "zipped collar",
    "zip-detail funnel",
]

# ---------------------------------------------------------------------
#  Cuántas páginas (96 productos c/u) revisar como máximo por búsqueda.
#  Más páginas = más completo pero más lento y más riesgo de bloqueo.
# ---------------------------------------------------------------------
MAX_PAGINAS_MARCA = 3
MAX_PAGINAS_GENERAL = 4      # quarter zips, tarjeteros y abismales
SEGUNDOS_ENTRE_PETICIONES = 6
