"""Prepara un montaje de Remotion con tu vídeo y tu estilo. No toca el original.

Uso:
    python crear.py VIDEO [--formato 9:16] [--carpeta RUTA]     crea remotion-<nombre>/ al lado del vídeo
    python crear.py --medio ARCHIVO --en CARPETA                añade otra toma, foto o música al montaje
    python crear.py --trozo EN DURA --en CARPETA                saca trozo.mov, para recortar a la persona
    python crear.py --persona --en CARPETA                      une trozo.mov y alfa/ en public/persona.webm

Si al lado del vídeo está <vídeo>.palabras.json (lo deja la skill «editar-video»), los subtítulos salen solos.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import estilo as tu

AQUI = Path(__file__).resolve().parent.parent
VIDEOS = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
FPS = 30
FORMATOS = ("9:16", "4:5", "1:1", "16:9")


def correr(args: list) -> str:
    if not shutil.which(args[0]):
        tu.fallar(f"Falta «{args[0]}». Pasa antes equipo.py.")
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, errors="replace")
    if r.returncode:
        tu.fallar(f"No puedo con ese archivo:\n{r.stderr[-700:]}")
    return r.stdout


def info(v: Path) -> dict:
    d = json.loads(correr(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", v]))
    s = next((x for x in d["streams"] if x["codec_type"] == "video"), None)
    return {"dura": float(d["format"].get("duration") or 0), "codec": (s or {}).get("codec_name"), "pix": (s or {}).get("pix_fmt"),
            "ancho": (s or {}).get("width"), "alto": (s or {}).get("height")}


def limpio(nombre: str) -> str:
    """Nombre sin espacios ni tildes: así no falla en ningún ordenador."""
    import unicodedata
    n = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9._-]+", "-", n).strip("-") or "archivo"


def meter(origen: Path, public: Path) -> str:
    """Copia un archivo a public/. Los vídeos que el navegador no sabe abrir se convierten en la copia."""
    if not origen.exists():
        tu.fallar(f"No existe {origen}")
    nombre = limpio(origen.name)
    if origen.suffix.lower() in VIDEOS:
        i = info(origen)
        if i["codec"] != "h264" or i["pix"] not in ("yuv420p", "yuvj420p") or origen.suffix.lower() not in (".mp4", ".mov"):
            nombre = Path(nombre).stem + ".mp4"
            print(f"  Convierto la copia de {origen.name} para que se pueda ver al montar…", flush=True)
            correr(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", origen, "-c:v", "libx264", "-crf", "15", "-preset", "fast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", public / nombre])
            return nombre
    shutil.copy2(origen, public / nombre)
    return nombre


def escribir(ruta: Path, datos) -> None:
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def corregir(palabras: list, pares: dict) -> list:
    """Cambia las palabras sueltas que el ordenador oye mal, según tu estilo."""
    n = lambda s: re.sub(r"[^\w]", "", s.lower())
    mapa = {n(m): b for m, b in pares.items() if " " not in m.strip()}
    for p in palabras:
        if n(p["p"]) in mapa:
            p["p"] = re.sub(r"[\w]+(?:[^\w\s]+[\w]+)*", lambda _: mapa[n(p["p"])], p["p"], count=1)
    return palabras


def crear(video: Path, formato: str | None, carpeta: Path | None) -> None:
    e = tu.cargar()
    if not video.exists():
        tu.fallar(f"No existe {video}")
    i = info(video)
    if not i["codec"]:
        tu.fallar("Ese archivo no tiene imagen.")
    destino = carpeta or video.parent / f"remotion-{limpio(video.stem)}"
    if (destino / "plan.json").exists():
        tu.fallar(f"Ya hay un montaje en {destino}. Ábrelo o elige otra carpeta con --carpeta.")
    shutil.copytree(AQUI / "plantilla", destino, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules", ".DS_Store"))
    public = destino / "public"
    (public / "letras").mkdir(parents=True, exist_ok=True)
    nombre = meter(video, public)
    archivos = {}
    for cual in ("titulos", "texto"):
        f = tu.ruta_fuente(e["fuentes"][cual])
        shutil.copy2(f, public / "letras" / limpio(f.name))
        archivos[cual] = f"letras/{limpio(f.name)}"
    escribir(destino / "estilo.json", {**{k: e.get(k) for k in ("familia", "mezcla", "colores", "textos", "ritmo", "transicion", "sello")}, "archivos": archivos})
    datos = video.with_suffix(".palabras.json")
    ps = json.loads(datos.read_text(encoding="utf-8"))["palabras"] if datos.exists() else []
    ps = corregir([{"p": p["p"], "i": p["i"], "f": p["f"]} for p in ps], (e.get("edicion") or {}).get("correcciones") or {})
    escribir(destino / "palabras.json", {"archivo": nombre, "palabras": ps})
    if not formato:
        r = i["ancho"] / i["alto"]
        formato = min(FORMATOS, key=lambda x: abs(int(x.split(":")[0]) / int(x.split(":")[1]) - r))
    m = e.get("musica") or {}
    plan = {"formato": formato, "camara": [1, 1.05], "tomas": [{"archivo": nombre, "desde": 0, "hasta": round(i["dura"], 2)}],
            "encima": [], "piezas": [], "sin_subtitulos": []}
    if m.get("usar") and m.get("archivo") and Path(m["archivo"]).expanduser().exists():
        plan["musica"] = {"archivo": meter(Path(m["archivo"]).expanduser(), public), "volumen": round(10 ** (m.get("volumen_db", -20) / 20), 3)}
    escribir(destino / "plan.json", plan)
    print(f"Montaje listo: {destino}\n  {formato} · {i['dura']:.1f} s · {len(ps)} palabras para los subtítulos" + ("" if ps else " (pasa antes por «editar-video» si los quieres)"))
    print(f"Ahora, dentro de esa carpeta:\n  npm install        una vez por montaje\n  npm run estudio    abre la mesa de montaje en el navegador")


def trozo(en: float, dura: float, destino: Path) -> None:
    """Saca del montaje el trozo exacto que se ve entre EN y EN + DURA. Tiene que caber en una sola toma."""
    t0 = 0.0
    for t in json.loads((destino / "plan.json").read_text(encoding="utf-8"))["tomas"]:
        largo = max(1, round((t["hasta"] - t["desde"]) * FPS)) / FPS
        if t0 - 0.01 <= en and en + dura <= t0 + largo + 0.01:
            correr(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", f"{t['desde'] + en - t0:.4f}", "-i", destino / "public" / t["archivo"], "-t", f"{dura:.4f}",
                    "-an", "-vf", f"fps={FPS}", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", destino / "trozo.mov"])
            escribir(destino / "trozo.json", {"en": en, "dura": dura})
            print(f"Listo: {destino / 'trozo.mov'}\nAhora recórtalo con recortar_persona.py (skill «video-premium») en la carpeta {destino / 'alfa'}")
            return
        t0 += largo
    tu.fallar("Ese trozo pisa dos tomas o se sale del montaje. Elige uno que quepa en una sola toma.")


def persona(destino: Path) -> None:
    trozo, alfa = destino / "trozo.mov", destino / "alfa"
    if not trozo.exists():
        tu.fallar("Falta trozo.mov. Sácalo antes con --trozo EN DURA.")
    if not any(alfa.glob("*.png")):
        tu.fallar(f"No hay recortes en {alfa}. Los hace recortar_persona.py, de la skill «video-premium».")
    fps = json.loads(correr(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "json", trozo]))["streams"][0]["r_frame_rate"]
    primero = min(int(p.stem) for p in alfa.glob("*.png"))
    salida = destino / "public" / "persona.webm"
    d = json.loads((destino / "trozo.json").read_text(encoding="utf-8"))
    correr(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", trozo, "-framerate", fps, "-start_number", primero, "-i", alfa / "%05d.png",
            "-filter_complex", "[1:v]format=gray[a];[0:v]format=yuv420p[v];[v][a]alphamerge,format=yuva420p[o]",
            "-map", "[o]", "-an", "-c:v", "libvpx-vp9", "-crf", "18", "-b:v", "0", "-row-mt", "1", "-cpu-used", "4", "-auto-alt-ref", "0", salida])
    print(f"Persona recortada: {salida}\nApúntala en plan.json:  \"persona\": {{\"archivo\": \"persona.webm\", \"en\": {d['en']:g}, \"dura\": {d['dura']:g}}}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?")
    ap.add_argument("--formato", choices=FORMATOS)
    ap.add_argument("--carpeta")
    ap.add_argument("--medio")
    ap.add_argument("--trozo", nargs=2, type=float, metavar=("EN", "DURA"))
    ap.add_argument("--persona", action="store_true")
    ap.add_argument("--en")
    a = ap.parse_args()
    ruta = lambda x: Path(x).expanduser().resolve()
    if a.medio or a.persona or a.trozo:
        if not a.en or not (ruta(a.en) / "plan.json").exists():
            tu.fallar("Di en qué montaje va con --en CARPETA (la que tiene plan.json).")
        if a.medio:
            print(f"Ya está en el montaje. En plan.json se llama: {meter(ruta(a.medio), ruta(a.en) / 'public')}")
        elif a.trozo:
            trozo(*a.trozo, ruta(a.en))
        else:
            persona(ruta(a.en))
    elif a.video:
        crear(ruta(a.video), a.formato, ruta(a.carpeta) if a.carpeta else None)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
