"""Piezas comunes de los scripts de tomas-de-recurso.

Solo usa la biblioteca estándar de Python. Funciona en Mac, Windows y Linux.
"""
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Que los acentos se vean bien también en la consola de Windows.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CARPETA_AUDITORIA = ".auditoria"
CARPETA_REVISAR = "_revisar"

EXT_VIDEO = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".mts", ".3gp", ".webm"}
EXT_FOTO = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}

# Lista de temas por defecto. Se copia a .auditoria/temas.txt la primera vez
# y el agente puede editar ese archivo (una línea por tema).
TEMAS_POR_DEFECTO = [
    "fachada",
    "salón",
    "cocina",
    "dormitorio",
    "baño",
    "terraza/vistas",
    "zona/calle",
    "dron",
    "agente a cámara",
    "agente caminando",
    "firma/notaría",
    "llaves/entrega",
    "reunión con cliente",
    "oficina",
    "otros",
]

TIPOS_PLANO = ["general", "detalle", "movimiento"]

# Nombres de carpeta que no dicen nada del inmueble o la zona.
CARPETAS_GENERICAS = {
    "videos", "vídeos", "video", "vídeo", "fotos", "foto", "imagenes", "imágenes",
    "dcim", "100apple", "101apple", "camera", "camara", "cámara", "mi unidad",
    "my drive", "drive", "varios", "otros", "brutos", "raw", "material",
    "grabaciones", "clips", "b-roll", "broll", "recursos", "tomas", "descargas",
    "downloads", "nueva carpeta", "new folder", "sin titulo", "sin título",
    "inmuebles", "_revisar", "duplicados", "inservibles",
}

CAMPOS_CSV = [
    "id", "ruta", "tipo", "duracion", "ancho", "alto", "orientacion", "fps",
    "fecha", "audio", "tamano_mb", "brillo", "nitidez", "duplicado_de",
    "inservible", "motivos", "inmueble_sugerido", "tema", "inmueble",
    "calidad", "plano", "descripcion", "miniatura",
]


def salir(mensaje, codigo=1):
    print(mensaje, file=sys.stderr)
    sys.exit(codigo)


def buscar_programa(nombre):
    """Devuelve la ruta de ffmpeg/ffprobe o sale con un mensaje claro."""
    ruta = shutil.which(nombre)
    if not ruta:
        for extra in (Path.home() / ".local" / "bin", Path("/opt/homebrew/bin"), Path("/usr/local/bin")):
            candidato = extra / (nombre + (".exe" if os.name == "nt" else ""))
            if candidato.exists():
                ruta = str(candidato)
                break
    if not ruta:
        salir(
            f"No encuentro «{nombre}». Hace falta ffmpeg instalado.\n"
            "  Mac: descarga ffmpeg y ffprobe de evermeet.cx o ffmpeg.org y déjalos en ~/.local/bin\n"
            "  Windows: winget install Gyan.FFmpeg (y cierra y abre la terminal)"
        )
    return ruta


def ejecutar(args, binario=False, comprobar=True):
    """Ejecuta un programa con lista de argumentos (sin shell)."""
    r = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True)
    if comprobar and r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[-800:])
    return r.stdout if binario else r.stdout.decode("utf-8", "replace")


def ffprobe_json(ffprobe, archivo):
    salida = ejecutar([
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(archivo),
    ])
    return json.loads(salida or "{}")


def fps_a_numero(texto):
    try:
        a, b = str(texto).split("/")
        return round(float(a) / float(b), 3) if float(b) else 0.0
    except Exception:
        try:
            return float(texto)
        except Exception:
            return 0.0


def rotacion(stream):
    rot = 0
    try:
        rot = int(float(stream.get("tags", {}).get("rotate", 0)))
    except Exception:
        pass
    for sd in stream.get("side_data_list", []) or []:
        if "rotation" in sd:
            try:
                rot = int(float(sd["rotation"]))
            except Exception:
                pass
    return rot


def carpeta_auditoria(carpeta):
    return Path(carpeta) / CARPETA_AUDITORIA


def cargar_catalogo(carpeta, obligatorio=True):
    ruta = carpeta_auditoria(carpeta) / "catalogo.json"
    if not ruta.exists():
        if obligatorio:
            salir(f"No hay catálogo en {ruta}. Ejecuta antes: python auditar.py \"{carpeta}\"")
        return None
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def guardar_json(ruta, datos):
    ruta = Path(ruta)
    temporal = ruta.with_suffix(ruta.suffix + ".tmp")
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    os.replace(temporal, ruta)


def cargar_temas(carpeta):
    ruta = carpeta_auditoria(carpeta) / "temas.txt"
    if not ruta.exists():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("\n".join(TEMAS_POR_DEFECTO) + "\n", encoding="utf-8")
    temas = [t.strip() for t in ruta.read_text(encoding="utf-8").splitlines()]
    return [t for t in temas if t and not t.startswith("#")]


def guardar_catalogo(carpeta, catalogo):
    """Guarda catalogo.json, catalogo.csv y catalogo.html."""
    aud = carpeta_auditoria(carpeta)
    aud.mkdir(parents=True, exist_ok=True)
    guardar_json(aud / "catalogo.json", catalogo)
    # utf-8-sig para que Excel abra bien los acentos; ; como separador (Excel en español).
    with open(aud / "catalogo.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_CSV, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for t in catalogo.get("tomas", []):
            fila = dict(t)
            fila["motivos"] = ", ".join(t.get("motivos", []))
            fila["audio"] = "sí" if t.get("audio") else "no"
            fila["inservible"] = "sí" if t.get("inservible") else ""
            w.writerow(fila)
    from catalogo_html import escribir_html  # import tardío: evita ciclos
    escribir_html(aud / "catalogo.html", catalogo)


def nombre_seguro(texto):
    """Quita caracteres que no valen en nombres de carpeta (Windows incluido)."""
    malos = '<>:"/\\|?*'
    limpio = "".join("-" if c in malos else c for c in str(texto)).strip(" .")
    return limpio or "sin nombre"
