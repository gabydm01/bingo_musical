#!/usr/bin/env python3
"""
BINGO MUSICAL: todo lo necesario para la fiesta.

Uso:
  python bingo_fiesta.py descargar   -> baja la playlist de Spotify a canciones.txt
  python bingo_fiesta.py preparar    -> crea cartones_bingo.pdf y web/index.html
  python bingo_fiesta.py servir      -> sirve la web en tu wifi (los móviles escanean el QR)
  python bingo_fiesta.py             -> descargar (solo si no existe canciones.txt) + preparar

Puedes editar canciones.txt a mano (una canción por línea) antes de "preparar".

IMPORTANTE: los cartones salen de ID_PARTIDA + la lista de canciones. Si cambias
cualquiera de las dos cosas, cambian TODOS los cartones: vuelve a imprimir el PDF
y a subir la web a la vez.
"""
import hashlib
import json
import re
import socket
import sys
from pathlib import Path

# ============================================================
# CONFIGURACIÓN
# ============================================================
# PLAYLIST_URL = "https://open.spotify.com/playlist/4D01i364JYhm4zoGQyObaY?si=PElSN8jQQFupYsnQhTLNsQ"
# PLAYLIST_URL = "https://open.spotify.com/playlist/0trsfF7UatPDg1ZOCaolA4?si=b_iq1LYSTzGhdZZO57qIng"
# PLAYLIST_URL = "https://open.spotify.com/playlist/2R0KwmNZwD5oyOTeq6UoSx?si=RZmqiiWEQ4ud9vPn6sANxA"
PLAYLIST_URL = "https://open.spotify.com/playlist/7CQUBWx1UshCAbgEU6MECs?si=4xQlGH-_TeG-ZN9S52q39Q"
ID_PARTIDA = "fiesta-2026"      # cámbialo para tener cartones nuevos en otra fiesta
DIMENSION = 3                   # 4 = cartones de 4x4 (16 canciones)
NUM_CARTONES = 25               # cartones impresos (Nº 1 ... Nº 20)
TITULO = "BINGO MUSICAL"
URL_WEB = "https://gabydm01.github.io/bingo_musical/"                    # p. ej. "https://mi-bingo.netlify.app/" -> añade al PDF una página con el QR
PRIMER_NUMERO_MOVIL = 1000      # los móviles reciben números >= 1000 (los impresos son 1..NUM_CARTONES)

BASE = Path(__file__).resolve().parent
ARCHIVO_CANCIONES = BASE / "canciones.txt"
PLANTILLA = BASE / "plantilla.html"
CARPETA_WEB = BASE / "web"
NOMBRE_PDF = BASE / "cartones_bingo.pdf"
PUERTO = 8000
# ============================================================


# ------------------------------------------------------------
# Generador aleatorio con semilla: IDÉNTICO al de plantilla.html.
# Así el cartón Nº 7 es el mismo en papel y en el móvil.
# ------------------------------------------------------------
M32 = 0xFFFFFFFF


def fnv1a(texto: str) -> int:
    h = 0x811C9DC5
    for b in texto.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & M32
    return h


def mulberry32(semilla: int):
    estado = semilla & M32

    def rnd() -> float:
        nonlocal estado
        estado = (estado + 0x6D2B79F5) & M32
        t = estado
        t = ((t ^ (t >> 15)) * (t | 1)) & M32
        t = ((t + (((t ^ (t >> 7)) * (t | 61)) & M32)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296

    return rnd


def indices_carton(numero: int, n_canciones: int, dim: int, id_partida: str, huella: str):
    """Índices (en la lista de canciones) del cartón 'numero'. Fisher-Yates parcial."""
    rnd = mulberry32(fnv1a(f"{id_partida}|{huella}#{numero}"))
    idx = list(range(n_canciones))
    n = dim * dim
    for i in range(n):
        j = i + int(rnd() * (n_canciones - i))
        idx[i], idx[j] = idx[j], idx[i]
    return idx[:n]


def huella_lista(canciones):
    """Código corto que identifica la lista. Se imprime en el PDF y sale en el panel del DJ."""
    datos = json.dumps(canciones, ensure_ascii=False).encode("utf-8")
    return hashlib.sha1(datos).hexdigest()[:6]


# ------------------------------------------------------------
# Canciones
# ------------------------------------------------------------
def extraer_canciones(url, limite=None):
    """
    Extrae los nombres de las canciones de una playlist de Spotify
    sin necesidad de API key ni cuenta Premium.
    (Igual que en bingo.py)
    """
    from spotify_scraper import SpotifyClient

    with SpotifyClient() as client:
        # Obtener la playlist completa
        playlist = client.get_playlist(url, max_tracks=limite)

        # Extraer solo los nombres de las canciones
        canciones = []
        for item in playlist.tracks:
            if item.track:  # Algunos items pueden estar vacíos
                canciones.append(item.track.name)

        return canciones


def descargar_canciones():
    print("🎵 Extrayendo canciones de la playlist...")
    try:
        canciones = extraer_canciones(PLAYLIST_URL)
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"   Puedes escribir las canciones a mano en {ARCHIVO_CANCIONES.name} (una por línea).")
        sys.exit(1)

    with open(ARCHIVO_CANCIONES, "w", encoding="utf-8") as f:
        for cancion in canciones:
            f.write(cancion + "\n")

    print(f"✅ ¡Listo! Se han extraído {len(canciones)} canciones.")
    print(f"📁 Guardadas en '{ARCHIVO_CANCIONES.name}' (puedes editarlo)")
    for i, c in enumerate(canciones, 1):
        print(f"  {i}. {c}")


def limpiar(titulo: str) -> str:
    t = re.sub(r"\([^)]*\)", "", titulo)            # (feat. ...)
    t = re.sub(r"\[[^\]]*\]", "", t)                # [Remix]
    t = re.split(r"\s+[-–]\s+", t)[0]               # " - Prod. King DouDou", " - Remix 2"
    t = re.sub(r"\s+", " ", t).strip()
    return t or titulo.strip()


def leer_canciones():
    if not ARCHIVO_CANCIONES.exists():
        sys.exit(f"❌ No existe {ARCHIVO_CANCIONES.name}. Ejecuta: python bingo_fiesta.py descargar")
    canciones, vistas = [], set()
    for linea in ARCHIVO_CANCIONES.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        c = limpiar(linea)
        clave = c.casefold()
        if clave not in vistas:
            vistas.add(clave)
            canciones.append(c)
    return canciones


# ------------------------------------------------------------
# PDF
# ------------------------------------------------------------
def generar_pdf(canciones, huella):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas

    FUENTE, NEGRITA = "Helvetica", "Helvetica-Bold"
    AZUL = (0.10, 0.14, 0.49)
    CELDA_A, CELDA_B = (0.96, 0.96, 1.0), (0.90, 0.90, 0.98)

    def ajustar_texto(texto, ancho, alto):
        """Devuelve (tamaño, líneas) más grande que cabe, midiendo el texto de verdad."""
        for size in range(14, 5, -1):
            lineas, actual = [], ""
            for palabra in texto.split():
                prueba = f"{actual} {palabra}".strip()
                if stringWidth(prueba, FUENTE, size) <= ancho:
                    actual = prueba
                else:
                    if actual:
                        lineas.append(actual)
                    actual = palabra
            if actual:
                lineas.append(actual)
            cabe_ancho = all(stringWidth(l, FUENTE, size) <= ancho for l in lineas)
            if cabe_ancho and len(lineas) * size * 1.2 <= alto and len(lineas) <= 4:
                return size, lineas
        return 6, lineas[:4]

    def dibujar_carton(c, x, y, lado, numero):
        # Título y número encima del cartón
        c.setFillColorRGB(*AZUL)
        c.setFont(NEGRITA, 16)
        c.drawString(x, y + lado + 0.45 * cm, TITULO)
        c.setFont(NEGRITA, 14)
        c.drawRightString(x + lado, y + lado + 0.45 * cm, f"Cartón Nº {numero}")

        celda = lado / DIMENSION
        margen = 0.2 * cm
        idx = indices_carton(numero, len(canciones), DIMENSION, ID_PARTIDA, huella)
        c.setLineWidth(1)
        c.setStrokeColorRGB(0.2, 0.2, 0.4)
        for k, i_cancion in enumerate(idx):
            fila, col = divmod(k, DIMENSION)
            cx = x + col * celda
            cy = y + (DIMENSION - 1 - fila) * celda
            c.setFillColorRGB(*(CELDA_B if (fila + col) % 2 == 0 else CELDA_A))
            c.rect(cx, cy, celda, celda, fill=1, stroke=1)

            size, lineas = ajustar_texto(canciones[i_cancion], celda - 2 * margen, celda - 2 * margen)
            alto_linea = size * 1.2
            # Primera línea arriba (en PDF la Y crece hacia arriba)
            y_linea = cy + celda / 2 + (len(lineas) * alto_linea) / 2 - size
            c.setFillColorRGB(0, 0, 0)
            c.setFont(FUENTE, size)
            for linea in lineas:
                c.drawCentredString(cx + celda / 2, y_linea, linea)
                y_linea -= alto_linea

        c.setStrokeColorRGB(*AZUL)
        c.setLineWidth(3)
        c.roundRect(x, y, lado, lado, 8, fill=0, stroke=1)

        c.setFont(FUENTE, 8)
        c.setFillColorRGB(0.4, 0.4, 0.4)
        c.drawString(x, y - 0.45 * cm, f"Partida: {ID_PARTIDA} · lista {huella}")

    c = canvas.Canvas(str(NOMBRE_PDF), pagesize=A4)
    ancho, alto = A4

    # Página opcional con el QR para que los jugadores jueguen en el móvil
    if URL_WEB:
        from reportlab.graphics import renderPDF
        from reportlab.graphics.barcode.qr import QrCodeWidget
        from reportlab.graphics.shapes import Drawing

        qr = QrCodeWidget(URL_WEB)
        x0, y0, x1, y1 = qr.getBounds()
        tam = 14 * cm
        d = Drawing(tam, tam, transform=[tam / (x1 - x0), 0, 0, tam / (y1 - y0), 0, 0])
        d.add(qr)
        c.setFillColorRGB(*AZUL)
        c.setFont(NEGRITA, 40)
        c.drawCentredString(ancho / 2, alto - 4 * cm, TITULO)
        c.setFont(FUENTE, 22)
        c.drawCentredString(ancho / 2, alto - 5.5 * cm, "Escanea y te toca un cartón")
        renderPDF.draw(d, c, (ancho - tam) / 2, alto / 2 - tam / 2 - 1 * cm)
        c.setFont(FUENTE, 12)
        c.drawCentredString(ancho / 2, 3 * cm, URL_WEB)
        c.showPage()

    # Cartones: 2 por página
    lado = min(ancho - 4 * cm, (alto - 7 * cm) / 2)
    x = (ancho - lado) / 2
    y_arriba = alto - 2.5 * cm - lado
    y_abajo = 2.5 * cm
    for numero in range(1, NUM_CARTONES + 1):
        arriba = numero % 2 == 1
        dibujar_carton(c, x, y_arriba if arriba else y_abajo, lado, numero)
        if not arriba or numero == NUM_CARTONES:
            c.showPage()

    # Hoja del DJ: lista para ir tachando en papel
    def cabecera():
        c.setFillColorRGB(*AZUL)
        c.setFont(NEGRITA, 18)
        c.drawString(2 * cm, alto - 2 * cm, f"Hoja del DJ: {len(canciones)} canciones")
        c.setFont(FUENTE, 9)
        c.setFillColorRGB(0.4, 0.4, 0.4)
        c.drawString(2 * cm, alto - 2.6 * cm, f"Partida: {ID_PARTIDA} · lista {huella}")

    cabecera()
    filas_por_col, paso = 32, 0.72 * cm
    for i, cancion in enumerate(canciones):
        pos = i % (filas_por_col * 2)
        if i and pos == 0:
            c.showPage()
            cabecera()
        col, fila = divmod(pos, filas_por_col)
        xx = 2 * cm + col * 8.8 * cm
        yy = alto - 3.6 * cm - fila * paso
        c.setStrokeColorRGB(0.2, 0.2, 0.4)
        c.setLineWidth(1)
        c.rect(xx, yy - 0.1 * cm, 0.4 * cm, 0.4 * cm)
        c.setFillColorRGB(0, 0, 0)
        c.setFont(FUENTE, 10)
        texto = f"{i + 1}. {cancion}"
        while stringWidth(texto, FUENTE, 10) > 7.9 * cm:
            texto = texto[:-2] + "…"
        c.drawString(xx + 0.6 * cm, yy, texto)
    c.showPage()
    c.save()
    print(f"✅ PDF: {NOMBRE_PDF.name} ({NUM_CARTONES} cartones de {DIMENSION}x{DIMENSION})")


# ------------------------------------------------------------
# Web
# ------------------------------------------------------------
def generar_web(canciones, huella):
    if not PLANTILLA.exists():
        sys.exit(f"❌ Falta {PLANTILLA.name} junto a este script.")
    config = {
        "id": ID_PARTIDA,
        "huella": huella,
        "dimension": DIMENSION,
        "titulo": TITULO,
        "numCartonesImpresos": NUM_CARTONES,
        "primerNumeroMovil": PRIMER_NUMERO_MOVIL,
        "canciones": canciones,
    }
    datos = json.dumps(config, ensure_ascii=False, indent=1).replace("</", "<\\/")
    html = PLANTILLA.read_text(encoding="utf-8").replace("__CONFIG__", datos)
    CARPETA_WEB.mkdir(exist_ok=True)
    (CARPETA_WEB / "index.html").write_text(html, encoding="utf-8")
    print(f"✅ Web: {CARPETA_WEB.name}/index.html (sube esta carpeta, o usa 'servir')")


def preparar():
    canciones = leer_canciones()
    necesarias = DIMENSION * DIMENSION
    if len(canciones) < necesarias:
        sys.exit(f"❌ Un cartón de {DIMENSION}x{DIMENSION} necesita {necesarias} canciones; tienes {len(canciones)}.")
    huella = huella_lista(canciones)
    print(f"📚 {len(canciones)} canciones · partida '{ID_PARTIDA}' · lista {huella}")
    if len(canciones) < necesarias * 2:
        print("⚠️  Hay pocas canciones para este tamaño: los cartones se parecerán mucho.")
    generar_pdf(canciones, huella)
    generar_web(canciones, huella)


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def servir():
    import functools
    import http.server

    if not (CARPETA_WEB / "index.html").exists():
        preparar()
    ip = ip_local()
    print("\n📱 Jugadores (misma wifi):  http://%s:%d/" % (ip, PUERTO))
    print("🎛️  DJ (en este equipo):      http://%s:%d/?dj" % (ip, PUERTO))
    print("   El QR para los jugadores sale en el panel del DJ. Ctrl+C para parar.\n")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(CARPETA_WEB))
    http.server.ThreadingHTTPServer(("0.0.0.0", PUERTO), handler).serve_forever()


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "descargar":
        descargar_canciones()
    elif orden == "preparar":
        preparar()
    elif orden == "servir":
        servir()
    elif orden == "":
        if not ARCHIVO_CANCIONES.exists():
            descargar_canciones()
        preparar()
    else:
        print(__doc__)
