"""Funciones compartidas de video-premium: leer vídeo, curvas de movimiento y pegar capas."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

from PIL import Image

def avisar(m: str) -> None:
    print(m, flush=True)


def fallar(m: str) -> None:
    print(f"ERROR: {m}", file=sys.stderr, flush=True)
    sys.exit(1)


def programa(nombre: str) -> str:
    r = shutil.which(nombre)
    if not r:
        fallar(f"No encuentro «{nombre}». Instálalo (paso 1 de la skill) y vuelve a probar.")
    return r


def ejecutar(args: list) -> str:
    args = [str(x) for x in args]
    if args[0] in ("ffmpeg", "ffprobe"):
        nombre = args[0]
        args[0] = programa(nombre)
        if nombre == "ffmpeg":
            args[1:1] = ["-nostdin", "-y", "-v", "error"]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        fallar("Falló " + Path(args[0]).stem + ":\n" + "\n".join((r.stderr or "").strip().splitlines()[-12:]))
    return r.stdout


def info(video: Path) -> dict:
    d = json.loads(ejecutar(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", video]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        fallar(f"{video} no tiene imagen.")
    an, al = int(v["width"]), int(v["height"])
    giro = next((abs(int(float(s["rotation"]))) for s in v.get("side_data_list", []) if "rotation" in s), 0)
    if giro % 180 == 90:
        an, al = al, an
    return {"ancho": an, "alto": al, "fps": float(Fraction(v["r_frame_rate"])), "fotogramas": int(v["nb_read_packets"]),
            "duracion": float(d["format"]["duration"]), "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def abrir_fotogramas(video: Path, an: int, al: int, filtro: str = ""):
    """Va dando los fotogramas de un vídeo como imágenes, sin guardarlos en el disco."""
    orden = [programa("ffmpeg"), "-nostdin", "-v", "error", "-i", str(video)]
    if filtro:
        orden += ["-vf", filtro]
    p = subprocess.Popen(orden + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL)
    try:
        while True:
            crudo = p.stdout.read(an * al * 3)
            if len(crudo) < an * al * 3:
                break
            yield Image.frombytes("RGB", (an, al), crudo)
    finally:
        p.stdout.close()
        p.terminate()
        p.wait()


# ---------- Curvas de movimiento (nada va en línea recta) ----------
def limitar(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def frena(x: float) -> float:
    return 1 - (1 - limitar(x)) ** 4


def acelera(x: float) -> float:
    return limitar(x) ** 3


def tramo(claves: list, t: float) -> float:
    """Valor entre fotogramas clave [[segundo, valor], …] con suavizado."""
    if t <= claves[0][0]:
        return claves[0][1]
    for (a, x), (b, y) in zip(claves, claves[1:]):
        if t <= b:
            u = (t - a) / max(b - a, 1e-6)
            return x + (y - x) * (u * u * (3 - 2 * u))
    return claves[-1][1]


# ---------- Dibujo ----------
def pegar(lienzo: Image.Image, pieza: Image.Image, cx: float, cy: float, escala: float = 1.0, op: float = 1.0) -> None:
    """Pone una pieza centrada en (cx, cy), con escala y opacidad."""
    if op <= 0.01 or escala <= 0.01:
        return
    if abs(escala - 1) > 0.002:
        pieza = pieza.resize((max(1, int(pieza.width * escala)), max(1, int(pieza.height * escala))), Image.BILINEAR)
    m = pieza.getchannel("A")
    if op < 0.995:
        m = m.point(lambda v: int(v * op))
    lienzo.paste(pieza.convert("RGB"), (int(cx - pieza.width / 2), int(cy - pieza.height / 2)), m)
