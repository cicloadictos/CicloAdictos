"""Genera el sitio en _site/ a partir de bicicletas.xlsx, fotos/ y assets/."""
import json, os, re, shutil, sys, unicodedata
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

def copiar_imagen(origen, destino_sin_ext):
    """Copia una foto reducida (máx. 1800 px) y sin metadatos. Devuelve la ruta web."""
    destino_sin_ext.parent.mkdir(parents=True, exist_ok=True)
    if origen.suffix.lower() == ".svg":
        destino = destino_sin_ext.with_suffix(".svg")
        shutil.copy(origen, destino)
    else:
        img = ImageOps.exif_transpose(Image.open(origen))
        alfa = img.mode in ("RGBA", "LA", "P")
        img = img.convert("RGBA" if alfa else "RGB")
        img.thumbnail((1800, 1800))
        destino = destino_sin_ext.with_suffix(".png" if alfa else ".jpg")
        img.save(destino, quality=85)
    return quote(destino.relative_to(OUT).as_posix())

def buscar_asset(nombre):
    carpeta = RAIZ / "assets"
    for p in sorted(carpeta.iterdir()) if carpeta.exists() else []:
        if p.stem.lower() == nombre and p.suffix.lower() in FOTOS_EXT:
            return copiar_imagen(p, OUT / "img" / nombre)
    return None

def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(RAIZ / "sitio", OUT)

    wb = load_workbook(RAIZ / "bicicletas.xlsx", data_only=True)
    hoja = wb["Bicicletas"] if "Bicicletas" in wb.sheetnames else wb.worksheets[0]
    filas = hoja.iter_rows(values_only=True)
    encabezados = [str(h).strip() if h else "" for h in next(filas)]
    claves = [norm(h) for h in encabezados]
    faltan = {"nombre", "modelo", "uso", "tallas", "precio"} - set(claves)
    if faltan:
        sys.exit(f"ERROR: al Excel le faltan las columnas: {', '.join(sorted(faltan))}")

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
                    fotos.append(copiar_imagen(p, OUT / "img" / bid / str(i)))
                except Exception as e:
                    avisos.append(f"Foto dañada o no compatible: {p.name} ({e})")
        if not fotos:
            avisos.append(f"Fila {n}: no hay fotos en fotos/{bid}/")

        usadas = {"id", "nombre", "modelo", "uso", "tallas", "precio", "descripcion", "publicar"}
        specs = [[h, str(d[k])] for h, k in zip(encabezados, claves) if k in d and k not in usadas]
        bicis.append({"id": bid, "nombre": str(d["nombre"]), "modelo": str(d.get("modelo", "")),
                      "usos": usos, "tallas": [t for t in TALLAS if t in escritas], "precio": precio,
                      "descripcion": str(d.get("descripcion", "")), "specs": specs, "fotos": fotos})

    datos = {"logo": buscar_asset("logo"), "logoOscuro": buscar_asset("logo-oscuro"),
             "portada": buscar_asset("portada"), "bicis": bicis}
    (OUT / "datos.js").write_text("window.DATOS = " + json.dumps(datos, ensure_ascii=False) + ";\n", encoding="utf-8")

    resumen = [f"## Sitio generado: {len(bicis)} bicicletas"] + [f"- ⚠️ {a}" for a in avisos]
    print("\n".join(resumen))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(resumen) + "\n")

if __name__ == "__main__":
    main()
