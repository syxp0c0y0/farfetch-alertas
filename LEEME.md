# Buscador de ofertas en Farfetch → Telegram

Revisa farfetch.com/mx **cada hora**, en servidores de GitHub (tu Mac puede estar apagada), y te manda a Telegram foto, precio antes/después, tallas y link de cada oferta que cumpla:

| Qué busca | Descuento mínimo | Tallas |
|---|---|---|
| Playeras, long sleeve, sudaderas, hoodies y suéteres de AMI Paris, Golden Goose, Polo Ralph Lauren, Off-White y On | 40% | S o M |
| Tenis Golden Goose, Off-White y On | 40% | 41-42 / 27 MX |
| Tarjeteros de marcas reconocidas (Prada, Saint Laurent, Gucci, Bottega, etc.) | 40% | — |
| Quarter zips / half zips de cualquier marca | 40% | S o M |
| Cualquier cosa de hombre (lo más nuevo del sale) | 60% | S/M o 41-42 |

Todo se cambia en `config.py`. No te avisa dos veces de lo mismo, salvo que el producto baje 10 puntos más (de -40% a -50%, por ejemplo).

---

## Instalación (unos 10 minutos)

### 1. Crea tu bot de Telegram
1. En Telegram busca **@BotFather** y mándale `/newbot`.
2. Ponle un nombre (ej. *Ofertas Farfetch Axel*) y un usuario que termine en `bot`.
3. Te da un **token**, algo como `7123456789:AAH...`. **Guárdalo.**
4. Abre el chat con tu bot nuevo y mándale cualquier mensaje (por ejemplo "hola").
5. Busca **@userinfobot**, mándale un mensaje y te responde tu **Id** (un número). Ese es tu **chat ID**.

### 2. Sube el proyecto a GitHub
1. Crea una cuenta en github.com si no tienes.
2. Arriba a la derecha: **+ → New repository**. Nombre: `farfetch-alertas`. Elige **Public** (los repositorios públicos tienen minutos gratis ilimitados; tu token NO queda visible porque va en "Secrets"). Dale **Create repository**.
3. En el repositorio vacío haz clic en **uploading an existing file** y arrastra `buscador.py`, `config.py`, `requirements.txt` y `LEEME.md`. Dale **Commit changes**.
4. El archivo del horario va en una carpeta oculta, así que créalo a mano: **Add file → Create new file**. En el nombre escribe exactamente `.github/workflows/farfetch.yml`, pega el contenido de ese archivo y dale **Commit changes**.

### 3. Guarda tus claves de Telegram
En el repositorio: **Settings → Secrets and variables → Actions → New repository secret**. Crea dos:
- `TELEGRAM_TOKEN` = el token de BotFather
- `TELEGRAM_CHAT_ID` = tu número de @userinfobot

### 4. Primera prueba
**Actions** → (si te lo pide, *I understand, enable workflows*) → **Buscar ofertas Farfetch** → **Run workflow**. Tarda unos 5-8 minutos.

- Si te llegan ofertas a Telegram, ya quedó. A partir de ahí corre solo cada hora.
- La primera vez pueden llegar muchas de golpe (todo lo que ya estaba en descuento). Después solo te llega lo nuevo.

---

## Si algo falla
- **Te llega "⚠️ no pudo leer Farfetch"**: Farfetch bloqueó a los servidores de GitHub. Revisa el registro en *Actions* y avísame para ajustarlo.
- **No llega nada y en Actions sale verde**: abre la ejecución → "Buscar y avisar". Al final dice cuántas páginas leyó y cuántas ofertas encontró. Si leyó páginas pero hay 0 ofertas, en ese momento simplemente no hay nada que cumpla.
- **Error de Telegram 400/401**: el token o el chat ID están mal, o no le mandaste mensaje primero al bot.
- GitHub pausa los horarios si un repositorio pasa 60 días sin cambios. Como el buscador guarda `estado.json` en cada vuelta, eso no debería pasar.
