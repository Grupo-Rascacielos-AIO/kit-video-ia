#!/usr/bin/env python3
"""Ayuda a Claude a etiquetar el catálogo por tandas.

Uso:
    python etiquetar.py pendientes "<carpeta>" [--lote 20]
        Lista la siguiente tanda de tomas SIN etiquetar (se saltan duplicados
        e inservibles) con la ruta de su hoja de contacto, para mirarla con Read.

    python etiquetar.py mosaico "<carpeta>" [--lote 8]
        Junta en UNA imagen las hojas de contacto de la siguiente tanda, cada una
        con su número, para mirarlas con un solo Read (necesita Pillow; si no
        está, se miran las hojas una a una).

    python etiquetar.py guardar "<carpeta>" etiquetas.json
        Vuelca en el catálogo las etiquetas de un JSON así:
        [{"id": "a1b2c3d4e5", "tema": "cocina", "inmueble": "Ático centro",
          "calidad": 4, "plano": "movimiento", "descripcion": "Barrido lento por la cocina con isla"}]
        Comprueba que el tema y el tipo de plano están en la lista y regenera
        catalogo.json, catalogo.csv y catalogo.html.

    python etiquetar.py resumen "<carpeta>"
        Cuántas tomas hay por tema y por inmueble (para contárselo al agente).
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402


def pendientes(carpeta, lote, incluir_malas):
    cat = comun.cargar_catalogo(carpeta)
    aud = comun.carpeta_auditoria(carpeta)
    sin = [t for t in cat["tomas"] if not t.get("tema")
           and (incluir_malas or not (t.get("duplicado_de") or t.get("inservible")))]
    total_sin = len(sin)
    tanda = sin[:lote]
    if not tanda:
        print("No queda nada por etiquetar.")
        return
    print(f"Quedan {total_sin} por etiquetar. Tanda de {len(tanda)}:")
    print(f"Temas válidos: {', '.join(cat['temas'])}")
    print(f"Tipos de plano: {', '.join(comun.TIPOS_PLANO)}\n")
    for t in tanda:
        extra = f"{t.get('duracion', 0)} s" if t.get("tipo") == "video" else "foto"
        print(f"- id {t['id']} · {t['ruta']} · {extra} · {t.get('orientacion', '?')}"
              + (f" · carpeta sugiere «{t['inmueble_sugerido']}»" if t.get("inmueble_sugerido") else ""))
        print(f"  hoja: {aud / t['miniatura']}" if t.get("miniatura") else "  (sin miniatura)")


def mosaico(carpeta, lote, incluir_malas):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        comun.salir("Falta Pillow (pip install pillow). Mira las hojas una a una con «pendientes».")
    cat = comun.cargar_catalogo(carpeta)
    aud = comun.carpeta_auditoria(carpeta)
    sin = [t for t in cat["tomas"] if not t.get("tema") and t.get("miniatura")
           and (aud / t["miniatura"]).exists()
           and (incluir_malas or not (t.get("duplicado_de") or t.get("inservible")))]
    tanda = sin[:lote]
    if not tanda:
        print("No queda nada por etiquetar.")
        return
    hojas = [Image.open(aud / t["miniatura"]).convert("RGB") for t in tanda]
    ancho = max(h.width for h in hojas)
    franja = 34
    alto = sum(h.height + franja for h in hojas)
    lienzo = Image.new("RGB", (ancho, alto), (24, 24, 24))
    dibujo = ImageDraw.Draw(lienzo)
    try:
        letra = ImageFont.truetype("Arial.ttf", 22)
    except OSError:
        try:
            letra = ImageFont.load_default(size=22)
        except TypeError:
            letra = ImageFont.load_default()
    y = 0
    for n, (t, h) in enumerate(zip(tanda, hojas), 1):
        dibujo.text((8, y + 5), f"{n} · id {t['id']} · {t['ruta']}", fill=(255, 220, 120), font=letra)
        lienzo.paste(h, (0, y + franja))
        y += h.height + franja
    destino = aud / "mosaicos"
    destino.mkdir(exist_ok=True)
    salida = destino / f"tanda-{tanda[0]['id']}.jpg"
    lienzo.save(salida, quality=80)
    print(f"Quedan {len(sin)} por etiquetar. Mosaico con {len(tanda)}: {salida}")
    for n, t in enumerate(tanda, 1):
        extra = f"{t.get('duracion', 0)} s" if t.get("tipo") == "video" else "foto"
        print(f"  {n} · id {t['id']} · {t['ruta']} · {extra} · {t.get('orientacion', '?')}"
              + (f" · carpeta sugiere «{t['inmueble_sugerido']}»" if t.get("inmueble_sugerido") else ""))


def guardar(carpeta, archivo):
    cat = comun.cargar_catalogo(carpeta)
    with open(archivo, encoding="utf-8") as f:
        nuevas = json.load(f)
    if isinstance(nuevas, dict):
        nuevas = nuevas.get("etiquetas", [])
    por_id = {t["id"]: t for t in cat["tomas"]}
    temas = set(cat["temas"])
    hechas, errores = 0, []
    for e in nuevas:
        t = por_id.get(e.get("id"))
        if not t:
            errores.append(f"id {e.get('id')}: no está en el catálogo")
            continue
        if e.get("tema") and e["tema"] not in temas:
            errores.append(f"id {e['id']}: el tema «{e['tema']}» no está en la lista (usa uno de temas.txt o añádelo allí)")
            continue
        if e.get("plano") and e["plano"] not in comun.TIPOS_PLANO:
            errores.append(f"id {e['id']}: el plano «{e['plano']}» no vale ({', '.join(comun.TIPOS_PLANO)})")
            continue
        if "calidad" in e and e["calidad"] not in ("", None):
            try:
                cal = int(e["calidad"])
                if not 1 <= cal <= 5:
                    raise ValueError
                e["calidad"] = cal
            except (TypeError, ValueError):
                errores.append(f"id {e['id']}: la calidad tiene que ser de 1 a 5")
                continue
        for campo in ("tema", "inmueble", "calidad", "plano", "descripcion"):
            if campo in e:
                t[campo] = e[campo]
        hechas += 1
    comun.guardar_catalogo(carpeta, cat)
    quedan = sum(1 for t in cat["tomas"] if not t.get("tema") and not (t.get("duplicado_de") or t.get("inservible")))
    print(f"Guardadas {hechas} etiquetas. Quedan {quedan} por etiquetar.")
    for err in errores:
        print("  ERROR", err)
    if errores:
        sys.exit(1)


def resumen(carpeta):
    cat = comun.cargar_catalogo(carpeta)
    buenas = [t for t in cat["tomas"] if not (t.get("duplicado_de") or t.get("inservible"))]
    print(f"{len(cat['tomas'])} archivos · {len(buenas)} útiles")
    print("\nPor tema:")
    for tema, n in Counter(t.get("tema") or "(sin etiquetar)" for t in buenas).most_common():
        print(f"  {tema}: {n}")
    print("\nPor inmueble o zona:")
    for inm, n in Counter(t.get("inmueble") or "(sin inmueble)" for t in buenas).most_common():
        print(f"  {inm}: {n}")
    malas = [t for t in cat["tomas"] if t.get("duplicado_de") or t.get("inservible")]
    if malas:
        print("\nPara revisar (duplicados o inservibles):")
        for t in malas:
            print(f"  {t['ruta']}: {', '.join(t.get('motivos', []))}")


def main():
    p = argparse.ArgumentParser(description="Etiquetado del catálogo por tandas.")
    sub = p.add_subparsers(dest="orden", required=True)
    a = sub.add_parser("pendientes")
    a.add_argument("carpeta")
    a.add_argument("--lote", type=int, default=20)
    a.add_argument("--todas", action="store_true", help="incluye duplicados e inservibles")
    m = sub.add_parser("mosaico")
    m.add_argument("carpeta")
    m.add_argument("--lote", type=int, default=8)
    m.add_argument("--todas", action="store_true")
    b = sub.add_parser("guardar")
    b.add_argument("carpeta")
    b.add_argument("archivo")
    c = sub.add_parser("resumen")
    c.add_argument("carpeta")
    args = p.parse_args()
    carpeta = Path(args.carpeta).expanduser().resolve()
    if args.orden == "pendientes":
        pendientes(carpeta, args.lote, args.todas)
    elif args.orden == "mosaico":
        mosaico(carpeta, args.lote, args.todas)
    elif args.orden == "guardar":
        guardar(carpeta, args.archivo)
    else:
        resumen(carpeta)


if __name__ == "__main__":
    main()
