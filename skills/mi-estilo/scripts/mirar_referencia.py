"""Mira un vídeo que te gusta: saca una hoja con fotogramas y mide su ritmo de cortes.

Uso:
    python mirar_referencia.py REFERENCIA.mp4 [--n 12] [--salida hoja.jpg]

Solo necesita ffmpeg. No copia el vídeo ni lo sube: sirve para que Claude vea la composición y el ritmo.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def correr(args: list) -> subprocess.CompletedProcess:
    if not shutil.which(args[0]):
        sys.exit(f"ERROR: no encuentro «{args[0]}». Instala ffmpeg y vuelve a probar.")
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit("ERROR: no puedo leer ese vídeo.\n" + r.stderr[-600:])
    return r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--salida")
    a = ap.parse_args()
    v = Path(a.video).expanduser().resolve()
    if not v.exists():
        sys.exit(f"ERROR: no existe {v}")
    d = json.loads(correr(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", v]).stdout)
    dura = float(d["format"]["duration"])
    imagen = next(s for s in d["streams"] if s["codec_type"] == "video")
    n = max(4, min(24, a.n))
    hoja = Path(a.salida).expanduser().resolve() if a.salida else v.with_name(v.stem + "-hoja.jpg")
    col = 6 if imagen["height"] > imagen["width"] else 4
    correr(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", v, "-vf",
            f"fps={n / dura:.5f},scale=300:-2,tile={col}x{-(-n // col)}:padding=6", "-frames:v", "1", "-q:v", "3", hoja])
    r = correr(["ffmpeg", "-nostdin", "-i", v, "-vf", "scale=320:-2,select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"])
    cortes = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    media = dura / (len(cortes) + 1)
    ritmo = "tranquilo" if media > 4 else "rapido" if media < 1.6 else "medio"
    print(f"Hoja de fotogramas: {hoja}")
    print(f"Dura {dura:.1f} s · {len(cortes)} cortes · un plano cada {media:.1f} s · ritmo parecido a «{ritmo}»")
    if cortes:
        print("Cortes en: " + " ".join(f"{c:.1f}" for c in cortes[:40]))


if __name__ == "__main__":
    main()
