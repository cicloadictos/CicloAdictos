"""Genera el sitio en _site/ a partir de bicicletas.xlsx, contacto.txt, fotos/ y assets/."""
import base64, csv, html, io, json, os, re, shutil, sys, unicodedata, urllib.request
from pathlib import Path
from urllib.parse import quote
from openpyxl import load_workbook
from PIL import Image, ImageOps

try:
    from pillow_heif import register_heif_opener  # fotos de iPhone (HEIC)
    register_heif_opener()
except ImportError:
    pass

RAIZ = Path(__file__).parent
OUT = RAIZ / "_site"
FOTOS_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".svg"}
TALLAS = ["XS", "S", "M", "L", "XL"]
USOS = {"gravel": "Gravel", "ruta": "Ruta", "urbana": "Urbana", "urbano": "Urbana",
        "mtb": "MTB", "montana": "MTB"}
avisos = []

# Páginas dedicadas por tipo de bicicleta: archivo, título, frase
TIPOS = {
    "Gravel": ("gravel", "Bicicletas gravel", "Asfalto, terracería y todo lo que hay en medio."),
    "Ruta": ("ruta", "Bicicletas de ruta", "Ligeras y rápidas, para sumar kilómetros en carretera."),
    "Urbana": ("urbana", "Bicicletas urbanas", "Cómodas y prácticas para moverte todos los días."),
    "MTB": ("mtb", "Bicicletas de montaña", "Para subir, bajar y perderte en los senderos."),
}

# Marca de agua (assets/logo-redondo.png) en las fotos de las bicis, abajo a la izquierda
MARCA_TAMANO = 0.15    # proporción del lado menor de la foto
MARCA_OPACIDAD = 0.85

def norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

def orden_natural(p):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p.name.lower())]

def partir(v):
    return [x.strip() for x in re.split(r"[,;/|]+", str(v or "")) if x.strip()]

def leer_precio(v):
    if isinstance(v, (int, float)):
        return v
    t = re.sub(r"[^\d.]", "", str(v or ""))
    try:
        return float(t)
    except ValueError:
        return None

def cargar_marca():
    p = RAIZ / "assets" / "logo-redondo.png"
    if not p.exists():
        avisos.append("Falta assets/logo-redondo.png: las fotos salen sin marca de agua.")
        return None
    m = Image.open(p).convert("RGBA")
    m.putalpha(m.getchannel("A").point(lambda v: round(v * MARCA_OPACIDAD)))
    return m

def marcar(img, marca):
    lado = max(1, round(min(img.size) * MARCA_TAMANO))
    margen = round(min(img.size) * 0.03)
    sello = marca.resize((lado, lado), Image.LANCZOS)
    img.paste(sello, (margen, img.height - lado - margen), sello)

def marcar_svg(texto, marca):
    vb = re.search(r'viewBox="([^"]+)"', texto)
    if not vb:
        return texto
    x, y, w, h = map(float, re.split(r"[\s,]+", vb[1].strip()))
    lado, margen = min(w, h) * MARCA_TAMANO, min(w, h) * 0.03
    b = io.BytesIO()
    marca.resize((240, 240), Image.LANCZOS).save(b, "PNG")
    img = (f'<image x="{x + margen}" y="{y + h - lado - margen}" width="{lado}" height="{lado}" '
           f'href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>')
    return texto.replace("</svg>", img + "</svg>")

def copiar_imagen(origen, destino_sin_ext, maximo=1800, marca=None):
    """Copia una foto reducida, sin metadatos y con marca de agua opcional. Devuelve la ruta web."""
    destino_sin_ext.parent.mkdir(parents=True, exist_ok=True)
    if origen.suffix.lower() == ".svg":
        destino = destino_sin_ext.with_suffix(".svg")
        texto = origen.read_text(encoding="utf-8")
        destino.write_text(marcar_svg(texto, marca) if marca else texto, encoding="utf-8")
    else:
        img = ImageOps.exif_transpose(Image.open(origen))
        alfa = img.mode in ("RGBA", "LA", "P")
        img = img.convert("RGBA" if alfa else "RGB")
        img.thumbnail((maximo, maximo))
        if marca:
            marcar(img, marca)
        destino = destino_sin_ext.with_suffix(".png" if alfa else ".jpg")
        img.save(destino, quality=85)
    return quote(destino.relative_to(OUT).as_posix())

def buscar_asset(nombre, maximo=1800):
    carpeta = RAIZ / "assets"
    for p in sorted(carpeta.iterdir()) if carpeta.exists() else []:
        if p.stem.lower() == nombre and p.suffix.lower() in FOTOS_EXT:
            return copiar_imagen(p, OUT / "img" / nombre, maximo)
    return None

# Textos del carrusel de portada: el 1.º va con assets/portada-1, etc.
TEXTOS_PORTADA = ["Buscamos por ti las mejores bicis", "100% de confianza", "El mejor servicio"]

def leer_filas():
    """Filas de la hoja de Google (si hoja.txt trae su enlace) o, si no, de bicicletas.xlsx."""
    p, url = RAIZ / "hoja.txt", ""
    for linea in p.read_text(encoding="utf-8-sig").splitlines() if p.exists() else []:
        if linea.strip() and not linea.lstrip().startswith("#"):
            url = linea.strip()
            break
    if not url:
        wb = load_workbook(RAIZ / "bicicletas.xlsx", data_only=True)
        return wb["Bicicletas"].iter_rows(values_only=True) if "Bicicletas" in wb.sheetnames else wb.worksheets[0].iter_rows(values_only=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            texto = r.read().decode("utf-8-sig")
    except Exception as e:
        sys.exit(f"ERROR: no se pudo leer la hoja de Google ({e}). Revisa el enlace de hoja.txt y que esté publicada en la web.")
    return ([c.strip() for c in fila] for fila in csv.reader(io.StringIO(texto)))

def url_sitio():
    """Dirección pública, para que la miniatura funcione al compartir el enlace."""
    dueno, _, repo = os.environ.get("GITHUB_REPOSITORY", "").lower().partition("/")
    if not repo:
        return ""
    base = f"https://{dueno}.github.io/"
    return base if repo == f"{dueno}.github.io" else base + os.environ["GITHUB_REPOSITORY"].split("/")[1] + "/"

def leer_contacto():
    datos, p = {}, RAIZ / "contacto.txt"
    for linea in p.read_text(encoding="utf-8-sig").splitlines() if p.exists() else []:
        clave, sep, valor = linea.partition(":")
        if sep and not linea.lstrip().startswith("#") and valor.strip():
            datos[norm(clave)] = valor.strip()
    for c in ("correo", "telefono", "direccion"):
        if c not in datos:
            avisos.append(f"contacto.txt: falta '{c}', se muestra 'Próximamente'.")
    return datos

def html_contacto():
    c = leer_contacto()
    e = lambda v: html.escape(v, quote=True)
    pronto = '<span class="pronto">Próximamente</span>'
    def telefono(v, prefijo):
        d = re.sub(r"\D", "", v)
        d = "52" + d if len(d) == 10 else d
        return f'<a href="{prefijo}{d}">{e(v)}</a>'
    filas = [("Correo", f'<a href="mailto:{e(c["correo"])}">{e(c["correo"])}</a>' if "correo" in c else pronto),
             ("Teléfono", telefono(c["telefono"], "tel:+") if "telefono" in c else pronto)]
    if "whatsapp" in c:
        filas.append(("WhatsApp", telefono(c["whatsapp"], "https://wa.me/")))
    filas.append(("Dirección", e(c["direccion"]) if "direccion" in c else pronto))
    if "horario" in c:
        filas.append(("Horario", e(c["horario"])))
    lista = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in filas)
    q = quote(c.get("direccion", "Ciudad de México"))
    mapa = f'<iframe class="mapa" title="Mapa" loading="lazy" src="https://www.google.com/maps?q={q}&amp;output=embed"></iframe>'
    if "direccion" in c:
        mapa += f'<p><a class="enlace" href="https://www.google.com/maps/search/?api=1&amp;query={q}">Abrir en Google Maps</a></p>'
    return lista, mapa

def paginas():
    leer = lambda n: (RAIZ / "sitio" / n).read_text(encoding="utf-8")
    base, url = leer("base.html"), url_sitio()
    def escribir(archivo, titulo, contenido, uso=""):
        t = base
        for k, v in {"TITULO": titulo, "USO": uso, "URL": url, "CONTENIDO": contenido}.items():
            t = t.replace("{{" + k + "}}", v)
        (OUT / archivo).write_text(t, encoding="utf-8")
    cat = leer("catalogo.html")
    escribir("index.html", "Ciclo Adictos · Tienda de bicicletas en la CDMX",
             cat.replace("{{INICIO}}", '<div class="portada" id="portada"></div>'))
    for uso, (archivo, titulo, frase) in TIPOS.items():
        inicio = f'<div class="titulo"><h1>{titulo}</h1><p>{frase}</p></div>'
        escribir(archivo + ".html", f"{titulo} · Ciclo Adictos", cat.replace("{{INICIO}}", inicio), uso)
    escribir("bici.html", "Bicicleta · Ciclo Adictos", leer("bici.html"))
    escribir("filosofia.html", "Nuestra filosofía · Ciclo Adictos", leer("filosofia.html"))
    lista, mapa = html_contacto()
    escribir("contacto.html", "Contacto · Ciclo Adictos",
             leer("contacto.html").replace("{{DATOS}}", lista).replace("{{MAPA}}", mapa))

def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    for p in (RAIZ / "sitio").iterdir():
        if p.suffix != ".html":
            shutil.copy(p, OUT)
    marca = cargar_marca()

    filas = leer_filas()
    encabezados = [str(h).strip() if h else "" for h in next(filas)]
    claves = [norm(h) for h in encabezados]
    faltan = {"nombre", "modelo", "uso", "tallas", "precio"} - set(claves)
    if faltan:
        sys.exit(f"ERROR: a la hoja le faltan las columnas: {', '.join(sorted(faltan))}")

    carpetas = {}
    if (RAIZ / "fotos").exists():
        carpetas = {norm(c.name): c for c in (RAIZ / "fotos").iterdir() if c.is_dir()}

    bicis, vistos = [], set()
    for n, fila in enumerate(filas, start=2):
        d = {k: v for k, v in zip(claves, fila) if k and v not in (None, "")}
        if not d:
            continue
        if "nombre" not in d:
            avisos.append(f"Fila {n}: sin nombre, no se publicó.")
            continue
        bid = norm(d.get("id") or f"{d['nombre']} {d.get('modelo', '')}")
        if not bid or bid in vistos:
            avisos.append(f"Fila {n}: id vacío o repetido ('{bid}'), no se publicó.")
            continue
        vistos.add(bid)
        if norm(d.get("publicar", "si")) == "no":
            continue

        usos = []
        for u in partir(d.get("uso")):
            if norm(u) in USOS:
                usos.append(USOS[norm(u)])
            else:
                avisos.append(f"Fila {n}: uso '{u}' no reconocido (Gravel, Ruta, Urbana, MTB).")
        escritas = [t.upper() for t in partir(d.get("tallas"))]
        for t in escritas:
            if t not in TALLAS:
                avisos.append(f"Fila {n}: talla '{t}' no reconocida (XS, S, M, L, XL).")
        precio = leer_precio(d.get("precio"))
        if precio is None:
            avisos.append(f"Fila {n}: sin precio válido, se muestra 'Consultar'.")

        fotos = []
        carpeta = carpetas.get(bid)
        if carpeta:
            archivos = sorted((p for p in carpeta.iterdir() if p.suffix.lower() in FOTOS_EXT), key=orden_natural)
            for i, p in enumerate(archivos, 1):
                try:
                    fotos.append(copiar_imagen(p, OUT / "img" / bid / str(i), marca=marca))
                except Exception as e:
                    avisos.append(f"Foto dañada o no compatible: {p.name} ({e})")
        if not fotos:
            avisos.append(f"Fila {n}: no hay fotos en fotos/{bid}/")

        usadas = {"id", "nombre", "modelo", "uso", "tallas", "precio", "descripcion", "publicar"}
        specs = [[h, str(d[k])] for h, k in zip(encabezados, claves) if k in d and k not in usadas]
        bicis.append({"id": bid, "nombre": str(d["nombre"]), "modelo": str(d.get("modelo", "")),
                      "usos": usos, "tallas": [t for t in TALLAS if t in escritas], "precio": precio,
                      "descripcion": str(d.get("descripcion", "")), "specs": specs, "fotos": fotos})

    if marca:
        redondo = Image.open(RAIZ / "assets" / "logo-redondo.png").convert("RGBA")
        (OUT / "img").mkdir(exist_ok=True)
        redondo.resize((600, 600), Image.LANCZOS).save(OUT / "img" / "logo-redondo.png")
        redondo.resize((64, 64), Image.LANCZOS).save(OUT / "img" / "favicon.png")
        for nombre, lado in (("icono", 180), ("compartir", 600)):  # fondo blanco: iPhone y WhatsApp
            fondo = Image.new("RGB", (lado, lado), "white")
            r = redondo.resize((round(lado * .9),) * 2, Image.LANCZOS)
            fondo.paste(r, (round(lado * .05),) * 2, r)
            fondo.save(OUT / "img" / f"{nombre}.png")
    paginas()

    datos = {"logo": buscar_asset("logo"), "logoOscuro": buscar_asset("logo-oscuro"),
             "portadas": [{"src": src, "texto": t} for i, t in enumerate(TEXTOS_PORTADA, 1)
                         if (src := buscar_asset(f"portada-{i}", 2400))],
             "bicis": bicis}
    (OUT / "datos.js").write_text("window.DATOS = " + json.dumps(datos, ensure_ascii=False) + ";\n", encoding="utf-8")

    resumen = [f"## Sitio generado: {len(bicis)} bicicletas"] + [f"- ⚠️ {a}" for a in avisos]
    print("\n".join(resumen))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(resumen) + "\n")

if __name__ == "__main__":
    main()
