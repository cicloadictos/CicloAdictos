# Ciclo Adictos – catálogo de bicicletas

## Publicar por primera vez
1. En github.com crea un repositorio **público** llamado exactamente `cicloadictos.github.io`, con la cuenta `cicloadictos`.
2. En **Settings → Pages → Source** elige **GitHub Actions**.
3. **Add file → Upload files**: arrastra todo el contenido de esta carpeta (no la carpeta) y da **Commit changes**.
4. Revisa que exista `.github/workflows/publicar.yml`. La carpeta `.github` está oculta en Mac (⌘ + Shift + . para verla). Si no se subió: **Add file → Create new file**, escribe esa ruta como nombre y pega el contenido.
5. En la pestaña **Actions**, al ver la palomita verde, el sitio está en `https://cicloadictos.github.io`.

## Agregar o cambiar una bicicleta
1. En `bicicletas.xlsx` agrega una fila (descarga, edita, vuelve a subir con el mismo nombre).
2. Sube las fotos a `fotos/<id>/`, con el mismo `id` del Excel. En GitHub web: crea en tu computadora una carpeta con ese nombre y arrástrala dentro de `fotos/`.
3. Nombra las fotos `1.jpg`, `2.jpg`, `3.jpg`… La `1` es la portada.
4. **Commit changes**. El sitio se actualiza solo en unos minutos.

Fotos: JPG, PNG, WEBP o HEIC, menos de 25 MB cada una. Se reducen automáticamente.

## Logos y portada (carpeta `assets/`)
- `logo.png` y `logo-oscuro.png`: logo del encabezado, para tema claro y oscuro.
- `logo-redondo.png`: miniatura del sitio, página de filosofía y marca de agua.
- `portada-1.jpg`, `portada-2.jpg`, `portada-3.jpg`: carrusel. Sus textos están en `build.py`, en `TEXTOS_PORTADA`.

La marca de agua se pone sola en las fotos de las bicis; sube tus fotos sin marca.

## Contacto y filosofía
- Correo, teléfono, WhatsApp, dirección y horario: edita `contacto.txt`. El mapa usa la dirección.
- Texto de filosofía: `sitio/filosofia.html`.

## Si algo no aparece
En **Actions**, abre la última ejecución: el resumen lista avisos (fila sin fotos, talla mal escrita, etc.).
Si sale una ✗ roja, el sitio anterior sigue publicado.

## Borrar los ejemplos
Borra las 4 filas `ejemplo-…` del Excel y sus carpetas en `fotos/`.

## Ver el sitio en tu computadora (opcional)
`pip install openpyxl pillow pillow-heif`, luego `python build.py` y abre `_site/index.html`.
