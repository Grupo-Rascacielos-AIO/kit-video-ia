"""Mira qué programas de edición tiene este ordenador y dice cómo instalar los que faltan. No instala nada.

Uso:
    python equipo.py
"""
from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

WIN, MAC = os.name == "nt", platform.system() == "Darwin"
CASA = Path.home()
ENTORNO = CASA / ".claude" / "video-env"
PY = ENTORNO / ("Scripts/python.exe" if WIN else "bin/python")
PIP = f'"{PY}" -m pip install '


def version(orden: list) -> str:
    try:
        r = subprocess.run(orden, capture_output=True, text=True, errors="replace", timeout=40)
        m = re.search(r"\d+(\.\d+)+", (r.stdout or "") + (r.stderr or ""))
        return m.group(0) if r.returncode == 0 and m else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def programa(nombre: str, *args: str) -> str:
    ruta = shutil.which(nombre)
    return version([ruta, *(args or ("--version",))]) if ruta else ""


def pieza(modulo: str) -> str:
    if not PY.exists():
        return ""
    r = subprocess.run([str(PY), "-c", f"import importlib.util as u,sys;sys.exit(u.find_spec('{modulo}') is None)"], capture_output=True)
    return "lista" if r.returncode == 0 else ""


def como(mac: str, win: str, linux: str) -> str:
    return win if WIN else mac if MAC else linux


def main() -> None:
    node = programa("node")
    if node and int(node.split(".")[0]) < 20:
        node = ""
    crear_py = como("python3.12 -m venv ~/.claude/video-env", r"py -3.12 -m venv %USERPROFILE%\.claude\video-env", "python3.12 -m venv ~/.claude/video-env")
    lista = [
        ("ffmpeg", "corta y une los vídeos", programa("ffmpeg", "-version"), como("brew install ffmpeg", "winget install --id Gyan.FFmpeg -e", "sudo apt install ffmpeg"), True),
        ("Python del kit", "mueve los programas de las skills", version([str(PY), "--version"]) if PY.exists() else "",
         como("brew install python@3.12  y después  ", "winget install --id Python.Python.3.12 -e  y después  ", "") + crear_py, True),
        ("Whisper", "escucha y escribe lo que dices", pieza("faster_whisper"), PIP + "faster-whisper numpy pillow", True),
        ("Node 20 o más nuevo", "hace funcionar Remotion", node, como("brew install node", "winget install --id OpenJS.NodeJS.LTS -e", "https://nodejs.org"), True),
        ("Recorte de persona", "pone textos detrás de ti", pieza("onnxruntime"), PIP + "onnxruntime", False),
        ("yt-dlp", "abre vídeos públicos para estudiarlos", programa("yt-dlp") or pieza("yt_dlp"), PIP + "yt-dlp", False),
        ("Git", "guarda copias de tu trabajo", programa("git"), como("xcode-select --install", "winget install --id Git.Git -e", "sudo apt install git"), False),
    ]
    faltan = 0
    for nombre, para, v, orden, hace_falta in lista:
        faltan += not v and hace_falta
        print(f"{'OK   ' if v else 'FALTA' if hace_falta else 'EXTRA'} {nombre:22} {para}" + (f" ({v})" if v and v != "lista" else ""))
        if not v:
            print(f"      → {orden}")
    libre = shutil.disk_usage(CASA).free / 1e9
    print(f"{'OK   ' if libre > 15 else 'OJO  '} Espacio libre          {libre:.0f} GB" + ("" if libre > 15 else ". Para vídeo conviene tener 15 GB o más"))
    estilo = Path(os.environ.get("MI_ESTILO_VIDEO", CASA / ".claude" / "mi-estilo-video.json"))
    print(f"{'OK   ' if estilo.exists() else 'FALTA'} Tu estilo de vídeo" + ("" if estilo.exists() else "\n      → skill «mi-estilo», cinco minutos"))
    print("\nRemotion no sale en la lista: se instala solo dentro de cada montaje, con «npm install».")
    print("Todo listo para editar." if not faltan else f"Faltan {faltan} programas. EXTRA = solo si lo vas a usar.")
    sys.exit(1 if faltan else 0)


if __name__ == "__main__":
    main()
