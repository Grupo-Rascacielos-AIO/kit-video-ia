"""Transcribe un vídeo con marcas de tiempo por palabra.

Uso:
    python transcribir.py VIDEO [--rapido] [--modelo large-v3-turbo] [--carpeta RUTA]

Crea (o reutiliza) la carpeta edicion-<nombre>/ junto al vídeo y deja dentro:
    transcripcion.json  todas las frases y palabras con su inicio y su fin (en segundos)
    texto.txt           la transcripción legible, una frase por línea, con tiempos y silencios
    palabras.txt        una palabra por línea con su número, inicio y fin (para cortar con precisión)
    audio16k.wav        el audio en mono (lo reutiliza silencios.py)

El vídeo original no se toca nunca.
"""
from __future__ import annotations

import argparse
import os
import time
import warnings
from pathlib import Path

from comun import (audio_16k, avisar, correcciones, fallar, guardar_json, info_video, leer_estilo, tiempo)


def main() -> None:
    ap = argparse.ArgumentParser(description="Transcribe un vídeo con tiempos por palabra.")
    ap.add_argument("video")
    ap.add_argument("--modelo", default="large-v3-turbo",
                    help="large-v3-turbo (bueno, por defecto) o small (rápido, para ordenadores lentos)")
    ap.add_argument("--rapido", action="store_true", help="atajo de --modelo small")
    ap.add_argument("--carpeta", help="carpeta de trabajo (por defecto edicion-<nombre> junto al vídeo)")
    ap.add_argument("--idioma", default="es")
    args = ap.parse_args()

    estilo = leer_estilo()  # sin tu estilo guardado no se empieza
    video = Path(args.video).expanduser().resolve()
    if not video.exists():
        fallar(f"No existe el vídeo {video}")
    carpeta = Path(args.carpeta).expanduser().resolve() if args.carpeta else video.parent / f"edicion-{video.stem}"
    carpeta.mkdir(parents=True, exist_ok=True)
    modelo_nombre = "small" if args.rapido else args.modelo

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        fallar("Falta faster-whisper. Instálalo en el entorno de vídeo: pip install faster-whisper")

    warnings.filterwarnings("ignore", category=RuntimeWarning)  # avisos inofensivos de numpy
    info = info_video(video)
    if not info["audio"]:
        fallar("El vídeo no tiene sonido: no hay nada que transcribir.")
    avisar(f"Vídeo: {video.name} · {tiempo(info['duracion'])} · {info['ancho']}x{info['alto']} · {float(info['fps']):.2f} fps")
    wav = audio_16k(video, carpeta)

    # Palabras que Whisper suele escribir mal: se las «sugerimos» para que acierte más.
    pistas = ", ".join(sorted({bien for _, bien in correcciones(estilo)})) or None

    avisar(f"Cargando el modelo {modelo_nombre} (la primera vez se descarga, puede tardar unos minutos)…")
    t0 = time.time()
    hilos = max(1, min(8, (os.cpu_count() or 4) - 1))  # varios núcleos (más de 8 no acelera)
    try:
        modelo = WhisperModel(modelo_nombre, device="auto", compute_type="auto", cpu_threads=hilos)
    except Exception:
        modelo = WhisperModel(modelo_nombre, device="cpu", compute_type="int8", cpu_threads=hilos)

    import wave
    import numpy as np
    with wave.open(str(wav), "rb") as w:  # se lee aquí: así no depende de la versión de otras librerías
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    segmentos, _ = modelo.transcribe(
        audio,
        language=args.idioma,
        word_timestamps=True,
        condition_on_previous_text=False,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
        hotwords=pistas,
        beam_size=5,
    )

    datos = {"video": str(video), "duracion": info["duracion"], "modelo": modelo_nombre, "segmentos": []}
    n = 0
    siguiente_aviso = 60.0
    for seg in segmentos:
        palabras = []
        for w in seg.words or []:
            texto = w.word.strip()
            if not texto:
                continue
            palabras.append({"n": n, "p": texto, "i": round(w.start, 3), "f": round(w.end, 3),
                             "prob": round(w.probability, 2)})
            n += 1
        if not palabras:
            continue
        datos["segmentos"].append({"i": round(seg.start, 3), "f": round(seg.end, 3),
                                   "texto": seg.text.strip(), "palabras": palabras})
        if seg.end >= siguiente_aviso:
            pasado = time.time() - t0
            falta = pasado / seg.end * (info["duracion"] - seg.end)
            avisar(f"  … {tiempo(seg.end)} de {tiempo(info['duracion'])} · faltan unos {falta / 60:.0f} min")
            siguiente_aviso += 60.0

    guardar_json(carpeta / "transcripcion.json", datos)
    escribir_textos(datos, carpeta)
    seg_total = time.time() - t0
    avisar(f"Hecho en {seg_total:.0f} s ({seg_total / max(info['duracion'], 1):.2f} × la duración del vídeo). "
           f"{n} palabras.")
    avisar(f"Carpeta de trabajo: {carpeta}")


def escribir_textos(datos: dict, carpeta: Path) -> None:
    lineas = [
        "# Transcripción. Cada línea: [inicio – fin] (palabras pN–pM) texto",
        "# Los números pN sirven para cortar en cortes.json con {\"palabras\": [N, M]}.",
        "# Las palabras con (?) Whisper no las tiene claras: revisa si están bien escritas.",
        "",
    ]
    anterior = 0.0
    for seg in datos["segmentos"]:
        ps = seg["palabras"]
        hueco = ps[0]["i"] - anterior
        if hueco >= 1.0:
            lineas.append(f"            · · · silencio de {hueco:.1f} s".replace(".", ","))
        texto = " ".join(p["p"] + ("(?)" if p["prob"] < 0.4 else "") for p in ps)
        lineas.append(f"[{tiempo(ps[0]['i'])} – {tiempo(ps[-1]['f'])}] (p{ps[0]['n']}–p{ps[-1]['n']}) {texto}")
        anterior = ps[-1]["f"]
    (carpeta / "texto.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")

    filas = ["# n\tinicio\tfin\tpalabra\t(probabilidad)"]
    for seg in datos["segmentos"]:
        for p in seg["palabras"]:
            filas.append(f"p{p['n']}\t{p['i']:.2f}\t{p['f']:.2f}\t{p['p']}\t{p['prob']:.2f}")
    (carpeta / "palabras.txt").write_text("\n".join(filas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
