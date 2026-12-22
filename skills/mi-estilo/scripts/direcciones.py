"""Enseña 2 o 3 estilos uno al lado del otro, dibujados igual que saldrán en tus vídeos.

Uso:
    python direcciones.py direccion-1.json direccion-2.json direccion-3.json [--foto MI-FOTOGRAMA.jpg]
                          [--titular "Este piso tiene truco"] [--frase "tres cosas que miro antes de vender"]
                          [--salida direcciones.png]

--foto: un fotograma tuyo (mejor) o la foto de una casa. Sin foto, usa un fondo neutro.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import estilo as tu


def sello(img, d, e: dict, an: int, al: int) -> None:
    c, s = {k: tu.rgb(v) for k, v in e["colores"].items()}, e["sello"]
    if s["tipo"] == "marco":
        d.rectangle((26, 26, an - 27, al - 27), outline=c["acento"] + (255,), width=5)
    elif s["tipo"] == "esquina":
        d.polygon([(0, 0), (150, 0), (0, 150)], fill=c["acento"] + (255,))
    elif s["tipo"] == "progreso":
        d.rectangle((0, 0, int(an * .62), 12), fill=c["acento"] + (255,))
    elif s["tipo"] == "punto":
        d.ellipse((an - 100, 60, an - 60, 100), fill=c["acento"] + (255,))
    elif s["tipo"] == "firma":
        f = tu.letra(e, "titulos", 34)
        d.text((an - 50, 56), s.get("texto") or e.get("nombre") or "Tu firma", font=f, fill=tu.claro(e) + (255,), anchor="ra")


def main() -> None:
    from PIL import Image, ImageDraw, ImageOps
    ap = argparse.ArgumentParser()
    ap.add_argument("estilos", nargs="+")
    ap.add_argument("--foto")
    ap.add_argument("--titular", default="Este piso tiene truco")
    ap.add_argument("--frase", default="tres cosas que miro antes")
    ap.add_argument("--salida", default="direcciones.png")
    a = ap.parse_args()
    an, al, hueco = 720, 1280, 50
    hoja = Image.new("RGB", ((an + hueco) * len(a.estilos) + hueco, al + 250), (238, 238, 236))
    for n, ruta in enumerate(a.estilos):
        e = tu.cargar(ruta)
        t = e["textos"]
        if a.foto:
            img = ImageOps.fit(ImageOps.exif_transpose(Image.open(a.foto)).convert("RGB"), (an, al)).convert("RGBA")
        else:
            img = Image.linear_gradient("L").resize((an, al)).point(lambda v: 90 + v // 3).convert("RGBA")
        d = ImageDraw.Draw(img)
        izq = t["alineacion"] == "izquierda"
        y_t = {"editorial": .12, "rotunda": .09, "lineas": .13, "a-mano": .13}[e["familia"]]
        caja_t = {"editorial": "ninguna", "rotunda": "solida", "lineas": "linea", "a-mano": "papel"}[e["familia"]]
        tam_t = an * {"editorial": .105, "rotunda": .135, "lineas": .075, "a-mano": .105}[e["familia"]]
        r = tu.rotulo(e, a.titular.split(), tam_t, an * .82, None, "titulos", caja_t, "izquierda" if e["familia"] in ("editorial", "rotunda") else "centro")
        x = int(an * .07 - tam_t * .45) if e["familia"] in ("editorial", "rotunda") else (an - r.width) // 2
        img.alpha_composite(r, (max(0, x), int(al * y_t)))
        tam = an * {"pequeno": 5.2, "medio": 6.4, "grande": 8.6}[t["tamano"]] / 100
        palabras = a.frase.split()[:max(2, int(t.get("palabras") or 4))]
        r = tu.rotulo(e, palabras, tam, an * .8, min(1, len(palabras) - 1))
        y = {"arriba": .40, "centro": .52, "abajo": .69}[t["posicion"]] * al
        img.alpha_composite(r, (max(0, int(an * .08 - tam * .45)) if izq else max(0, (an - r.width) // 2), int(y - r.height / 2)))
        sello(img, d, e, an, al)
        x0 = hueco + n * (an + hueco)
        hoja.paste(img.convert("RGB"), (x0, hueco))
        dh = ImageDraw.Draw(hoja)
        dh.text((x0, al + hueco + 22), f"{n + 1}. {e.get('nombre') or e['familia']}", font=tu.letra(e, "titulos", 46), fill=(25, 25, 25))
        for k, c in enumerate(("fondo", "texto", "acento", "segundo")):
            dh.rectangle((x0 + k * 92, al + hueco + 100, x0 + k * 92 + 80, al + hueco + 150), fill=e["colores"][c], outline=(150, 150, 150))
        dh.text((x0 + 385, al + hueco + 108), f"ritmo {e['ritmo']} · {e['transicion']}", font=tu.letra(e, "texto", 26), fill=(70, 70, 70))
    hoja.save(a.salida)
    print(f"Direcciones: {Path(a.salida).resolve()}")


if __name__ == "__main__":
    main()
