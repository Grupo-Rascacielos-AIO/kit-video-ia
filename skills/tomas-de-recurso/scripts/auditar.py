#!/usr/bin/env python3
"""Audita una carpeta de vídeos y fotos (local o de Google Drive sincronizado).

Uso:
    python auditar.py "<carpeta>"            # audita (y respeta lo ya etiquetado)
    python auditar.py "<carpeta>" --rehacer  # vuelve a sacar todas las miniaturas
    python auditar.py "<carpeta>" --saltar-nube  # no toca los archivos que están solo en la nube

Saca, para cada archivo: duración, resolución, orientación, fps, fecha, si tiene
audio, una hoja de contacto con 3 fotogramas (15 %, 50 % y 85 %), brillo y
nitidez (orientativos), y marca duplicados y tomas inservibles.

Resultado en <carpeta>/.auditoria/: catalogo.json, catalogo.csv, catalogo.html
y miniaturas/. No mueve, no renombra y no borra nada.
"""
import argparse
import hashlib
import os
import stat
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402

try:
    import numpy as np
except ImportError:  # sin numpy funciona igual, pero sin brillo ni nitidez
    np = None

LADO_ANALISIS = 256          # los fotogramas se analizan a 256 × 256 en gris
ALTO_MINIATURA = 240         # alto de cada fotograma en la hoja de contacto
MINIMO_SEGUNDOS = 2.0        # menos que esto no sirve como toma de recurso
UMBRAL_OSCURO = 40           # brillo medio 0-255
UMBRAL_BORROSO = 50          # varianza del laplaciano (orientativo)
BYTES_HUELLA = 4 * 1024 * 1024
CAMPOS_ETIQUETA = ["tema", "inmueble", "calidad", "plano", "descripcion"]


def solo_en_la_nube(ruta):
    """Intenta saber si el archivo es un marcador de Drive/OneDrive sin descargar."""
    try:
        st = os.stat(ruta)
    except OSError:
        return False
    atributos = getattr(st, "st_file_attributes", 0)
    if atributos:  # Windows
        RECALL_ON_DATA_ACCESS = 0x400000
        RECALL_ON_OPEN = 0x40000
        return bool(atributos & (RECALL_ON_DATA_ACCESS | RECALL_ON_OPEN | stat.FILE_ATTRIBUTE_OFFLINE))
    bloques = getattr(st, "st_blocks", None)
    return bloques == 0 and st.st_size > 4096  # Mac/Linux: ocupa 0 en disco


def listar_archivos(carpeta):
    for raiz, dirs, archivos in os.walk(carpeta):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != comun.CARPETA_AUDITORIA)
        for nombre in sorted(archivos):
            if nombre.startswith(".") or nombre.startswith("~$"):
                continue
            ext = Path(nombre).suffix.lower()
            if ext in comun.EXT_VIDEO or ext in comun.EXT_FOTO:
                yield Path(raiz) / nombre


def huella(ruta, tamano):
    h = hashlib.sha1()
    with open(ruta, "rb") as f:
        h.update(f.read(BYTES_HUELLA))
    h.update(str(tamano).encode())
    return h.hexdigest()[:16]


def inmueble_sugerido(ruta_relativa):
    """Deduce el inmueble o la zona por el nombre de las carpetas (saltando las genéricas y las de tema)."""
    temas = {comun.nombre_seguro(t).lower() for t in comun.TEMAS_POR_DEFECTO} | {"recursos"}
    for parte in reversed(Path(ruta_relativa).parts[:-1]):
        limpio = parte.strip()
        if limpio.lower() in comun.CARPETAS_GENERICAS or limpio.lower() in temas or limpio.startswith("_"):
            continue
        return limpio
    return ""


def fecha_de(info, ruta):
    etiquetas = dict(info.get("format", {}).get("tags", {}) or {})
    for s in info.get("streams", []):
        etiquetas.update({k: v for k, v in (s.get("tags") or {}).items() if k not in etiquetas})
    for clave in ("com.apple.quicktime.creationdate", "creation_time", "DateTimeOriginal", "date"):
        if clave in etiquetas:
            return str(etiquetas[clave])[:19].replace("T", " ")
    return datetime.fromtimestamp(os.path.getmtime(ruta)).strftime("%Y-%m-%d %H:%M:%S")


def laplaciano(gris):
    g = gris.astype(np.float32)
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    return float(lap.var())


def analizar_fotogramas(crudo, n):
    """Brillo medio y nitidez a partir de n fotogramas en gris de 256 × 256."""
    if np is None or not crudo:
        return None, None
    lado = LADO_ANALISIS
    datos = np.frombuffer(crudo, dtype=np.uint8)
    if datos.size < lado * lado * n:
        return None, None
    fotos = datos[: lado * lado * n].reshape(n, lado, lado)
    brillo = float(fotos.mean())
    nitidez = float(np.median([laplaciano(f) for f in fotos]))
    return round(brillo, 1), round(nitidez, 1)


def instantes(duracion):
    if not duracion or duracion <= 0.3:
        return [0.0, 0.0, 0.0]
    fin = max(duracion - 0.15, 0.0)
    return [min(duracion * p, fin) for p in (0.15, 0.50, 0.85)]


def hoja_de_video(ffmpeg, ruta, duracion, destino):
    """Una sola llamada a ffmpeg: hoja de contacto (3 fotogramas) + fotogramas en gris para analizar."""
    args = [ffmpeg, "-nostdin", "-v", "error", "-y"]
    for t in instantes(duracion):
        args += ["-ss", f"{t:.3f}", "-i", str(ruta)]
    filtro = []
    for i in range(3):
        filtro.append(
            f"[{i}:v]scale=-2:{ALTO_MINIATURA},setsar=1,format=yuv420p,split=2[h{i}][a{i}];"
            f"[a{i}]scale={LADO_ANALISIS}:{LADO_ANALISIS},format=gray[g{i}]"
        )
    filtro.append("[h0][h1][h2]hstack=inputs=3[hoja];[g0][g1][g2]vstack=inputs=3[gris]")
    args += [
        "-filter_complex", ";".join(filtro),
        "-map", "[hoja]", "-frames:v", "1", "-q:v", "4", str(destino),
        "-map", "[gris]", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1",
    ]
    crudo = comun.ejecutar(args, binario=True)
    return analizar_fotogramas(crudo, 3)


def convertir_heic(ruta, destino_jpg):
    """Las fotos HEIC del iPhone van en mosaico y ffmpeg a veces solo lee un trozo:
    se pasan antes a JPG con sips (Mac) o con pillow-heif (si está instalado)."""
    import shutil
    sips = shutil.which("sips")
    if sips:
        comun.ejecutar([sips, "-s", "format", "jpeg", str(ruta), "--out", str(destino_jpg)], comprobar=False)
        if Path(destino_jpg).exists():
            return True
    try:
        from PIL import Image
        import pillow_heif
        pillow_heif.register_heif_opener()
        Image.open(ruta).convert("RGB").save(destino_jpg, quality=90)
        return True
    except Exception:
        return False


def hoja_de_foto(ffmpeg, ruta, destino):
    args = [
        ffmpeg, "-nostdin", "-v", "error", "-y", "-i", str(ruta),
        "-filter_complex",
        f"[0:v]scale=-2:{ALTO_MINIATURA},setsar=1,format=yuv420p,split=2[h][a];"
        f"[a]scale={LADO_ANALISIS}:{LADO_ANALISIS},format=gray[gris]",
        "-map", "[h]", "-frames:v", "1", "-q:v", "4", str(destino),
        "-map", "[gris]", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1",
    ]
    crudo = comun.ejecutar(args, binario=True)
    return analizar_fotogramas(crudo, 1)


def auditar_archivo(ffmpeg, ffprobe, ruta, rel, aud, previa, rehacer):
    st = ruta.stat()
    ext = ruta.suffix.lower()
    tipo = "video" if ext in comun.EXT_VIDEO else "foto"
    toma = {
        "id": (previa or {}).get("id") or hashlib.sha1(rel.encode("utf-8")).hexdigest()[:10],
        "ruta": rel,
        "tipo": tipo,
        "tamano_mb": round(st.st_size / 1048576, 2),
        "bytes": st.st_size,
        "mtime": int(st.st_mtime),
        "motivos": [],
    }
    miniatura = aud / "miniaturas" / f"{toma['id']}.jpg"
    toma["miniatura"] = f"miniaturas/{toma['id']}.jpg"

    # Si no ha cambiado desde la última auditoría, reutilizar lo medido.
    if previa and not rehacer and previa.get("mtime") == toma["mtime"] \
            and previa.get("bytes") == toma["bytes"] and miniatura.exists() and "error" not in previa:
        for clave in ("duracion", "ancho", "alto", "orientacion", "fps", "fecha", "audio",
                      "brillo", "nitidez", "huella"):
            if clave in previa:
                toma[clave] = previa[clave]
        return toma, True

    toma["huella"] = huella(ruta, st.st_size)
    origen = ruta
    temporal = None
    if ext in (".heic", ".heif"):
        temporal = aud / "miniaturas" / f"_{toma['id']}.jpg"
        if convertir_heic(ruta, temporal):
            origen = temporal
    try:
        info = comun.ffprobe_json(ffprobe, origen)
    except Exception:
        info = {}
    video = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if video is None:
        if temporal and temporal.exists():
            temporal.unlink()
        toma["error"] = "no se puede leer (¿archivo dañado, solo en la nube o formato raro?)"
        toma["inservible"] = True
        toma["motivos"].append("no se puede leer")
        return toma, False

    ancho, alto = int(video.get("width", 0)), int(video.get("height", 0))
    if abs(comun.rotacion(video)) in (90, 270):
        ancho, alto = alto, ancho
    toma["ancho"], toma["alto"] = ancho, alto
    if alto > ancho * 1.05:
        toma["orientacion"] = "vertical"
    elif ancho > alto * 1.05:
        toma["orientacion"] = "horizontal"
    else:
        toma["orientacion"] = "cuadrada"
    toma["fecha"] = fecha_de(info, ruta)

    if tipo == "video":
        try:
            duracion = float(info.get("format", {}).get("duration") or video.get("duration") or 0)
        except ValueError:
            duracion = 0.0
        toma["duracion"] = round(duracion, 2)
        toma["fps"] = comun.fps_a_numero(video.get("avg_frame_rate") or video.get("r_frame_rate"))
        toma["audio"] = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
        brillo, nitidez = hoja_de_video(ffmpeg, origen, duracion, miniatura)
    else:
        toma["duracion"] = 0
        toma["fps"] = 0
        toma["audio"] = False
        brillo, nitidez = hoja_de_foto(ffmpeg, origen, miniatura)
    if temporal and temporal.exists():
        temporal.unlink()
    toma["brillo"], toma["nitidez"] = brillo, nitidez
    return toma, False


PISTAS_COPIA = ("copia", "copy", "(1)", "(2)", "(3)", " - 1", "_1.", "duplicado")


def prioridad_original(t):
    """Entre duplicados se queda como original: el que no parece copia, el más antiguo,
    el que está en una carpeta con nombre de inmueble y, por último, la ruta más corta."""
    nombre = Path(t["ruta"]).name.lower()
    parece_copia = any(p in nombre for p in PISTAS_COPIA)
    return (parece_copia, t.get("mtime", 0), not inmueble_sugerido(t["ruta"]), len(t["ruta"]), t["ruta"])


def marcar_problemas(tomas):
    # Duplicados: misma huella (primeros 4 MB + tamaño). Se queda el de ruta más corta.
    por_huella = {}
    for t in tomas:
        if t.get("huella"):
            por_huella.setdefault(t["huella"], []).append(t)
    # Además: mismo tamaño exacto y misma duración (por si la huella falla).
    por_tamano = {}
    for t in tomas:
        if t.get("tipo") == "video" and t.get("duracion"):
            por_tamano.setdefault((t.get("bytes"), t["duracion"]), []).append(t)
    grupos = list(por_huella.values()) + list(por_tamano.values())
    for t in tomas:
        t["duplicado_de"] = ""
    for grupo in grupos:
        if len(grupo) < 2:
            continue
        grupo = sorted(grupo, key=prioridad_original)
        original = grupo[0]
        for otro in grupo[1:]:
            if not otro["duplicado_de"] and otro is not original:
                otro["duplicado_de"] = original["id"]

    for t in tomas:
        motivos = [m for m in t.get("motivos", []) if m == "no se puede leer"]
        if t.get("duplicado_de"):
            motivos.append("duplicado")
        if t.get("tipo") == "video" and t.get("duracion") is not None and 0 < t["duracion"] < MINIMO_SEGUNDOS:
            motivos.append(f"muy corta (< {MINIMO_SEGUNDOS:g} s)")
        if t.get("brillo") is not None and t["brillo"] < UMBRAL_OSCURO:
            motivos.append("muy oscura")
        if t.get("nitidez") is not None and t["nitidez"] < UMBRAL_BORROSO:
            motivos.append("borrosa o movida (orientativo)")
        t["motivos"] = motivos
        t["inservible"] = any(m != "duplicado" for m in motivos)


def main():
    p = argparse.ArgumentParser(description="Audita una carpeta de tomas de recurso.")
    p.add_argument("carpeta")
    p.add_argument("--rehacer", action="store_true", help="vuelve a medir y sacar miniaturas de todo")
    p.add_argument("--saltar-nube", action="store_true", help="no lee los archivos que están solo en la nube")
    a = p.parse_args()

    carpeta = Path(a.carpeta).expanduser().resolve()
    if not carpeta.is_dir():
        comun.salir(f"No existe la carpeta: {carpeta}")
    ffmpeg, ffprobe = comun.buscar_programa("ffmpeg"), comun.buscar_programa("ffprobe")
    aud = comun.carpeta_auditoria(carpeta)
    (aud / "miniaturas").mkdir(parents=True, exist_ok=True)
    temas = comun.cargar_temas(carpeta)

    previo = comun.cargar_catalogo(carpeta, obligatorio=False) or {}
    previas_ruta = {t["ruta"]: t for t in previo.get("tomas", [])}
    previas_huella = {t["huella"]: t for t in previo.get("tomas", []) if t.get("huella")}

    archivos = list(listar_archivos(carpeta))
    n_videos = sum(1 for r in archivos if r.suffix.lower() in comun.EXT_VIDEO)
    en_nube = [r for r in archivos if solo_en_la_nube(r)]
    print(f"Carpeta: {carpeta}")
    print(f"Encontrados {len(archivos)} archivos ({n_videos} vídeos, {len(archivos) - n_videos} fotos).")
    print(f"Tiempo aproximado: {max(1, round(n_videos * 1.5 / 60))} min (≈ 1-2 s por vídeo; más si hay que descargarlos).")
    if en_nube:
        print(f"AVISO: {len(en_nube)} archivos parecen estar SOLO EN LA NUBE. "
              + ("Se saltan (--saltar-nube)." if a.saltar_nube else
                 "Se descargarán al leerlos (puede tardar y ocupar disco). Para evitarlo: márcalos "
                 "«Disponible sin conexión» en Google Drive o usa --saltar-nube."))
    if np is None:
        print("AVISO: falta numpy (pip install numpy). Se audita igual, pero sin brillo ni nitidez.")

    tomas, reutilizadas, saltadas = [], 0, 0
    inicio = time.time()
    for i, ruta in enumerate(archivos, 1):
        rel = ruta.relative_to(carpeta).as_posix()
        if a.saltar_nube and ruta in en_nube:
            saltadas += 1
            continue
        previa = previas_ruta.get(rel)
        try:
            toma, reutilizada = auditar_archivo(ffmpeg, ffprobe, ruta, rel, aud, previa, a.rehacer)
        except Exception as e:  # un archivo raro no para la auditoría
            toma = {"id": hashlib.sha1(rel.encode()).hexdigest()[:10], "ruta": rel,
                    "tipo": "video" if ruta.suffix.lower() in comun.EXT_VIDEO else "foto",
                    "error": str(e)[-300:], "inservible": True, "motivos": ["no se puede leer"],
                    "miniatura": ""}
            reutilizada = False
        reutilizadas += reutilizada
        # Conservar las etiquetas puestas antes (por ruta o, si se movió a mano, por huella).
        anterior = previa
        if not anterior:
            candidata = previas_huella.get(toma.get("huella", "") or "-")
            if candidata and not (carpeta / candidata["ruta"]).exists():
                anterior = candidata
        for campo in CAMPOS_ETIQUETA:
            toma[campo] = (anterior or {}).get(campo, "")
        toma["inmueble_sugerido"] = inmueble_sugerido(rel)
        tomas.append(toma)
        if i % 10 == 0 or i == len(archivos):
            print(f"  {i}/{len(archivos)} · {time.time() - inicio:.0f} s")

    marcar_problemas(tomas)
    catalogo = {
        "carpeta": str(carpeta),
        "generado": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "temas": temas,
        "tipos_plano": comun.TIPOS_PLANO,
        "tomas": tomas,
    }
    comun.guardar_catalogo(carpeta, catalogo)

    # Miniaturas de archivos que ya no existen: se dejan (no se borra nada).
    dup = sum(1 for t in tomas if t.get("duplicado_de"))
    malas = sum(1 for t in tomas if t.get("inservible"))
    sin = sum(1 for t in tomas if not t.get("tema"))
    print("\nListo en", f"{time.time() - inicio:.0f} s")
    print(f"  Tomas en el catálogo: {len(tomas)} (reutilizadas sin cambios: {reutilizadas}"
          + (f", saltadas por estar en la nube: {saltadas}" if saltadas else "") + ")")
    print(f"  Duplicados: {dup} · Inservibles: {malas} · Sin etiquetar: {sin}")
    print(f"  Catálogo: {aud / 'catalogo.json'}")
    print(f"  Para mirarlo: {aud / 'catalogo.html'} (doble clic)")


if __name__ == "__main__":
    main()
