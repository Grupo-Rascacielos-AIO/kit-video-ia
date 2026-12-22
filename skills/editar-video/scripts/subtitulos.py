"""Pone subtítulos siempre visibles a un vídeo montado, dibujados con TU estilo (mi-estilo-video.json).

Uso:
    python subtitulos.py CARPETA/montado.mp4 [--salida otro.mp4] [--altura 70] [--solo-archivo]

Lee las palabras de <video>.palabras.json (lo deja montar.py). Fuente, colores, caja, posición, alineación, tamaño,
palabras por golpe, palabra resaltada y forma de entrar salen de tu estilo. Sin estilo guardado, no hace nada.
Deja también un .srt para YouTube o para revisar el texto. --solo-archivo: solo el .srt.
"""
from __future__ import annotations

import argparse
import re
import tempfile
import unicodedata
from pathlib import Path

import estilo as tu
from comun import avisar, correcciones, duraciones, ejecutar, fallar, info_video, leer_estilo, leer_json

FIN_DE_FRASE = re.compile(r"[.!?…:;]$")
TAMANO = {"pequeno": 5.2, "medio": 6.4, "grande": 8.6}                # % del lado corto
ALTURA = {True: {"arriba": 21, "centro": 48, "abajo": 69}, False: {"arriba": 14, "centro": 50, "abajo": 86}}


def normal(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return re.sub(r"[^\w]", "", "".join(c for c in t if not unicodedata.combining(c)))


def aplicar_correcciones(palabras: list, pares: list) -> list:
    """Cambia palabras mal transcritas. Admite frases: «ideal ista» → «Idealista»."""
    reglas = sorted(((m.split(), b) for m, b in pares), key=lambda x: -len(x[0]))
    salida, k = [], 0
    while k < len(palabras):
        for mal, bien in reglas:
            trozo = palabras[k:k + len(mal)]
            if len(trozo) == len(mal) and [normal(p["p"]) for p in trozo] == [normal(x) for x in mal]:
                ini, fin = re.match(r"^[^\w]*", trozo[0]["p"]).group(0), re.search(r"[^\w]*$", trozo[-1]["p"]).group(0)
                salida.append({"p": ini + bien + fin, "i": trozo[0]["i"], "f": trozo[-1]["f"]})
                k += len(mal)
                break
        else:
            salida.append(dict(palabras[k]))
            k += 1
    return salida


ENLACES = set("a al con de del e el en la las lo los mi mis o para por que se sin su sus tu tus u un una unas unos y".split())


def agrupar(palabras: list, maximo: int) -> list:
    grupos, actual = [], []
    for p in palabras:
        if len(actual) >= maximo and normal(actual[-1]["p"]) in ENLACES and p["i"] - actual[-1]["f"] <= 0.4:
            corte = len(actual)                                        # «ventanas al / sur» → «ventanas / al sur»
            while corte > 1 and normal(actual[corte - 1]["p"]) in ENLACES:
                corte -= 1
            grupos.append(actual[:corte])
            actual = actual[corte:]
        if actual and (len(actual) >= maximo or p["i"] - actual[-1]["f"] > 0.4 or FIN_DE_FRASE.search(actual[-1]["p"])):
            grupos.append(actual)
            actual = []
        actual.append(p)
    return grupos + [actual] if actual else grupos


def ts_srt(s: float) -> str:
    ms = int(round(max(0.0, s) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def entrada(familia: str, k: int, n: int) -> tuple:
    """Cómo entra cada golpe de texto en sus primeros fotogramas: (opacidad, desplazamiento, avance del subrayado)."""
    u = min(1.0, (k + 1) / max(1, n))
    if familia == "rotunda":
        return 1.0, 0.0, 1.0                                          # corte seco
    if familia == "a-mano":
        return 1.0, (0.12 if k == 0 else 0.0), u                      # salta y se dibuja
    if familia == "lineas":
        return u, 0.0, u                                              # aparece sin moverse
    return u, 0.35 * (1 - u) ** 2, u                                  # editorial: sube despacio


def main() -> None:
    ap = argparse.ArgumentParser(description="Subtítulos con tu estilo.")
    ap.add_argument("video")
    ap.add_argument("--salida")
    ap.add_argument("--altura", type=float, help="altura en %% desde arriba, solo para este vídeo")
    ap.add_argument("--solo-archivo", action="store_true")
    a = ap.parse_args()
    est, claves = tu.cargar(), leer_estilo()
    video = Path(a.video).expanduser().resolve()
    palabras = leer_json(video.with_suffix(".palabras.json"))["palabras"]
    if not palabras:
        fallar("No hay palabras para subtitular.")
    palabras = aplicar_correcciones(palabras, correcciones(claves))
    d = info_video(video)
    an, al, fps = d["ancho"], d["alto"], float(d["fps"])
    vertical, t = al > an, est["textos"]
    grupos = agrupar(palabras, max(1, min(8, int(t.get("palabras") or 4))))

    lineas = []
    tiempos = []
    for g, grupo in enumerate(grupos):
        ini, fin = grupo[0]["i"], grupo[-1]["f"] + 0.25
        if g + 1 < len(grupos):
            fin = min(fin, grupos[g + 1][0]["i"])
        tiempos.append((ini, max(fin, ini + 0.25)))
        limpio = [re.sub(r"[,.;:]+$", "", p["p"]) for p in grupo]
        lineas.append(limpio)
    video.with_suffix(".srt").write_text("\n".join(
        f"{k + 1}\n{ts_srt(i)} --> {ts_srt(f)}\n{' '.join(l)}\n" for k, ((i, f), l) in enumerate(zip(tiempos, lineas))), encoding="utf-8")
    if a.solo_archivo:
        avisar(f"Texto listo para revisar: {video.with_suffix('.srt').name}")
        return
    try:
        from PIL import Image
    except ImportError:
        fallar("Falta Pillow, el programa que dibuja los textos: pip install pillow")

    tam = min(an, al) * TAMANO[t["tamano"]] / 100
    margen_i, margen_d = an * 0.08, an * (0.12 if vertical else 0.08)   # a la derecha van los botones de la app
    ancho = an - margen_i - margen_d
    y = al * (a.altura if a.altura else ALTURA[vertical][t["posicion"]]) / 100
    fam = tu.movimiento(est)
    pasos = max(1, round({"editorial": 5, "rotunda": 1, "lineas": 4, "a-mano": 4}[fam] * tu.factor_ritmo(est)))
    franja = int(min(al, tam * 7))
    franja += franja % 2
    y0 = int(max(0, min(al - franja, y - franja / 2)))
    salida = Path(a.salida).expanduser().resolve() if a.salida else video.with_name(video.stem + "-subtitulado.mp4")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        Image.new("RGBA", (an, franja), (0, 0, 0, 0)).save(tmp / "vacio.png")
        lista, reloj, n = ["ffconcat version 1.0"], 0.0, 0

        def poner(nombre: str, hasta: float) -> None:
            nonlocal reloj
            if hasta - reloj > 0.001:
                lista.extend([f"file {nombre}", f"duration {hasta - reloj:.4f}"])
                reloj = hasta

        for g, grupo in enumerate(grupos):
            ini, fin = tiempos[g]
            poner("vacio.png", ini)
            # momentos en que cambia la imagen: los fotogramas de la entrada y cada palabra nueva
            cambios = {round(ini + k / fps, 4) for k in range(pasos)}
            if t["resaltado"] != "no" and len(grupo) > 1:
                cambios |= {round(max(ini, p["i"]), 4) for p in grupo}
            cambios = sorted(x for x in cambios if x < fin)
            for j, x in enumerate(cambios):
                activa = max((k for k, p in enumerate(grupo) if p["i"] <= x + 0.001), default=0) if len(grupo) > 1 else None
                op, dy, avance = entrada(fam, int(round((x - ini) * fps)), pasos)
                r = tu.rotulo(est, lineas[g], tam, ancho, activa, avance=avance, semilla=g)
                if op < 1:
                    r.putalpha(r.getchannel("A").point(lambda v: int(v * op)))
                img = Image.new("RGBA", (an, franja), (0, 0, 0, 0))
                m = int(tam * 0.45)
                px = int(margen_i - m) if t["alineacion"] == "izquierda" else int(margen_i + (ancho - r.width) / 2)
                img.alpha_composite(r, (max(0, px), int(max(0, min(franja - r.height, y - y0 - r.height / 2 + dy * tam)))))
                img.save(tmp / f"g{n:05d}.png")
                poner(f"g{n:05d}.png", cambios[j + 1] if j + 1 < len(cambios) else fin)
                n += 1
        poner("vacio.png", reloj + 1)
        lista.append("file vacio.png")
        (tmp / "lista.txt").write_text("\n".join(lista) + "\n", encoding="utf-8")
        ejecutar(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-f", "concat", "-safe", "0", "-i", "lista.txt", "-filter_complex",
                  f"[1:v]format=rgba[s];[0:v][s]overlay=0:{y0}:eof_action=pass[v]", "-map", "[v]", "-map", "0:a?", "-c:v", "libx264",
                  "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(salida)], cwd=tmp)
    dv, da = duraciones(salida)
    avisar(f"Subtítulos: {len(grupos)} golpes · {est['fuentes']['texto']} · caja {t['caja']} · {t['posicion']} · entrada {fam}")
    avisar(f"Listo: {salida} · imagen {dv:.3f} s · sonido {da:.3f} s")


if __name__ == "__main__":
    main()
