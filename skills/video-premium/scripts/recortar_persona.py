"""Separa a la persona del fondo, fotograma a fotograma, para poder meter textos y fotos DETRÁS de ella.

Uso:
    python recortar_persona.py VIDEO [--salida alfa] [--partes 3]

Deja en la carpeta una máscara PNG por fotograma (blanco = persona). Usa el modelo abierto IS-Net con onnxruntime, en
el propio ordenador: no se sube nada. La primera vez descarga el modelo (≈ 170 MB) a ~/.u2net/.
Va lento (de 1 a 2 s por fotograma): úsalo solo con los segundos que llevan efecto, no con el vídeo entero.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

from comun import abrir_fotogramas, avisar, fallar, info

MODELO = Path.home() / ".u2net" / "isnet-general-use.onnx"
URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"


def parte(video: Path, salida: Path, ini: int, fin: int) -> None:
    import onnxruntime as ort
    op = ort.SessionOptions()
    op.intra_op_num_threads = 3
    red = ort.InferenceSession(str(MODELO), op, providers=["CPUExecutionProvider"])
    entrada = red.get_inputs()[0].name
    d = info(video)
    for k, img in enumerate(abrir_fotogramas(video, d["ancho"], d["alto"])):
        if k >= fin:
            break
        destino = salida / f"{k:05d}.png"
        if k < ini or destino.exists():
            continue
        x = np.asarray(img.resize((1024, 1024), Image.BILINEAR), np.float32) / 255 - 0.5
        y = red.run(None, {entrada: x.transpose(2, 0, 1)[None]})[0][0, 0]
        y = (y - y.min()) / max(float(y.max() - y.min()), 1e-6)
        Image.fromarray((y * 255).astype("uint8")).resize(img.size, Image.BILINEAR).save(destino)


def main() -> None:
    ap = argparse.ArgumentParser(description="Máscara de la persona, fotograma a fotograma.")
    ap.add_argument("video")
    ap.add_argument("--salida", default="alfa")
    ap.add_argument("--partes", type=int, default=3, help="cuántos procesos a la vez (2-4)")
    ap.add_argument("--rango", nargs=2, type=int, help=argparse.SUPPRESS)
    a = ap.parse_args()
    video = Path(a.video).expanduser().resolve()
    salida = Path(a.salida).expanduser()
    salida = salida if salida.is_absolute() else video.parent / salida
    salida.mkdir(parents=True, exist_ok=True)
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        fallar(f"Falta onnxruntime. Instálalo con:  {sys.executable} -m pip install onnxruntime")
    if a.rango:
        parte(video, salida, *a.rango)
        return
    if not MODELO.exists():
        avisar("Descargando el modelo de recorte (≈ 170 MB, una sola vez)…")
        MODELO.parent.mkdir(parents=True, exist_ok=True)
        tmp = MODELO.with_suffix(".parcial")
        urllib.request.urlretrieve(URL, tmp)
        tmp.replace(MODELO)
    total = info(video)["fotogramas"]
    n = max(1, min(4, a.partes))
    paso = -(-total // n)
    t = time.time()
    avisar(f"Recortando {total} fotogramas en {n} procesos (calcula {total * 1.6 / n / 60:.0f}-{total * 3 / n / 60:.0f} min)…")
    hijos = [subprocess.Popen([sys.executable, __file__, str(video), "--salida", str(salida), "--rango", str(i),
                               str(min(total, i + paso))]) for i in range(0, total, paso)]
    if any(h.wait() for h in hijos):
        fallar("Alguna parte del recorte ha fallado: vuelve a lanzarlo, sigue por donde iba.")
    avisar(f"Listo: {salida} · {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
