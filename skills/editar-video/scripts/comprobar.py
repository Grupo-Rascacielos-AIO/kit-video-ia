"""Comprueba que están las herramientas y, si le pasas vídeos, que imagen y sonido duran lo mismo.

Uso:
    python comprobar.py                 ¿está todo instalado?
    python comprobar.py VIDEO [VIDEO…]  duración de la imagen y del sonido de cada vídeo
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path


def herramientas() -> bool:
    bien = True
    print(f"Python {sys.version.split()[0]} ({sys.executable})")
    for nombre in ("ffmpeg", "ffprobe"):
        ruta = shutil.which(nombre)
        print(f"{'OK ' if ruta else 'FALTA'} {nombre} {ruta or ''}")
        bien &= bool(ruta)
    for modulo, para in (("numpy", "medir el volumen"), ("faster_whisper", "pasar la voz a texto"), ("PIL", "dibujar los textos")):
        try:
            __import__(modulo)
            print(f"OK    {modulo} ({para})")
        except ImportError:
            print(f"FALTA {modulo} ({para})")
            bien = False
    import estilo as tu
    print(f"{'OK   ' if tu.RUTA.exists() else 'FALTA'} tu estilo de vídeo: {tu.RUTA}")
    bien &= tu.RUTA.exists()
    return bien


def main() -> None:
    if len(sys.argv) == 1:
        sys.exit(0 if herramientas() else 1)
    from comun import duraciones, info_video
    for v in sys.argv[1:]:
        ruta = Path(v).expanduser()
        info = info_video(ruta)
        dv, da = duraciones(ruta)
        dif = abs(dv - da) * 1000
        estado = "OK" if dif <= 100 else "REVISAR"
        print(f"{estado} {ruta.name}: {info['ancho']}x{info['alto']} {float(info['fps']):.2f} fps · "
              f"imagen {dv:.3f} s · sonido {da:.3f} s · diferencia {dif:.0f} ms")


if __name__ == "__main__":
    main()
