"""Saca unos fotogramas de un vídeo para mirarlos (revisar subtítulos o copiar el estilo de un reel).

Uso:
    python fotogramas.py VIDEO [--n 4] [--carpeta RUTA] [--en 3.5 12 20]

  --n 4          cuántos fotogramas, repartidos a lo largo del vídeo (por defecto 4)
  --en 3.5 12    o en qué segundos exactos
Los guarda como JPG de 720 px de ancho en <carpeta>/fotogramas-<nombre>/ y dice la ruta de cada uno.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from comun import avisar, ejecutar, fallar, info_video


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--en", type=float, nargs="*")
    ap.add_argument("--carpeta")
    args = ap.parse_args()

    video = Path(args.video).expanduser().resolve()
    if not video.exists():
        fallar(f"No existe {video}")
    dur = info_video(video)["duracion"]
    base = Path(args.carpeta).expanduser().resolve() if args.carpeta else video.parent
    destino = base / f"fotogramas-{video.stem}"
    destino.mkdir(parents=True, exist_ok=True)
    momentos = args.en or [dur * (k + 0.5) / args.n for k in range(args.n)]
    for t in momentos:
        t = min(max(0.0, t), max(0.0, dur - 0.1))
        salida = destino / f"{video.stem}_{t:07.2f}s.jpg".replace(".", "_", 1)
        ejecutar(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                  "-vf", "scale=720:-2", "-q:v", "3", salida])
        avisar(str(salida))


if __name__ == "__main__":
    main()
