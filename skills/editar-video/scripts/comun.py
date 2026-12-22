"""Funciones compartidas por los scripts de la skill editar-video.

Solo usa la biblioteca estándar de Python (y numpy donde se indica).
Funciona en Mac y en Windows: rutas con pathlib y ffmpeg llamado con una lista de argumentos.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import estilo as tu

# Lo que cambia con el ritmo que elegiste (pausas en segundos)
PAUSAS = {"tranquilo": (0.9, 0.45), "medio": (0.7, 0.3), "rapido": (0.45, 0.14)}


def avisar(msg: str) -> None:
    print(msg, flush=True)


def fallar(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr, flush=True)
    sys.exit(1)


def herramienta(nombre: str) -> str:
    ruta = shutil.which(nombre)
    if not ruta:
        fallar(f"No encuentro «{nombre}». Instálalo (ver el paso 1 de la skill) y vuelve a probar.")
    return ruta


def ejecutar(args: list, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """Ejecuta un programa sin pasar por la consola (sin problemas de espacios ni comillas)."""
    args = [str(a) for a in args]
    if args[0] in ("ffmpeg", "ffprobe"):
        args[0] = herramienta(args[0])
        if Path(args[0]).stem == "ffmpeg" and "-nostdin" not in args:
            args.insert(1, "-nostdin")
    res = subprocess.run(args, cwd=str(cwd) if cwd else None, capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    if res.returncode != 0:
        cola = (res.stderr or "").strip().splitlines()[-15:]
        fallar("Falló: " + " ".join(args[:3]) + " …\n" + "\n".join(cola))
    return res


def info_video(video: Path) -> dict:
    """Ancho, alto (ya girado), fps, duración y canales de audio de un vídeo."""
    res = ejecutar(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", video])
    datos = json.loads(res.stdout)
    v = next((s for s in datos["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in datos["streams"] if s.get("codec_type") == "audio"), None)
    if v is None:
        fallar(f"{video} no tiene imagen de vídeo.")
    ancho, alto = int(v["width"]), int(v["height"])
    giro = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            giro = int(float(sd["rotation"]))
    if "rotate" in (v.get("tags") or {}):
        giro = int(float(v["tags"]["rotate"]))
    if abs(giro) % 180 == 90:
        ancho, alto = alto, ancho
    def leer_fps(campo: str) -> float:
        try:
            f = float(Fraction(v.get(campo, "0/0")))
        except (ValueError, ZeroDivisionError):
            return 0.0
        return f if 5 <= f <= 121 else 0.0

    nominal, media = leer_fps("r_frame_rate"), leer_fps("avg_frame_rate")
    # La nominal si es razonable; en vídeos de móvil con velocidad variable, la media.
    fps = nominal if nominal and (not media or abs(nominal - media) / media < 0.05) else (media or nominal or 30.0)
    # Redondea fps raros de móvil (29.97 → 30000/1001, 59.94 …) a un valor estándar
    estandar = [Fraction(24000, 1001), Fraction(24), Fraction(25), Fraction(30000, 1001), Fraction(30),
                Fraction(50), Fraction(60000, 1001), Fraction(60)]
    fps = min(estandar, key=lambda x: abs(float(x) - fps))
    duracion = float(datos.get("format", {}).get("duration") or v.get("duration") or 0)
    return {
        "ancho": ancho,
        "alto": alto,
        "fps": fps,
        "duracion": duracion,
        "canales": int(a.get("channels", 2)) if a else 0,
        "audio": a is not None,
    }


def duraciones(video: Path) -> tuple[float, float]:
    """Duración real de la pista de vídeo y de la de audio (en segundos)."""
    res = ejecutar(["ffprobe", "-v", "error", "-show_streams", "-of", "json", video])
    dv = da = 0.0
    for s in json.loads(res.stdout)["streams"]:
        if s.get("codec_type") == "video":
            dv = float(s.get("duration") or 0)
        elif s.get("codec_type") == "audio":
            da = float(s.get("duration") or 0)
    return dv, da


def leer_estilo() -> dict:
    """Lo que necesitan los cortes, sacado de tu mi-estilo-video.json. Sin estilo guardado, para."""
    e = tu.cargar()
    edicion = e.get("edicion") or {}
    detectar, dejar = PAUSAS[e["ritmo"]]
    return {"pausa_detectar": edicion.get("pausa_detectar", detectar), "pausa_maxima": edicion.get("pausa_maxima", dejar),
            "coletillas": edicion.get("coletillas") or [], "correcciones": edicion.get("correcciones") or {},
            "duracion_reel": edicion.get("duracion_reel") or [20, 45]}


def correcciones(estilo: dict) -> list[tuple[str, str]]:
    """{"ideal ista": "Idealista"} → [("ideal ista", "Idealista")]"""
    return [(mal.lower(), bien) for mal, bien in estilo["correcciones"].items()]


def tiempo(seg: float) -> str:
    seg = max(0.0, seg)
    m, s = divmod(seg, 60)
    h, m = divmod(int(m), 60)
    if h:
        return f"{h}:{m:02d}:{s:04.1f}".replace(".", ",")
    return f"{m:02d}:{s:04.1f}".replace(".", ",")


def leer_json(ruta: Path) -> dict:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except FileNotFoundError:
        fallar(f"No existe {ruta}")
    except json.JSONDecodeError as e:
        fallar(f"{ruta} no es un JSON válido (línea {e.lineno}): {e.msg}")


def guardar_json(ruta: Path, datos) -> None:
    Path(ruta).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


def audio_16k(video: Path, carpeta: Path) -> Path:
    """Saca el audio a WAV mono 16 kHz (lo usan la transcripción y el ajuste de silencios)."""
    wav = carpeta / "audio16k.wav"
    if not wav.exists() or wav.stat().st_mtime < video.stat().st_mtime:
        ejecutar(["ffmpeg", "-y", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000",
                  "-c:a", "pcm_s16le", wav])
    return wav
