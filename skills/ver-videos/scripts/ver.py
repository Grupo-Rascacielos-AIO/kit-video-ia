"""Prepara un vídeo para que la IA pueda verlo y escucharlo: fotogramas con su segundo, cortes, texto hablado y silencios.

Uso:
    python ver.py VIDEO                        un archivo de tu ordenador
    python ver.py https://…                    un vídeo público (necesita yt-dlp)
    python ver.py VIDEO --desde 60 --hasta 90  solo un trozo, con más detalle
    python ver.py VIDEO --cada 0.5             un fotograma cada medio segundo
    python ver.py VIDEO --mudo                 sin pasar la voz a texto (más rápido)

Deja una carpeta ver-<nombre>/ con:
    hoja-01.jpg, hoja-02.jpg…   fotogramas en orden, cada uno con su segundo escrito
    ficha.md                    duración, cortes, ritmo, silencios y lo que se dice, segundo a segundo
Todo pasa en tu ordenador: no se sube nada. El vídeo original no se toca.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

POR_HOJA, MAX_HOJAS = 20, 8


def fallar(m: str) -> None:
    sys.exit(f"ERROR: {m}")


def correr(args: list, permitir: bool = False) -> subprocess.CompletedProcess:
    if not shutil.which(str(args[0])) and not Path(str(args[0])).exists():
        fallar(f"Falta «{args[0]}». Mira el paso 1 de la skill.")
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, errors="replace")
    if r.returncode and not permitir:
        fallar(f"No puedo leer ese vídeo.\n{(r.stderr or '')[-600:]}")
    return r


def hora(s: float) -> str:
    return f"{int(s // 60)}:{s % 60:04.1f}".replace(".", ",")


def limpio(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_-]+", "-", t).strip("-")[:50] or "video"


def bajar(url: str, sitio: Path) -> Path:
    """Baja un vídeo público para estudiarlo. Sin contraseñas ni la sesión de nadie."""
    base = [shutil.which("yt-dlp")] if shutil.which("yt-dlp") else [sys.executable, "-m", "yt_dlp"]
    r = correr([*base, "--ignore-config", "--no-playlist", "--max-filesize", "1500M", "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
                "-o", sitio / "%(id).40B.%(ext)s", "--", url], permitir=True)
    v = sorted((f for f in sitio.iterdir() if f.suffix in (".mp4", ".mkv", ".webm", ".mov")), key=lambda f: -f.stat().st_size)
    if r.returncode or not v:
        fallar("No he podido abrir ese enlace. Puede ser privado, pedir sesión o que falte yt-dlp. Descárgalo tú desde la app y dame el archivo.\n" + (r.stderr or "")[-300:])
    return v[0]


def letra(tam: int):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=tam)
    except TypeError:
        return ImageFont.load_default()


def hojas(v: Path, ini: float, dura: float, cada: float, vertical: bool, carpeta: Path) -> int:
    from PIL import Image, ImageDraw
    with tempfile.TemporaryDirectory() as t:
        correr(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", f"{ini:.3f}", "-t", f"{dura:.3f}", "-i", v,
                "-vf", f"fps={1 / cada:.6f}:round=up,scale={240 if vertical else 384}:-2", "-q:v", "3", Path(t) / "%05d.jpg"])
        fotos = sorted(Path(t).glob("*.jpg"))
        if not fotos:
            fallar("No he sacado ningún fotograma.")
        col, f = (5 if vertical else 4), letra(20)
        for h in range(0, len(fotos), POR_HOJA):
            grupo = [Image.open(x).convert("RGB") for x in fotos[h:h + POR_HOJA]]
            w, a = grupo[0].size
            hoja = Image.new("RGB", (col * (w + 8) + 8, -(-len(grupo) // col) * (a + 38) + 8), "white")
            d = ImageDraw.Draw(hoja)
            for k, g in enumerate(grupo):
                x, y = 8 + k % col * (w + 8), 8 + k // col * (a + 38)
                d.text((x + 2, y + 3), hora(ini + (h + k) * cada), font=f, fill="black")
                hoja.paste(g, (x, y + 28))
            hoja.save(carpeta / f"hoja-{h // POR_HOJA + 1:02d}.jpg", quality=86)
        return len(fotos)


def cortes(v: Path, ini: float, dura: float) -> list:
    r = correr(["ffmpeg", "-nostdin", "-ss", f"{ini:.3f}", "-t", f"{dura:.3f}", "-i", v, "-vf", "scale=320:-2,select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"])
    todos, salida = [ini + float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)], []
    for c in todos:                                                # un destello no son dos cortes
        if not salida or c - salida[-1] > 0.2:
            salida.append(round(c, 2))
    return salida


def silencios(v: Path, ini: float, dura: float) -> list:
    r = correr(["ffmpeg", "-nostdin", "-ss", f"{ini:.3f}", "-t", f"{dura:.3f}", "-i", v, "-vn", "-af", "silencedetect=n=-35dB:d=0.4", "-f", "null", "-"])
    a = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    b = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [(round(ini + max(0, x), 2), round(ini + (b[k] if k < len(b) else dura), 2)) for k, x in enumerate(a)]


def escuchar(v: Path, ini: float, dura: float, idioma: str | None) -> tuple[list, str]:
    try:
        from faster_whisper import WhisperModel
        import numpy as np
    except ImportError:
        return [], "Falta faster-whisper: no he podido pasar la voz a texto."
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{ini:.3f}", "-t", f"{dura:.3f}", "-i", str(v), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True)
    onda = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    if not len(onda):
        return [], "No hay sonido."
    print("Escuchando lo que se dice (la primera vez descarga el programa de voz)…", flush=True)
    m = WhisperModel("small", device="cpu", compute_type="int8")
    seg, inf = m.transcribe(onda, language=idioma, vad_filter=True, word_timestamps=True, condition_on_previous_text=False)
    frases = [{"i": round(ini + s.words[0].start, 2), "f": round(ini + s.words[-1].end, 2), "t": s.text.strip(), "n": len(s.words)} for s in seg if s.words]
    return frases, "" if frases else "No se oye a nadie hablar."


def ficha(nombre: str, i: dict, ini: float, fin: float, cs: list, sil: list, frases: list, aviso: str, n: int, cada: float) -> str:
    dura = fin - ini
    media = dura / (len(cs) + 1)
    bordes = [ini, *cs, fin]
    planos = [round(b - a, 1) for a, b in zip(bordes, bordes[1:])]
    lin = [f"# Ficha de {nombre}", "", "Lo que hay aquí está medido. Lo que se ve en pantalla, míralo en las hojas.", "", "| Qué | Medida |", "|---|---|",
           f"| Duración | {hora(dura)}" + (f" (trozo de {hora(ini)} a {hora(fin)})" if ini or fin < i["dura"] - 0.1 else "") + " |",
           f"| Tamaño | {i['ancho']}×{i['alto']}, {'vertical' if i['alto'] > i['ancho'] else 'cuadrado' if i['alto'] == i['ancho'] else 'horizontal'} |",
           f"| Fotogramas | {n}, uno cada {cada:g} s |".replace(".", ","),
           f"| Cambios de plano | {len(cs)}, uno cada {media:.1f} s de media |".replace(".", ","),
           f"| Plano más corto y más largo | {min(planos):.1f} s y {max(planos):.1f} s |".replace(".", ","),
           f"| Cambios en los 3 primeros segundos | {sum(c <= ini + 3 for c in cs)} |"]
    if frases:
        hablado = sum(f["f"] - f["i"] for f in frases) or 1
        lin += [f"| Primera palabra | {hora(frases[0]['i'])} |", f"| Velocidad al hablar | {sum(f['n'] for f in frases) / hablado * 60:.0f} palabras por minuto |"]
    lin += [f"| Pausas de más de 0,4 s | {len(sil)}" + (f", en total {sum(b - a for a, b in sil):.1f} s".replace(".", ",") if sil else "") + " |", "",
            "Los cambios de plano salen de un cálculo: un zoom fuerte o un destello puede contar como corte, y un fundido lento puede no contar.", "", "## Segundo a segundo", ""]
    sucesos = [(f["i"], f"**{hora(f['i'])}** · {f['t']}") for f in frases] + [(c, f"**{hora(c)}** · — cambio de plano —") for c in cs] + [(a, f"**{hora(a)}** · (pausa de {b - a:.1f} s)".replace(".", ",")) for a, b in sil if b - a >= 0.8]
    return "\n".join(lin + [f"- {t}" for _, t in sorted(sucesos, key=lambda x: x[0])] + ([f"\n{aviso}"] if aviso else [])) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--desde", type=float, default=0)
    ap.add_argument("--hasta", type=float)
    ap.add_argument("--cada", type=float)
    ap.add_argument("--mudo", action="store_true")
    ap.add_argument("--idioma", help="es, ca, en… Si no lo dices, lo reconoce solo")
    ap.add_argument("--carpeta")
    a = ap.parse_args()
    es_url = urlparse(a.video).scheme in ("http", "https")
    with tempfile.TemporaryDirectory() as t:
        v = bajar(a.video, Path(t)) if es_url else Path(a.video).expanduser().resolve()
        if not v.is_file():
            fallar(f"No existe {v}")
        d = json.loads(correr(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", v]).stdout)
        s = next((x for x in d["streams"] if x["codec_type"] == "video"), None) or fallar("Ese archivo no tiene imagen.")
        giro = abs(int(next((x.get("rotation", 0) for x in s.get("side_data_list", []) if "rotation" in x), 0))) % 180 == 90
        i = {"dura": float(d["format"]["duration"]), "ancho": s["height"] if giro else s["width"], "alto": s["width"] if giro else s["height"]}
        ini, fin = max(0.0, a.desde), min(i["dura"], a.hasta or i["dura"])
        if fin - ini < 0.2:
            fallar("Ese trozo está vacío. Revisa --desde y --hasta.")
        dura = fin - ini
        cada = max(a.cada or (0.5 if dura <= 20 else 1 if dura <= 90 else dura / 100), 0.1, dura / (POR_HOJA * MAX_HOJAS))
        carpeta = Path(a.carpeta).expanduser().resolve() if a.carpeta else (Path.cwd() if es_url else v.parent) / f"ver-{limpio(v.stem)}"
        carpeta.mkdir(parents=True, exist_ok=True)
        sonido = any(x["codec_type"] == "audio" for x in d["streams"])
        n = hojas(v, ini, dura, cada, i["alto"] > i["ancho"], carpeta)
        cs = cortes(v, ini, dura)
        sil = silencios(v, ini, dura) if sonido else []
        frases, aviso = ([], "El vídeo no tiene sonido.") if not sonido else ([], "") if a.mudo else escuchar(v, ini, dura, a.idioma)
        (carpeta / "ficha.md").write_text(ficha(a.video if es_url else v.name, i, ini, fin, cs, sil, frases, aviso, n, round(cada, 2)), encoding="utf-8")
    usadas = -(-n // POR_HOJA)
    print(f"Listo: {carpeta}\n  {usadas} hoja{'s' if usadas != 1 else ''} con {n} fotogramas · {len(cs)} cambios de plano · {len(frases)} frases\nAhora abre TODAS las hojas y ficha.md antes de opinar.")


if __name__ == "__main__":
    main()
