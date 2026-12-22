#!/usr/bin/env python3
"""Mide tus imágenes, dice si encajan en el formato y pinta la zona segura encima.

Uso:
    python3 comprobar_formato.py historia.png feed.jpg horizontal.png
    python3 comprobar_formato.py foto.png --formato feed
    python3 comprobar_formato.py foto.png --salida revision.html

Lee PNG, JPG y WebP. No instala nada, no cambia tus imágenes y no envía nada a internet.
Crea una página (revision-formatos.html) para abrir con doble clic.
"""
import argparse
import base64
import html
import struct
import sys
from pathlib import Path

# Márgenes en tanto por uno: arriba, abajo, cada lado.
FORMATOS = {
    "historia": {"nombre": "Historia y reel (9:16)", "buena": (1440, 2560), "minima": 1080, "margen": (0.14, 0.35, 0.06)},
    "feed": {"nombre": "Feed vertical (4:5)", "buena": (1440, 1800), "minima": 1080, "margen": (0.10, 0.10, 0.06)},
    "horizontal": {"nombre": "Horizontal (16:9)", "buena": (2560, 1440), "minima": 1920, "margen": (0.08, 0.08, 0.06)},
}
TOLERANCIA = 0.01   # diferencia de proporción que se da por buena
PESO_MAX = 30 * 1024 * 1024


def giro_exif(app1: bytes) -> int:
    """Orientación guardada por el móvil (1 a 8). 1 si no hay."""
    if not app1.startswith(b"Exif\x00\x00"):
        return 1
    t = app1[6:]
    orden = {b"II": "<", b"MM": ">"}.get(t[:2])
    if not orden or len(t) < 8:
        return 1
    try:
        ini = struct.unpack(orden + "I", t[4:8])[0]
        for i in range(struct.unpack(orden + "H", t[ini:ini + 2])[0]):
            p = ini + 2 + i * 12
            if struct.unpack(orden + "H", t[p:p + 2])[0] == 0x0112:
                return struct.unpack(orden + "H", t[p + 8:p + 10])[0]
    except struct.error:
        pass
    return 1


def medir(d: bytes):
    """Devuelve (tipo, ancho, alto) tal y como se ve la imagen."""
    if d[:8] == b"\x89PNG\r\n\x1a\n" and len(d) >= 24:
        return ("image/png", *struct.unpack(">II", d[16:24]))
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP" and len(d) >= 30:
        clase = d[12:16]
        if clase == b"VP8X":
            return "image/webp", int.from_bytes(d[24:27], "little") + 1, int.from_bytes(d[27:30], "little") + 1
        if clase == b"VP8L":
            n = int.from_bytes(d[21:25], "little")
            return "image/webp", (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
        if clase == b"VP8 ":
            an, al = struct.unpack("<HH", d[26:30])
            return "image/webp", an & 0x3FFF, al & 0x3FFF
    if d[:2] == b"\xff\xd8":
        i, giro = 2, 1
        while i + 9 < len(d):
            if d[i] != 0xFF:
                i += 1
                continue
            m = d[i + 1]
            if m == 0xFF:
                i += 1
                continue
            if m == 0x01 or 0xD0 <= m <= 0xD9:
                i += 2
                continue
            largo = struct.unpack(">H", d[i + 2:i + 4])[0]
            if m == 0xE1:
                g = giro_exif(d[i + 4:i + 2 + largo])
                giro = g if g != 1 else giro
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                al, an = struct.unpack(">HH", d[i + 5:i + 9])
                return ("image/jpeg", al, an) if giro in (5, 6, 7, 8) else ("image/jpeg", an, al)
            i += 2 + largo
    return None


def revisar(an: int, al: int, peso: int, pedido=None):
    """Devuelve (clave del formato, encaja, lista de mensajes)."""
    prop = an / al

    def lejos(k):
        a, b = FORMATOS[k]["buena"]
        return abs(prop / (a / b) - 1)

    clave = pedido or min(FORMATOS, key=lejos)
    f = FORMATOS[clave]
    a, b = f["buena"]
    msj, bien = [], True
    if lejos(clave) > TOLERANCIA:
        bien = False
        if prop > a / b:
            falta = f"es demasiado ancha: para {al} de alto le tocan {round(al * a / b)} de ancho"
        else:
            falta = f"es demasiado alta: para {an} de ancho le tocan {round(an * b / a)} de alto"
        msj.append(f"No encaja en {f['nombre']}: {falta}. Vuelve a colocar la escena, no la recortes.")
    if an < f["minima"]:
        bien = False
        msj.append(f"Es pequeña: tiene {an} de ancho y el mínimo es {f['minima']}. Pídela a más calidad.")
    elif an < a:
        msj.append(f"Vale, pero se verá mejor a {a} × {b}.")
    if peso > PESO_MAX:
        bien = False
        msj.append("Pesa más de 30 MB. Guárdala en JPG.")
    return clave, bien, msj


def tarjeta(ruta: Path, tipo, an, al, clave, bien, msj, datos) -> str:
    f = FORMATOS[clave]
    ar, ab, la = (x * 100 for x in f["margen"])
    src = f"data:{tipo};base64,{base64.b64encode(datos).decode()}"
    nombre = html.escape(ruta.name)
    notas = "".join(f"<li>{html.escape(m)}</li>" for m in msj)
    return f"""<section>
<h2>{nombre}</h2>
<p class="{'si' if bien else 'no'}">{'Encaja' if bien else 'No encaja'} · {html.escape(f['nombre'])} · {an} × {al}</p>
<ul>{notas}</ul>
<div class="par">
<figure><div class="img"><img src="{src}" alt="{nombre}">
<i style="top:0;left:0;right:0;height:{ar}%"></i><i style="bottom:0;left:0;right:0;height:{ab}%"></i>
<i style="top:{ar}%;bottom:{ab}%;left:0;width:{la}%"></i><i style="top:{ar}%;bottom:{ab}%;right:0;width:{la}%"></i>
<b style="top:{ar}%;bottom:{ab}%;left:{la}%;right:{la}%"></b></div>
<figcaption>En rojo, nada importante</figcaption></figure>
<figure><img class="mini" src="{src}" alt="{nombre} en pequeño"><figcaption>¿Se lee aquí?</figcaption></figure>
</div></section>"""


PAGINA = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Revisión de formatos</title><style>
body{font:16px/1.5 system-ui,sans-serif;margin:32px;background:#f4f4f1;color:#1c1c1a}
main{display:flex;flex-wrap:wrap;gap:40px;align-items:flex-start}section{max-width:480px}
h1{font-size:24px}h2{font-size:17px;margin:0;overflow-wrap:anywhere}p{margin:4px 0}ul{margin:4px 0 12px;padding-left:18px}
.si{color:#17653a;font-weight:600}.no{color:#a3231c;font-weight:600}.par{display:flex;gap:20px;align-items:flex-end}
figure{margin:0}figcaption{font-size:13px;margin-top:6px}.img{position:relative;width:320px}.img img{display:block;width:100%}
.img i{position:absolute;background:rgba(214,40,30,.45)}.img b{position:absolute;outline:2px dashed #fff;box-shadow:0 0 0 1px #0008}
.mini{width:90px;display:block}</style><h1>Revisión de formatos</h1>
<p>La cara, el titular y el logo van dentro de la línea de puntos.</p><main>AQUI_VAN</main></html>"""


def main() -> int:
    p = argparse.ArgumentParser(description="Mide tus imágenes y pinta la zona segura encima.")
    p.add_argument("imagenes", nargs="+", type=Path)
    p.add_argument("--formato", choices=FORMATOS, help="si no lo pones, elige el más parecido")
    p.add_argument("--salida", type=Path, help="página que crea (por defecto, junto a la primera imagen)")
    a = p.parse_args()
    salida = a.salida or a.imagenes[0].parent / "revision-formatos.html"
    if salida.suffix.lower() not in (".html", ".htm"):
        print("ERROR: el archivo de --salida tiene que acabar en .html", file=sys.stderr)
        return 2
    trozos, todo_bien = [], True
    for ruta in a.imagenes:
        if not ruta.is_file():
            print(f"✗ {ruta}: no encuentro el archivo")
            todo_bien = False
            continue
        datos = ruta.read_bytes()
        m = medir(datos)
        if not m or not m[1] or not m[2]:
            print(f"✗ {ruta.name}: no la puedo leer. Guárdala en PNG o JPG")
            todo_bien = False
            continue
        tipo, an, al = m
        clave, bien, msj = revisar(an, al, len(datos), a.formato)
        todo_bien &= bien
        print(f"{'✓' if bien else '✗'} {ruta.name}: {an} × {al} · {FORMATOS[clave]['nombre']}")
        for x in msj:
            print(f"    {x}")
        ar, ab, la = FORMATOS[clave]["margen"]
        print(f"    Lo importante, entre {round(al * ar)} y {round(al * (1 - ab))} de alto, y entre {round(an * la)} y {round(an * (1 - la))} de ancho")
        trozos.append(tarjeta(ruta, tipo, an, al, clave, bien, msj, datos))
    if trozos:
        salida.write_text(PAGINA.replace("AQUI_VAN", "\n".join(trozos)), encoding="utf-8")
        print(f"\nÁbrela para ver la zona segura: {salida}")
    return 0 if todo_bien else 1


if __name__ == "__main__":
    sys.exit(main())
