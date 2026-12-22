"""Lee tu estilo de vídeo (~/.claude/mi-estilo-video.json), lo revisa y dibuja los textos con él.

Es el mismo archivo en todas las skills del kit. Si no hay estilo guardado, PARA: no existe un estilo por defecto.

    python estilo.py --comprobar              revisa tu estilo y dice qué falta
    python estilo.py --comprobar otro.json    revisa otro archivo
    python estilo.py --legible                escribe al lado una copia fácil de leer (mi-estilo-video.md)
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

RUTA = Path(os.environ.get("MI_ESTILO_VIDEO", Path.home() / ".claude" / "mi-estilo-video.json"))
OPCIONES = {
    "familia": ("editorial", "rotunda", "lineas", "a-mano"),
    "ritmo": ("tranquilo", "medio", "rapido"),
    "transicion": ("corte", "fundido", "barrido", "empuje"),
}
OPCIONES_TEXTOS = {
    "posicion": ("arriba", "centro", "abajo"),
    "alineacion": ("izquierda", "centro"),
    "caja": ("ninguna", "solida", "linea", "subrayado", "papel"),
    "tamano": ("pequeno", "medio", "grande"),
    "resaltado": ("color", "caja", "subrayado", "no"),
}
SELLOS = ("marco", "esquina", "progreso", "firma", "punto")
COLORES = ("fondo", "texto", "acento", "segundo")


def fallar(m: str) -> None:
    print(f"ERROR: {m}", file=sys.stderr, flush=True)
    sys.exit(1)


def revisar(e: dict) -> list[str]:
    """Lista de lo que falta o está mal escrito. Vacía = todo bien."""
    mal = []
    for k, ok in OPCIONES.items():
        if e.get(k) not in ok:
            mal.append(f"«{k}» tiene que ser: {', '.join(ok)}")
    if e.get("mezcla") and e["mezcla"] not in OPCIONES["familia"]:
        mal.append(f"«mezcla» tiene que ser una familia o estar vacía: {', '.join(OPCIONES['familia'])}")
    for k in COLORES:
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str((e.get("colores") or {}).get(k, ""))):
            mal.append(f"falta el color «{k}» (formato #RRGGBB)")
    for k in ("titulos", "texto"):
        if not (e.get("fuentes") or {}).get(k):
            mal.append(f"falta la fuente de «{k}»")
    t = e.get("textos") or {}
    for k, ok in OPCIONES_TEXTOS.items():
        if t.get(k) not in ok:
            mal.append(f"textos → «{k}» tiene que ser: {', '.join(ok)}")
    if (e.get("sello") or {}).get("tipo") not in SELLOS:
        mal.append(f"sello → «tipo» tiene que ser: {', '.join(SELLOS)}")
    return mal


def cargar(ruta: Path | str | None = None) -> dict:
    ruta = Path(ruta).expanduser() if ruta else RUTA
    if not ruta.exists():
        fallar(f"No encuentro tu estilo de vídeo ({ruta}).\nPARA AQUÍ: haz primero la entrevista de la skill «mi-estilo» "
               "(5 minutos). No hay un estilo por defecto a propósito: cada persona edita con el suyo.")
    try:
        e = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as x:
        fallar(f"{ruta} está mal escrito (línea {x.lineno}).")
    mal = revisar(e)
    if mal:
        fallar("A tu estilo le falta algo. Vuelve a la skill «mi-estilo»:\n  - " + "\n  - ".join(mal))
    return e


def movimiento(e: dict) -> str:
    """La familia que manda en cómo entran las cosas (la de «mezcla», si la hay)."""
    return e.get("mezcla") or e["familia"]


def factor_ritmo(e: dict) -> float:
    return {"tranquilo": 1.5, "medio": 1.0, "rapido": 0.6}[e["ritmo"]]


# ---------- Colores ----------
def rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luz(c) -> float:
    c = rgb(c) if isinstance(c, str) else c
    v = [x / 255 / 12.92 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b) -> float:
    x, y = sorted((luz(a), luz(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def claro(e: dict) -> tuple:
    return max((rgb(e["colores"][k]) for k in COLORES), key=luz)


def oscuro(e: dict) -> tuple:
    return min((rgb(e["colores"][k]) for k in COLORES), key=luz)


def encima(e: dict, fondo) -> tuple:
    """El color de tu paleta que mejor se lee encima de «fondo»."""
    return max((rgb(e["colores"][k]) for k in COLORES), key=lambda c: contraste(c, fondo))


# ---------- Fuentes ----------
_limpio = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
_rutas: dict = {}
_letras: dict = {}


def ruta_fuente(nombre: str) -> Path:
    if nombre in _rutas:
        return _rutas[nombre]
    casa = Path.home()
    sitios = [Path(__file__).resolve().parent.parent / "fuentes", casa / ".claude" / "fuentes-video", casa / "Library/Fonts",
              Path("/Library/Fonts"), Path("/System/Library/Fonts/Supplemental"), Path("/System/Library/Fonts"),
              Path("C:/Windows/Fonts"), casa / "AppData/Local/Microsoft/Windows/Fonts", Path("/usr/share/fonts")]
    mejor, nota = None, -1
    for s in sitios:
        if not s.is_dir():
            continue
        for f in s.rglob("*"):
            if f.suffix.lower() not in (".ttf", ".otf", ".ttc") or not _limpio(f.stem).startswith(_limpio(nombre)):
                continue
            resto = _limpio(f.stem)[len(_limpio(nombre)):]
            if "italic" in resto or "oblique" in resto:
                continue
            exacto = resto in ("", "regular", "medium", "semibold", "bold", "extrabold", "black", "wght", "variablefontwght")
            n = (10 if exacto else 0) + (3 if "bold" in resto else 1)
            if n > nota:
                mejor, nota = f, n
        if mejor and nota >= 10:
            break
    if not mejor:
        fallar(f"No encuentro la fuente «{nombre}». Descárgala (en fonts.google.com es gratis), deja su .ttf en "
               f"{casa / '.claude' / 'fuentes-video'} y vuelve a probar.")
    _rutas[nombre] = mejor
    return mejor


def letra(e: dict, cual: str, tam: float):
    """cual = «titulos» o «texto»."""
    from PIL import ImageFont
    nombre, tam = e["fuentes"][cual], max(8, int(tam))
    if (nombre, tam) not in _letras:
        f = ImageFont.truetype(str(ruta_fuente(nombre)), tam)
        try:  # fuentes variables: un peso con cuerpo, que en el móvil lo fino no se lee
            f.set_variation_by_axes([700 if a.get("name", b"") in (b"Weight", "Weight") else a["default"] for a in f.get_variation_axes()])
        except (OSError, AttributeError, KeyError):
            pass
        _letras[(nombre, tam)] = f
    return _letras[(nombre, tam)]


# ---------- Textos ----------
def en_mayusculas(e: dict, s: str) -> str:
    return s.upper() if e["textos"].get("mayusculas") else s


def partir(f, palabras: list, ancho: float) -> list:
    """Reparte las palabras en líneas que caben. Devuelve listas de índices."""
    lineas, actual, w, esp = [], [], 0.0, f.getlength(" ")
    for k, p in enumerate(palabras):
        a = f.getlength(p)
        if actual and w + esp + a > ancho:
            lineas.append(actual)
            actual, w = [], 0.0
        w += (esp if actual else 0) + a
        actual.append(k)
    return lineas + [actual] if actual else lineas


def rotulo(e: dict, palabras: list, tam: float, ancho: float, activa: int | None = None, cual: str = "texto",
           caja: str | None = None, alinear: str | None = None, avance: float = 1.0, semilla: int = 0):
    """Un texto dibujado con tu estilo, en su propia imagen transparente.

    activa = número de la palabra que está sonando · avance (0-1) = cuánto se ha dibujado el subrayado."""
    from PIL import Image, ImageDraw, ImageFilter
    import random
    caja = caja or e["textos"]["caja"]
    alinear = alinear or e["textos"]["alineacion"]
    palabras = [en_mayusculas(e, p) for p in palabras]
    prueba = letra(e, cual, 40)
    if bytes(prueba.getmask("²")) == bytes(prueba.getmask("\uffff")):  # hay fuentes que no traen el ² pequeño
        palabras = [p.replace("²", "2") for p in palabras]
    if caja in ("solida", "linea", "papel"):
        ancho -= tam * 0.9                                             # el aire de la caja también cuenta
    f = letra(e, cual, tam)
    while tam > 14 and max(f.getlength(p) for p in palabras) > ancho:  # una palabra larguísima encoge, nunca se corta
        tam *= 0.94
        f = letra(e, cual, tam)
    lineas = partir(f, palabras, ancho)
    esp = f.getlength(" ")
    sube, baja = f.getmetrics()
    inter = (sube + baja) * (0.98 if cual == "titulos" else 1.04)
    anchos = [sum(f.getlength(palabras[k]) for k in l) + esp * (len(l) - 1) for l in lineas]
    px, py = (tam * 0.45, tam * 0.24) if caja in ("solida", "linea", "papel") else (tam * 0.12, tam * 0.1)
    m = int(tam * 0.45)
    w, h = int(max(anchos) + 2 * px), int(inter * len(lineas) + 2 * py)
    img = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = {k: rgb(v) for k, v in e["colores"].items()}
    if caja == "solida":
        base, tinta = c["fondo"], c["texto"] if contraste(c["texto"], c["fondo"]) >= 4 else encima(e, c["fondo"])
        d.rectangle((m, m, m + w, m + h), fill=base + (255,))
    elif caja == "papel":
        base = claro(e)
        tinta = encima(e, base)
        r = random.Random(7 + semilla)
        borde = [(m + w * k / 14, m + r.uniform(-1, 1) * tam * .05) for k in range(15)] + [(m + w + r.uniform(-1, 1) * tam * .04, m + h * k / 4) for k in range(5)]
        borde += [(m + w - w * k / 14, m + h + r.uniform(-1, 1) * tam * .05) for k in range(15)] + [(m + r.uniform(-1, 1) * tam * .04, m + h - h * k / 4) for k in range(5)]
        sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).polygon([(x + tam * .06, y + tam * .1) for x, y in borde], fill=(0, 0, 0, 90))
        img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(tam * 0.09)))
        d.polygon(borde, fill=base + (255,))
    elif caja == "linea":
        base = oscuro(e)
        tinta = claro(e)
        d.rectangle((m, m, m + w, m + h), fill=base + (150,), outline=c["segundo"] + (255,), width=max(2, int(tam * 0.035)))
    else:
        base, tinta = oscuro(e), claro(e)
        s = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(s)
        for i, l in enumerate(lineas):
            x = m + px + (0 if alinear == "izquierda" else (max(anchos) - anchos[i]) / 2)
            ds.text((x, m + py + i * inter), " ".join(palabras[k] for k in l), font=f, fill=base + (255,), stroke_width=max(1, int(tam * .03)), stroke_fill=base + (255,))
        lejos = s.filter(ImageFilter.GaussianBlur(tam * 0.16))
        img.alpha_composite(lejos)
        img.alpha_composite(lejos)
        img.alpha_composite(s.filter(ImageFilter.GaussianBlur(tam * 0.05)))
    marca = e["textos"]["resaltado"]
    if marca == "color" and contraste(c["acento"], base) < 2.4:  # si el acento no se lee sobre tu caja, va por detrás
        marca = "caja"
    for i, l in enumerate(lineas):
        x = m + px + (0 if alinear == "izquierda" else (max(anchos) - anchos[i]) / 2)
        y = m + py + i * inter
        if caja == "subrayado":
            largo = anchos[i] * max(0.0, min(1.0, avance * len(lineas) - i))
            if largo > 2:
                d.rectangle((x, y + sube + baja * 0.30, x + largo, y + sube + baja * 0.30 + max(3, tam * 0.07)), fill=c["acento"] + (255,))
        for k in l:
            a = f.getlength(palabras[k])
            color = tinta
            if k == activa and marca == "color":
                color = c["acento"]
            elif k == activa and marca == "caja":
                d.rectangle((x - esp * .3, y + baja * .3, x + a + esp * .3, y + sube + baja * .8), fill=c["acento"] + (255,))
                color = encima(e, c["acento"])
            elif k == activa and marca == "subrayado":
                d.rectangle((x, y + sube + baja * .35, x + a, y + sube + baja * .35 + max(3, tam * .08)), fill=c["acento"] + (255,))
            d.text((x, y), palabras[k], font=f, fill=tuple(color) + (255,))
            x += a + esp
    giro = {"papel": 2.2}.get(caja, 0) * (1 if semilla % 2 else -1)
    return img.rotate(giro, Image.BICUBIC, expand=True) if giro else img


def legible(e: dict) -> str:
    """Tu estilo contado con palabras, para leerlo o subirlo a un Proyecto."""
    t, s = e["textos"], e["sello"]
    lin = ["# Mi estilo de vídeo", "", f"**{e.get('nombre') or 'Mi estilo'}** · familia {e['familia']}" + (f", con el movimiento de {e['mezcla']}" if e.get("mezcla") else ""), "",
           "| Qué | Cómo |", "|---|---|",
           f"| Colores | fondo {e['colores']['fondo']} · texto {e['colores']['texto']} · acento {e['colores']['acento']} · segundo {e['colores']['segundo']} |",
           f"| Letras | títulos en {e['fuentes']['titulos']} · texto en {e['fuentes']['texto']} |",
           f"| Subtítulos | {t['posicion']}, {t['alineacion']}, caja {t['caja']}, tamaño {t['tamano']}, {'en mayúsculas' if t.get('mayusculas') else 'en minúsculas'}, {t.get('palabras', 4)} palabras como mucho |",
           f"| Palabra que suena | {t['resaltado']} |", f"| Ritmo | {e['ritmo']} |", f"| Transición | {e['transicion']} |",
           f"| Música | {'sí' if (e.get('musica') or {}).get('usar') else 'no'} |",
           f"| Mi sello | {s['tipo']}{': ' + s['descripcion'] if s.get('descripcion') else ''} |", "", "## Lo que NO quiero"]
    lin += [f"- {x}" for x in e.get("no_quiero") or ["(nada apuntado)"]] + ["", "## Mis referencias"]
    lin += [f"- {r.get('que', '')}. Me gusta: {r.get('me_gusta', '')}. Cogemos: {r.get('cogemos', '')}" for r in e.get("referencias") or []] or ["- (ninguna)"]
    lin += ["", "## Cambios"] + ([f"- {x}" for x in e.get("historial") or []] or ["- (ninguno)"])
    return "\n".join(lin) + "\n"


if __name__ == "__main__":
    otra = next((a for a in sys.argv[1:] if not a.startswith("--")), None)
    est = cargar(otra)
    print(f"Tu estilo está completo: familia {est['familia']}, ritmo {est['ritmo']}, {est['fuentes']['titulos']} + {est['fuentes']['texto']}.")
    for n in dict.fromkeys(est["fuentes"].values()):
        print(f"  Fuente «{n}»: {ruta_fuente(n).name}")
    if contraste(est["colores"]["texto"], est["colores"]["fondo"]) < 4.5:
        print("  AVISO: tu color de texto se lee mal sobre tu fondo. Sepáralos más (uno claro y otro oscuro).")
    if "--legible" in sys.argv:
        destino = (Path(otra).expanduser() if otra else RUTA).with_suffix(".md")
        destino.write_text(legible(est), encoding="utf-8")
        print(f"  Copia para leer: {destino}")
