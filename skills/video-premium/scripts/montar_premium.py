"""Monta un vídeo con gráficos dibujados con TU estilo, a partir de un plan.json.

Uso:
    python montar_premium.py plan.json                    # vídeo entero
    python montar_premium.py plan.json --fotos 0.5 1.8    # solo esos segundos, como imágenes, para mirarlos antes

Las capas, de atrás adelante:   vídeo → lo que va DETRÁS → la persona recortada → lo que va DELANTE → tu sello
Colores, letras, ritmo, transición y sello salen de mi-estilo-video.json. La misma línea del plan se dibuja de forma
distinta en cada familia (editorial, rotunda, lineas, a-mano). La lista de efectos está en referencias/efectos.md.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

import estilo as tu
import sonidos
from comun import abrir_fotogramas, acelera, avisar, fallar, frena, info, limitar, pegar, programa, tramo


class Escena:
    def __init__(self, plan: dict, carpeta: Path):
        self.plan, self.carpeta = plan, carpeta
        self.e = tu.cargar(self.ruta(plan["estilo"]) if plan.get("estilo") else None)
        self.fam, self.mov = self.e["familia"], tu.movimiento(self.e)
        self.R = tu.factor_ritmo(self.e)
        self.video = self.ruta(plan["video"])
        d = info(self.video)
        self.an, self.al, self.fps, self.n = d["ancho"], d["alto"], d["fps"], d["fotogramas"]
        self.dura = self.n / self.fps
        self.audio = self.video if d["audio"] else None
        self.alfa = self.ruta(plan["alfa"]) if plan.get("alfa") else None
        self.u = min(self.an, self.al) / 1080
        self.c = {k: tu.rgb(v) for k, v in self.e["colores"].items()}
        self.claro, self.oscuro = tu.claro(self.e), tu.oscuro(self.e)
        self.piezas: dict = {}

    def ruta(self, r: str) -> Path:
        p = Path(r).expanduser()
        return p if p.is_absolute() else self.carpeta / p

    def pieza(self, clave, crear):
        if clave not in self.piezas:
            self.piezas[clave] = crear()
        return self.piezas[clave]

    def rotulo(self, texto: str, tam: float, ancho: float, cual="titulos", caja="ninguna", al="izquierda", avance=1.0, semilla=0):
        avance = round(avance, 1)
        return self.pieza((texto, int(tam), int(ancho), cual, caja, al, avance, semilla), lambda: tu.rotulo(
            self.e, texto.split(), tam, ancho, None, cual, caja, al, avance, semilla))


def entrada(s: Escena, e: dict, t: float) -> tuple:
    """(cuánto ha entrado, cuánto ha salido), de 0 a 1, según tu familia de movimiento y tu ritmo."""
    dentro = {"editorial": .6, "rotunda": .12, "lineas": .55, "a-mano": .3}[s.mov] * s.R
    fuera = {"editorial": .4, "rotunda": .04, "lineas": .3, "a-mano": .12}[s.mov] * s.R
    dura = max(.2, e["f"] - e["i"])                                    # en un efecto corto, que dé tiempo a leerlo
    dentro, fuera = min(dentro, dura * .28), min(fuera, dura * .16)
    return limitar((t - e["i"]) / dentro), limitar((t - (e["f"] - fuera)) / fuera)


def poner(s: Escena, l, g, x: float, y: float, a: float, b: float, lado: int = -1) -> None:
    """Pega una pieza por su esquina de arriba a la izquierda, entrando como entra tu familia."""
    cx, cy, u = x + g.width / 2, y + g.height / 2, s.u
    if s.mov == "editorial":                                           # sube despacio y se funde
        pegar(l, g, cx, cy + (1 - frena(a)) * 46 * u, 1, a * (1 - b))
    elif s.mov == "rotunda":                                           # entra de golpe por un lado y se va en seco
        pegar(l, g, cx + lado * (1 - a) * s.an * .5, cy, 1, 1 if a > 0 and b < .5 else 0)
    elif s.mov == "lineas":                                            # se destapa de izquierda a derecha, sin moverse
        w = int(g.width * frena(a))
        if w > 2:
            pegar(l, g.crop((0, 0, w, g.height)), x + w / 2, cy, 1, 1 - b)
    else:                                                              # a mano: se posa como un papel, un poco grande al principio
        pegar(l, g, cx, cy, 1 + .16 * (1 - frena(a)), min(1, a * 3) * (1 - b))


def a_mano(d: ImageDraw.ImageDraw, pts: list, color: tuple, grosor: float, t: float, semilla: int, avance: float = 1.0) -> None:
    """Una línea que tiembla un poco, como hecha con rotulador (cambia 8 veces por segundo)."""
    r = random.Random(int(t * 8) * 31 + semilla)
    n = max(2, int(len(pts) * limitar(avance)))
    p = [(x + r.uniform(-1, 1) * grosor * .35, y + r.uniform(-1, 1) * grosor * .35) for x, y in pts[:n]]
    d.line(p, fill=color + (255,), width=max(2, int(grosor)), joint="curve")


def capa_nueva(s: Escena):
    c = Image.new("RGBA", (s.an, s.al), (0, 0, 0, 0))
    return c, ImageDraw.Draw(c)


def velo(s: Escena, l, y: float, alto: float, op: float) -> None:
    """Sombra suave detrás de un texto sin caja, para que se lea sobre cualquier fondo."""
    def crear():
        h = int(alto + s.al * .16)
        m = Image.new("L", (1, h))
        m.putdata([int(165 * math.sin(math.pi * (k + .5) / h) ** .8) for k in range(h)])
        return m.resize((s.an, h))
    m = s.pieza(("velo", int(alto)), crear)
    l.paste(s.oscuro, (0, int(y + alto / 2 - m.height / 2)), m.point(lambda v: int(v * limitar(op))))


def recorte(s: Escena, ruta: str, an: int, al: int):
    return s.pieza(("foto", ruta, an, al), lambda: ImageOps.fit(ImageOps.exif_transpose(Image.open(s.ruta(ruta))).convert("RGB"), (an, al), Image.LANCZOS))


# ------------------------------------------------------------------ efectos
def titular(s: Escena, l, e: dict, t: float) -> None:
    a, b = entrada(s, e, t)
    u, m = s.u, .08 * s.an
    antes = e.get("pequeno", "")
    if s.fam == "editorial":                                           # columna a la izquierda con una raya fina encima
        g = s.rotulo(e["texto"], e.get("tam", 104) * u, s.an * .74)
        y = e.get("y", .60) * s.al
        velo(s, l, y, g.height, a * (1 - b))
        c, d = capa_nueva(s)
        d.rectangle((m, y, m + s.an * .30 * frena(a), y + 4 * u), fill=s.c["acento"] + (int(255 * (1 - b)),))
        l.paste(c, (0, 0), c)
        if antes:
            p = s.rotulo(antes, 40 * u, s.an * .7, "texto")
            poner(s, l, p, m - 18 * u, y + 2 * u, a, b)
            y += p.height * .55
        poner(s, l, g, m - g.info.get("m", 0) - 46 * u * e.get("tam", 104) / 104, y - 8 * u, a, b)
    elif s.fam == "rotunda":                                           # bloque macizo de lado a lado, línea a línea
        tam, y = e.get("tam", 190) * u, e.get("y", .10) * s.al
        f = tu.letra(s.e, "titulos", tam)
        ps = [tu.en_mayusculas(s.e, p) for p in e["texto"].split()]
        for k, li in enumerate(tu.partir(f, ps, s.an * .84)):
            txt, q = " ".join(ps[j] for j in li), limitar((t - e["i"] - k * .09 * s.R) / (.12 * s.R))
            base = s.c["acento"] if k % 2 else s.c["fondo"]

            def bloque():
                fz = f
                while fz.getlength(txt) > s.an * .86:
                    fz = tu.letra(s.e, "titulos", fz.size - 6)
                h = int(fz.size * 1.12)
                g = Image.new("RGBA", (int(fz.getlength(txt) + m + tam * .22), h), base + (255,))
                ImageDraw.Draw(g).text((m, h / 2), txt, font=fz, fill=tu.encima(s.e, base) + (255,), anchor="lm")
                return g
            g = s.pieza(("bloque", txt, int(tam), k), bloque)
            if q > 0:
                poner(s, l, g, 0, y, q, b)
            y += g.height
        if antes:
            p = s.rotulo(antes, 50 * u, s.an * .8, "texto", "solida")
            poner(s, l, p, m - 24 * u, y - 4 * u, a, b)
    elif s.fam == "lineas":                                            # centrado y pequeño, dentro de cuatro esquinas que se dibujan
        g = s.rotulo(e["texto"], e.get("tam", 88) * u, s.an * .70, al="centro")
        cy = e.get("y", .20) * s.al
        w, h, q = g.width / 2 + 26 * u, g.height / 2 + (44 if antes else 10) * u, frena(a) * 70 * u
        velo(s, l, cy - h, 2 * h, a * (1 - b))
        c, d = capa_nueva(s)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, y0 = s.an / 2 + sx * w, cy + sy * h
                d.line([(x0 - sx * q, y0), (x0, y0), (x0, y0 - sy * q)], fill=s.c["acento"] + (int(255 * (1 - b)),), width=max(2, int(3 * u)))
        l.paste(c, (0, 0), c)
        poner(s, l, g, (s.an - g.width) / 2, cy - g.height / 2 + (18 * u if antes else 0), a, b)
        if antes:
            p = s.rotulo(antes, 34 * u, s.an * .7, "texto", al="centro")
            poner(s, l, p, (s.an - p.width) / 2, cy - h + 2 * u, a, b)
    else:                                                              # a mano: tira de papel torcida y subrayado con rotulador
        g = s.rotulo(e["texto"], e.get("tam", 122) * u, s.an * .84, caja="papel", al="centro", semilla=1)
        x, y = (s.an - g.width) / 2, e.get("y", .13) * s.al
        poner(s, l, g, x, y, a, b)
        av = limitar((t - e["i"] - .25 * s.R) / (.5 * s.R))
        if av > 0 and b < .5:
            c, d = capa_nueva(s)
            yy = y + g.height - 34 * u
            a_mano(d, [(s.an * (.24 + .52 * k / 30), yy + math.sin(k * .7) * 7 * u - k * .7 * u) for k in range(31)], s.c["acento"], 11 * u, t, 3, av)
            l.paste(c, (0, 0), c)
        if antes:
            p = s.rotulo(antes, 54 * u, s.an * .7, "texto", "ninguna", "centro")
            poner(s, l, p, (s.an - p.width) / 2, y - p.height * .7, a, b)


def dato(s: Escena, l, e: dict, t: float) -> None:
    a, b = entrada(s, e, t)
    u, corre = s.u, e.get("corre", .9 * s.R)
    q = limitar((t - e["i"]) / corre)
    v = e.get("de", 0) + (e["a"] - e.get("de", 0)) * (frena(q) if s.fam != "rotunda" else math.floor(q * 8) / 8)
    dec = e.get("decimales", 0)
    if s.fam in ("editorial", "a-mano"):
        v = e["a"]                                                     # aquí el número no corre: aparece ya hecho
    txt = e.get("antes", "") + f"{v:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".") + e.get("despues", "")
    pie = e.get("pie", "")
    if s.fam == "editorial":                                           # cifra a la izquierda, explicación a la derecha de una raya
        y, x = e.get("y", .13) * s.al, .08 * s.an
        g = s.rotulo(txt, 190 * u, s.an * .6)
        velo(s, l, y, 200 * u, a * (1 - b))
        poner(s, l, g, x - 85 * u, y - 60 * u, a, b)
        x2 = x + g.width - 150 * u
        c, d = capa_nueva(s)
        d.rectangle((x2, y + 18 * u, x2 + 4 * u, y + 18 * u + 170 * u * frena(a)), fill=s.c["acento"] + (int(255 * (1 - b)),))
        l.paste(c, (0, 0), c)
        if pie:
            p = s.rotulo(pie, 46 * u, max(180 * u, s.an * .9 - x2), "texto")
            poner(s, l, p, x2 + 10 * u, y + 100 * u - p.height / 2, a, b)
    elif s.fam == "rotunda":                                           # franja maciza de lado a lado
        h, y = int(330 * u), e.get("y", .62) * s.al
        c = Image.new("RGBA", (s.an, h), s.c["acento"] + (255,))
        d, tinta = ImageDraw.Draw(c), tu.encima(s.e, s.c["acento"]) + (255,)
        f = tu.letra(s.e, "titulos", 330 * u)
        while f.getlength(txt) > s.an * (.52 if pie else .84):
            f = tu.letra(s.e, "titulos", f.size * .94)
        d.text((.08 * s.an, h / 2), txt, font=f, fill=tinta, anchor="lm")
        if pie:
            fp = tu.letra(s.e, "texto", 54 * u)
            ps = [tu.en_mayusculas(s.e, p) for p in pie.split()]
            x = .08 * s.an + f.getlength(txt) + 40 * u
            li = tu.partir(fp, ps, s.an * .9 - x)
            for k, r in enumerate(li):
                d.text((x, h / 2 + (k - (len(li) - 1) / 2) * 62 * u), " ".join(ps[j] for j in r), font=fp, fill=tinta, anchor="lm")
        poner(s, l, c, 0, y, a, b, 1)
    elif s.fam == "lineas":                                            # número dentro de un arco que se completa
        r, cx, cy = 165 * u, e.get("x", .76) * s.an, e.get("y", .30) * s.al
        c, d = capa_nueva(s)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=s.oscuro + (int(200 * a * (1 - b)),))
        d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * frena(q), fill=s.c["acento"] + (int(255 * (1 - b)),), width=max(3, int(5 * u)))
        l.paste(c, (0, 0), c)
        g = s.rotulo(txt, 92 * u, 2 * r)
        pegar(l, g, cx, cy - (18 * u if pie else 0), 1, a * (1 - b))
        if pie:
            p = s.rotulo(pie, 36 * u, 1.6 * r, "texto", al="centro")
            pegar(l, p, cx, cy + 66 * u, 1, a * (1 - b))
    else:                                                              # número con un círculo de rotulador alrededor
        cx, cy = e.get("x", .5) * s.an, e.get("y", .64) * s.al
        g = s.rotulo(txt, 230 * u, s.an * .8, al="centro")
        poner(s, l, g, cx - g.width / 2, cy - g.height / 2, a, b)
        c, d = capa_nueva(s)
        rx, ry = g.width * .5 - 40 * u, g.height * .46 - 22 * u
        if b < .5:
            a_mano(d, [(cx + rx * (1 + k * .0016) * math.cos(-2.2 + k * .118), cy + ry * (1 + k * .0022) * math.sin(-2.2 + k * .118)) for k in range(60)], s.c["acento"], 12 * u, t, 9, q)
            l.paste(c, (0, 0), c)
        if pie:
            p = s.rotulo(pie, 62 * u, s.an * .8, "texto", "papel", "centro", semilla=2)
            poner(s, l, p, cx - p.width / 2, cy + ry + 6 * u, limitar((t - e["i"] - .3 * s.R) / .25), b)


def fotos(s: Escena, l, e: dict, t: float) -> None:
    lista = [f if isinstance(f, dict) else {"foto": f} for f in e["fotos"]]
    turno, u = (e["f"] - e["i"]) / len(lista), s.u
    if s.fam in ("editorial", "rotunda", "lineas"):                    # de una en una
        k = min(len(lista) - 1, int((t - e["i"]) / turno))
        f, ini = lista[k], e["i"] + k * turno
        a, b = entrada(s, {"i": ini, "f": ini + turno}, t)
        rotulo = f.get("texto", "")
        if s.fam == "editorial":                                       # ventana lateral con aire y pie de foto
            an, al = int(.50 * s.an), int(.34 * s.al)
            g = recorte(s, f["foto"], int(an * 1.08), int(al * 1.08))
            v = (t - ini) / turno
            g = g.crop((int(an * .08 * v), int(al * .04), int(an * .08 * v) + an, int(al * .04) + al)).convert("RGBA")
            x, y = s.an * .92 - an, e.get("y", .12) * s.al
            poner(s, l, g, x, y, a, b)
            if rotulo:
                poner(s, l, s.rotulo(rotulo, 38 * u, an, "texto"), x - 20 * u, y + al - 4 * u, a, b)
        elif s.fam == "rotunda":                                       # media pantalla, a sangre
            al = int(e.get("alto", .46) * s.al)
            g = recorte(s, f["foto"], s.an, al).convert("RGBA")
            poner(s, l, g, 0, e.get("y", 0) * s.al, a, b, -1 if k % 2 else 1)
            if rotulo and a >= 1 and b < .5:
                r = s.rotulo(rotulo, 74 * u, s.an * .8, "titulos", "solida")
                poner(s, l, r, .08 * s.an - 40 * u, al - r.height * .62, 1, 0)
        else:                                                          # marco que se dibuja y foto que se destapa dentro
            an, al = int(.70 * s.an), int(.36 * s.al)
            x, y = (s.an - an) / 2, e.get("y", .16) * s.al
            c, d = capa_nueva(s)
            q, o = frena(a), 16 * u
            w = max(2, int(3 * u))
            for (x1, y1), (x2, y2) in (((x - o, y - o), (x + an + o, y - o)), ((x + an + o, y - o), (x + an + o, y + al + o)), ((x + an + o, y + al + o), (x - o, y + al + o)), ((x - o, y + al + o), (x - o, y - o))):
                d.line((x1, y1, x1 + (x2 - x1) * q, y1 + (y2 - y1) * q), fill=s.c["acento"] + (int(255 * (1 - b)),), width=w)
            l.paste(c, (0, 0), c)
            poner(s, l, recorte(s, f["foto"], an, al).convert("RGBA"), x, y, a, b)
            if rotulo:
                g = s.rotulo(rotulo, 34 * u, an, "texto", "linea", "centro")
                poner(s, l, g, (s.an - g.width) / 2, y + al - g.height * .4, a, b)
        return
    sitios = [(.29, .25, 5), (.72, .30, -4), (.32, .66, -6), (.70, .70, 4)]   # a mano: fotos pegadas con cinta, se van sumando
    for k, f in enumerate(lista[:4]):
        a, b = entrada(s, {"i": e["i"] + k * .22 * s.R, "f": e["f"]}, t)
        if a <= 0:
            continue

        def instantanea(f=f, k=k):
            an = int(.42 * s.an)
            img = recorte(s, f["foto"], an, int(an * .92))
            g = Image.new("RGBA", (an + int(40 * u), int(an * .92 + 120 * u)), s.claro + (255,))
            g.paste(img, (int(20 * u), int(20 * u)))
            d = ImageDraw.Draw(g)
            if f.get("texto"):
                d.text((g.width / 2, g.height - 50 * u), f["texto"], font=tu.letra(s.e, "titulos", 54 * u), fill=tu.encima(s.e, s.claro) + (255,), anchor="mm")
            m = int(60 * u)
            todo = Image.new("RGBA", (g.width + 2 * m, g.height + 2 * m), (0, 0, 0, 0))
            todo.paste((0, 0, 0, 110), (m + 6, m + 14, m + 6 + g.width, m + 14 + g.height))
            todo = todo.filter(ImageFilter.GaussianBlur(12 * u))
            todo.alpha_composite(g, (m, m))
            cinta = Image.new("RGBA", (int(150 * u), int(42 * u)), s.c["acento"] + (215,)).rotate(-3, Image.BICUBIC, expand=True)
            todo.alpha_composite(cinta, ((todo.width - cinta.width) // 2, m - cinta.height // 2))
            return todo.rotate(sitios[k][2], Image.BICUBIC, expand=True)
        g = s.pieza(("instantanea", f["foto"], k), instantanea)
        x, y = f.get("x", sitios[k][0]) * s.an, f.get("y", sitios[k][1]) * s.al
        poner(s, l, g, x - g.width / 2, y - g.height / 2, a, b)


def lista(s: Escena, l, e: dict, t: float) -> None:
    """Puntos que aparecen al nombrarlos. Cada uno: {"texto","en","dato"}."""
    a, b = entrada(s, e, t)
    u, puntos, centro = s.u, e["puntos"], s.fam == "a-mano"
    tam = {"editorial": 56, "rotunda": 82, "lineas": 50, "a-mano": 72}[s.fam] * u
    paso = tam * {"editorial": 1.9, "rotunda": 1.42, "lineas": 2.3, "a-mano": 1.6}[s.fam]
    y0 = e.get("y", {"editorial": .58, "rotunda": .52, "lineas": .55, "a-mano": .56}[s.fam]) * s.al
    x0 = .08 * s.an
    if s.fam in ("editorial", "lineas"):
        velo(s, l, y0, paso * len(puntos), a * (1 - b))
    if centro:
        def hoja():
            an, al = int(.80 * s.an), int(paso * len(puntos) + 30 * u)
            r = random.Random(4)
            g = Image.new("RGBA", (an + 40, al + 40), (0, 0, 0, 0))
            p = [(20 + an * k / 12, 20 + r.uniform(-4, 4)) for k in range(13)] + [(20 + an + r.uniform(-4, 4), 20 + al * k / 6) for k in range(7)]
            p += [(20 + an - an * k / 12, 20 + al + r.uniform(-4, 4)) for k in range(13)] + [(20 + r.uniform(-4, 4), 20 + al - al * k / 6) for k in range(7)]
            ImageDraw.Draw(g).polygon(p, fill=s.claro + (245,))
            return g
        poner(s, l, s.pieza(("hoja", len(puntos)), hoja), .10 * s.an - 20, y0 - 55 * u, a, b)
        x0 = .20 * s.an
    c, d = capa_nueva(s)
    if s.fam == "lineas" and b < 1:                                    # línea vertical que baja de punto en punto
        ult = max([limitar((t - p["en"]) / (.5 * s.R)) + k for k, p in enumerate(puntos) if t >= p["en"]], default=0)
        d.line((x0 + 9 * u, y0, x0 + 9 * u, y0 + paso * min(len(puntos) - .5, ult)), fill=s.c["segundo"] + (int(255 * (1 - b)),), width=max(2, int(3 * u)))
    for k, p in enumerate(puntos):
        q = limitar((t - p["en"]) / ({"editorial": .5, "rotunda": .1, "lineas": .45, "a-mano": .3}[s.mov] * s.R))
        if q <= 0:
            continue
        y = y0 + k * paso
        txt = p["texto"] + (f"  {p['dato']}" if p.get("dato") else "")
        if s.fam == "editorial":
            g = s.rotulo(txt, tam, s.an * .78, "titulos")
            poner(s, l, g, x0 - tam * .57, y, q, b)
            d.rectangle((x0, y + paso - 4 * u, x0 + s.an * .72 * frena(q), y + paso - 2 * u), fill=s.c["segundo"] + (int(230 * (1 - b)),))
        elif s.fam == "rotunda":
            base = (s.c["fondo"], s.c["acento"])[k % 2]
            ancho = s.an * (.92 - .10 * (k % 3))
            g = s.pieza(("barra", txt, k), lambda: _barra(s, txt, int(ancho), int(paso), base, tam))
            poner(s, l, g, 0, y, q, b, -1 if k % 2 == 0 else 1)
        elif s.fam == "lineas":
            d.ellipse((x0, y + tam * .9, x0 + 18 * u, y + tam * .9 + 18 * u), fill=s.c["acento"] + (int(255 * (1 - b)),))
            poner(s, l, s.rotulo(txt, tam, s.an * .72, "texto"), x0 + 34 * u, y, q, b)
        else:
            f = tu.letra(s.e, "titulos", tam)
            tinta = tu.encima(s.e, s.claro)
            if b < .5:
                d.text((x0 + 20 * u, y + tam * .45), tu.en_mayusculas(s.e, txt), font=f, fill=tinta + (int(255 * q),), anchor="lm")
                a_mano(d, [(x0 - 48 * u, y + tam * .45), (x0 - 28 * u, y + tam * .70), (x0 + 2 * u, y + tam * .10)], s.c["acento"], 10 * u, t, k, 1 if q > .6 else .7)
    l.paste(c, (0, 0), c)


def _barra(s: Escena, txt: str, an: int, al: int, base: tuple, tam: float):
    g = Image.new("RGBA", (an, al), base + (255,))
    f, txt = tu.letra(s.e, "titulos", tam), tu.en_mayusculas(s.e, txt)
    while f.getlength(txt) > an - .12 * s.an:
        f = tu.letra(s.e, "titulos", f.size * .94)
    ImageDraw.Draw(g).text((.08 * s.an, al / 2), txt, font=f, fill=tu.encima(s.e, base) + (255,), anchor="lm")
    return g


def etiqueta(s: Escena, l, e: dict, t: float) -> None:
    a, b = entrada(s, e, t)
    caja = {"editorial": "ninguna", "rotunda": "solida", "lineas": "linea", "a-mano": "papel"}[s.fam]
    g = s.rotulo(e["texto"], e.get("tam", 44) * s.u, s.an * .8, "texto", caja, semilla=1)
    izq = s.fam in ("editorial", "rotunda")
    poner(s, l, g, .08 * s.an - 20 * s.u if izq else (s.an - g.width) / 2, e.get("y", .77) * s.al - g.height / 2, a, b)


def subtitulo(s: Escena, l, e: dict, t: float) -> None:
    tx = s.e["textos"]
    tam = {"pequeno": 56, "medio": 69, "grande": 93}[tx["tamano"]] * s.u
    a, b = entrada(s, e, t)
    g = s.rotulo(e["texto"], tam, s.an * .80, "texto", tx["caja"], tx["alineacion"], limitar((t - e["i"]) / .4))
    y = e.get("y", {"arriba": .21, "centro": .48, "abajo": .69}[tx["posicion"]]) * s.al
    poner(s, l, g, .08 * s.an - tam * .45 if tx["alineacion"] == "izquierda" else (s.an - g.width) / 2, y - g.height / 2, a, b)


# ------------------------------------------------------------------ fondo, transición y sello
def tenir_fondo(s: Escena, img, mascara, e: dict, t: float):
    """El fondo se tiñe con los colores de tu marca y la persona se queda natural."""
    if not mascara:
        return img
    a, b = entrada(s, e, t)
    p = a * (1 - b) * e.get("fuerza", .82)
    if p <= 0:
        return img
    dos = ImageOps.colorize(img.convert("L"), s.oscuro, s.claro, mid=s.c["acento"] if s.fam in ("rotunda", "a-mano") else s.c["segundo"])
    return Image.composite(img, Image.blend(img, dos, p), mascara)


def cambio(s: Escena, l, e: dict, t: float):
    """Tu transición, para tapar un corte. «i» es el segundo del corte."""
    tipo = e.get("transicion", s.e["transicion"])
    d = {"fundido": .5, "barrido": .5, "empuje": .4, "corte": .01}[tipo] * s.R
    u = (t - (e["i"] - d / 2)) / d
    if not 0 <= u <= 1 or tipo == "corte":
        return l
    if tipo == "fundido":
        return Image.blend(l, Image.new("RGB", l.size, s.c["fondo"]), 1 - abs(2 * u - 1))
    if tipo == "barrido":
        dl = ImageDraw.Draw(l)
        for k, c in enumerate(("segundo", "acento", "fondo")):
            v = limitar(u * 1.5 - k * .12)
            x1, x0 = s.an * 1.35 * frena(min(1, v * 1.6)), s.an * 1.35 * acelera(limitar(v * 1.6 - .6))
            if x1 > x0:
                dl.polygon([(x0 - 160 * s.u, 0), (x1, 0), (x1 - 160 * s.u, s.al), (x0 - 320 * s.u, s.al)], fill=s.c[c])
        return l
    dx = int(s.an * (acelera(u * 2) if u < .5 else frena(u * 2 - 1) - 1))
    g = Image.new("RGB", l.size, s.c["fondo"])
    g.paste(l, (-dx, 0))
    return g


def sello(s: Escena, l, t: float) -> None:
    """Tu firma visual: está en todos tus vídeos."""
    x, u, d = s.e["sello"], s.u, ImageDraw.Draw(l)
    c = s.c["acento"]
    if x["tipo"] == "marco":
        d.rectangle((34 * u, 34 * u, s.an - 35 * u, s.al - 35 * u), outline=c, width=max(3, int(6 * u)))
    elif x["tipo"] == "esquina":
        k = 190 * u * frena(t / (.6 * s.R))
        d.polygon([(0, 0), (k, 0), (0, k)], fill=c)
    elif x["tipo"] == "progreso":
        d.rectangle((0, 0, s.an * t / s.dura, 16 * u), fill=c)
    elif x["tipo"] == "punto":
        r = (26 + 5 * math.sin(t * 3)) * u
        d.ellipse((s.an - 110 * u - r, 120 * u - r, s.an - 110 * u + r, 120 * u + r), fill=c)
    else:
        g = s.rotulo(x.get("texto") or s.e.get("nombre") or "", 48 * u, s.an * .6, "titulos")
        pegar(l, g, s.an - g.width / 2 - 50 * u, 110 * u)


# qué suena con cada cosa, según tu familia de movimiento: (sonido, volumen en dB)
SONIDO = {"editorial": {"dato": ("brillo", -24)},
          "rotunda": {"titular": ("golpe", -8), "dato": ("golpe", -9), "fotos": ("barrido", -14), "lista": ("tic", -11), "cambio": ("barrido", -9)},
          "lineas": {"titular": ("tic", -14), "dato": ("subida", -20), "fotos": ("tic", -14), "lista": ("tic", -14)},
          "a-mano": {"titular": ("lapiz", -12), "dato": ("lapiz", -11), "fotos": ("pop", -13), "lista": ("lapiz", -14), "cambio": ("barrido", -14)}}
PINTAR = {"titular": titular, "dato": dato, "fotos": fotos, "lista": lista, "etiqueta": etiqueta, "subtitulo": subtitulo}
OTROS = {"fondo", "cambio", "acercar"}


def va_detras(s: Escena, e: dict) -> bool:
    """Con la persona recortada, las fotos pasan por detrás para no taparle la cara."""
    return e.get("capa", "detras" if s.alfa and e["tipo"] == "fotos" else "delante") == "detras"


def golpes(s: Escena, efectos: list) -> list:
    g = []
    for e in efectos:
        q = SONIDO[s.mov].get(e["tipo"])
        if not q or e.get("sonido") is False:
            continue
        momentos = [p["en"] for p in e["puntos"]] if e["tipo"] == "lista" else [e["i"]]
        g += [(max(0, m), q[0], q[1]) for m in momentos]
    return g


def fotograma(s: Escena, img, k: int):
    t, ef, mascara = k / s.fps, s.plan["efectos"], None
    if s.alfa and (s.alfa / f"{k:05d}.png").exists():
        mascara = Image.open(s.alfa / f"{k:05d}.png").convert("L")
    z = tramo(s.plan.get("camara", [[0, 1.0]]), t)
    for e in ef:
        if e["tipo"] == "acercar" and t >= e["i"]:
            dura = {"editorial": 1.6, "rotunda": .08, "lineas": 1.0, "a-mano": .25}[s.mov] * s.R
            z += e.get("cuanto", .08) * frena((t - e["i"]) / dura) * (1 if t < e["f"] else 0)
    if z > 1.001:
        cx, cy = s.plan.get("centro", [0.5, 0.42])
        w, h = s.an / z, s.al / z
        caja = ((s.an - w) * cx, (s.al - h) * cy, (s.an - w) * cx + w, (s.al - h) * cy + h)
        img = img.resize((s.an, s.al), Image.BICUBIC, box=caja)
        mascara = mascara.resize((s.an, s.al), Image.BILINEAR, box=caja) if mascara else None
    vivos = [e for e in ef if e["i"] <= t < e["f"]]
    limpia = img
    for e in vivos:
        if e["tipo"] == "fondo":
            limpia = tenir_fondo(s, limpia, mascara, e, t)
    l = limpia.copy()
    for e in vivos:
        if e["tipo"] in PINTAR and va_detras(s, e):
            PINTAR[e["tipo"]](s, l, e, t)
    if mascara:
        l.paste(limpia, (0, 0), mascara)
    for e in vivos:
        if e["tipo"] in PINTAR and not va_detras(s, e):
            PINTAR[e["tipo"]](s, l, e, t)
    for e in ef:
        if e["tipo"] == "cambio":
            l = cambio(s, l, e, t)
    sello(s, l, t)
    return l


def main() -> None:
    ap = argparse.ArgumentParser(description="Vídeo con gráficos de tu estilo a partir de un plan.")
    ap.add_argument("plan")
    ap.add_argument("--fotos", nargs="+", type=float, help="segundos que quieres mirar antes de montar")
    a = ap.parse_args()
    ruta_plan = Path(a.plan).expanduser().resolve()
    plan = json.loads(ruta_plan.read_text(encoding="utf-8"))
    s = Escena(plan, ruta_plan.parent)
    for e in plan["efectos"]:
        if e["tipo"] not in PINTAR and e["tipo"] not in OTROS:
            fallar(f"No conozco el efecto «{e['tipo']}». Los que hay: {', '.join(sorted(set(PINTAR) | OTROS))}")
        e.setdefault("f", s.dura + 1 if e["tipo"] == "acercar" else e["i"] + 2.5)
        if (e["tipo"] == "fondo" or e.get("capa") == "detras") and not s.alfa:
            fallar("«fondo» y «capa: detras» necesitan a la persona recortada: lanza antes recortar_persona.py.")
    if s.alfa and not any(s.alfa.glob("*.png")):
        fallar("La carpeta «alfa» está vacía: lanza antes recortar_persona.py.")
    salida = s.ruta(plan.get("salida", ruta_plan.stem + "-final.mp4"))
    if salida == s.video:
        fallar("La salida no puede ser el vídeo original.")
    quiero = {min(s.n - 1, int(round(x * s.fps))) for x in a.fotos} if a.fotos else None
    if quiero is None:
        tmp = tempfile.TemporaryDirectory()
        wav = Path(tmp.name) / "mezcla.wav"
        m, mus = s.e.get("musica") or {}, plan.get("musica")
        if mus is None and m.get("usar") and m.get("archivo"):
            mus = {"archivo": m["archivo"], "volumen_db": m.get("volumen_db", -20)}
        if mus:
            mus = dict(mus, archivo=str(s.ruta(mus["archivo"])))
        carpeta = s.ruta(plan["sonidos_carpeta"]) if plan.get("sonidos_carpeta") else None
        final = sonidos.mezclar(s.audio, s.dura, golpes(s, plan["efectos"]), mus or None, carpeta)
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(sonidos.HZ)
            w.writeframes((final * 32767).astype("<i2").tobytes())
        p = subprocess.Popen([programa("ffmpeg"), "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{s.an}x{s.al}",
                              "-r", f"{s.fps}", "-i", "pipe:0", "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt",
                              "yuv420p", "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", "-movflags", "+faststart", str(salida)], stdin=subprocess.PIPE)
    for k, img in enumerate(abrir_fotogramas(s.video, s.an, s.al)):
        if quiero is not None:
            if k > max(quiero):
                break
            if k in quiero:
                f = salida.parent / f"{salida.stem}-{k / s.fps:05.2f}s.jpg"
                fotograma(s, img, k).save(f, quality=88)
                avisar(f"Imagen: {f}")
            continue
        p.stdin.write(fotograma(s, img, k).tobytes())
        if k % 60 == 0:
            avisar(f"{k}/{s.n} fotogramas")
    if quiero is None:
        p.stdin.close()
        if p.wait():
            fallar("ffmpeg no ha podido crear el vídeo.")
        tmp.cleanup()
        avisar(f"Listo: {salida} · familia {s.fam} · ritmo {s.e['ritmo']}")


if __name__ == "__main__":
    main()
