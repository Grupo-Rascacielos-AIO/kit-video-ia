"""Corta y une los tramos de cortes-final.json sin desfase entre imagen y voz.

Uso:
    python montar.py CARPETA/cortes-final.json [--salida montado.mp4] [--prueba 30]

  --prueba 30   monta solo los primeros 30 segundos (para enseñarlos antes de hacer el vídeo entero)

Cómo evita el desfase: cada tramo se corta a fotograma exacto y se vuelve a codificar igual que los demás;
el audio de cada tramo se recorta a la muestra para que dure EXACTAMENTE lo mismo que su imagen.
Así no se acumula ni una centésima de retraso aunque haya cientos de cortes.
La voz va tal cual (sin compresor ni normalización); solo un fundido de 8 ms en cada unión para que no haga «clic».

Deja junto al vídeo un archivo <salida>.palabras.json con las palabras retimadas (lo usa subtitulos.py).
Si en cortes-final.json pone "formato": "9:16", saca un vertical 1080x1920 recortado alrededor de "centro_x".
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np

from comun import avisar, duraciones, ejecutar, fallar, guardar_json, herramienta, info_video, leer_json, tiempo

FUNDIDO = 0.008  # segundos


def filtro_imagen(info: dict, formato: str, centro_x: float) -> tuple[str, int, int]:
    an, al = info["ancho"], info["alto"]
    if formato == "9:16":
        if al >= an:  # ya es vertical: no se recorta salvo que sobre por los lados
            ancho_rec = min(an, round(al * 9 / 16))
            alto_rec = round(ancho_rec * 16 / 9) if ancho_rec < an else min(al, round(an * 16 / 9))
        else:
            alto_rec = al
            ancho_rec = round(al * 9 / 16)
        ancho_rec -= ancho_rec % 2
        alto_rec -= alto_rec % 2
        x = int(round(centro_x * an - ancho_rec / 2))
        x = max(0, min(an - ancho_rec, x))
        y = max(0, (al - alto_rec) // 2)
        return f"crop={ancho_rec}:{alto_rec}:{x}:{y},scale=1080:1920:flags=lanczos,setsar=1", 1080, 1920
    an2, al2 = an - an % 2, al - al % 2
    return f"scale={an2}:{al2},setsar=1", an2, al2


def contar_fotogramas(ruta: Path) -> int:
    res = ejecutar(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                    "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", ruta])
    return int(res.stdout.strip().split(",")[0])


def leer_audio(video: Path, ini: float, dur: float, sr: int, canales: int) -> np.ndarray:
    args = [herramienta("ffmpeg"), "-nostdin", "-v", "error", "-ss", f"{ini:.6f}", "-i", str(video),
            "-t", f"{dur + 0.2:.6f}", "-vn", "-ac", str(canales), "-ar", str(sr), "-f", "s16le", "-"]
    res = subprocess.run(args, capture_output=True)
    if res.returncode != 0:
        fallar("No pude leer el audio: " + res.stderr.decode("utf-8", "replace")[-500:])
    return np.frombuffer(res.stdout, dtype=np.int16).reshape(-1, canales)


def main() -> None:
    ap = argparse.ArgumentParser(description="Monta el vídeo a partir de cortes-final.json.")
    ap.add_argument("cortes")
    ap.add_argument("--salida")
    ap.add_argument("--prueba", type=float, default=0, help="segundos de prueba (0 = vídeo entero)")
    ap.add_argument("--calidad", type=int, default=18, help="CRF de H.264: 18 muy buena, 23 normal")
    args = ap.parse_args()

    ruta = Path(args.cortes).expanduser().resolve()
    carpeta = ruta.parent
    cortes = leer_json(ruta)
    video = Path(cortes["video"])
    if not video.exists():
        fallar(f"No encuentro el vídeo original: {video}")
    tramos = [list(map(float, t)) for t in cortes["tramos"]]
    if not tramos:
        fallar("cortes-final.json no tiene tramos.")
    nombre = args.salida or cortes.get("salida") or "montado.mp4"
    if args.prueba:
        nombre = Path(nombre).stem + "-prueba.mp4"
        recorte, acumulado = [], 0.0
        for a, b in tramos:
            if acumulado >= args.prueba:
                break
            b = min(b, a + (args.prueba - acumulado))
            recorte.append([a, b])
            acumulado += b - a
        tramos = recorte
    salida = (carpeta / nombre).resolve()
    if salida == video.resolve():
        fallar("La salida no puede llamarse igual que el vídeo original.")

    info = info_video(video)
    fps: Fraction = info["fps"]
    vf, ancho, alto = filtro_imagen(info, cortes.get("formato", "original"), float(cortes.get("centro_x", 0.5)))
    sr = 48000
    canales = min(max(info["canales"], 1), 2)
    tmp = carpeta / "_trozos"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()

    avisar(f"Montando {len(tramos)} trozos → {salida.name} ({ancho}x{alto}, {float(fps):.3f} fps)…")
    lista, audio_total, mapa, desplaz = [], [], [], 0.0
    for k, (a, b) in enumerate(tramos):
        ini = round(a * fps) / fps                 # se encaja en la rejilla de fotogramas
        n = max(1, round((b - a) * fps))
        trozo = tmp / f"t{k:04d}.mp4"
        ejecutar(["ffmpeg", "-y", "-v", "error", "-ss", f"{float(ini):.6f}", "-i", video, "-an",
                  "-vf", f"fps={fps},{vf},format=yuv420p", "-frames:v", str(n),
                  "-c:v", "libx264", "-preset", "fast", "-crf", str(args.calidad),
                  "-video_track_timescale", str(fps.numerator * 1000 if fps.denominator == 1 else fps.numerator),
                  trozo])
        n_real = contar_fotogramas(trozo)
        dur = n_real / fps
        muestras = round(float(dur) * sr)
        if info["audio"]:
            pcm = leer_audio(video, float(ini), float(dur), sr, canales)[:muestras].astype(np.float32)
            if len(pcm) < muestras:
                pcm = np.vstack([pcm, np.zeros((muestras - len(pcm), canales), np.float32)])
            f = min(int(FUNDIDO * sr), len(pcm) // 2)
            if f > 0:
                rampa = np.linspace(0, 1, f, dtype=np.float32)[:, None]
                pcm[:f] *= rampa
                pcm[-f:] *= rampa[::-1]
            audio_total.append(pcm.astype(np.int16))
        lista.append(f"file '{trozo.name}'")
        mapa.append({"orig_ini": float(ini), "dur": float(dur), "nuevo_ini": desplaz})
        desplaz += float(dur)
        if (k + 1) % 20 == 0:
            avisar(f"  … {k + 1}/{len(tramos)} trozos")

    (tmp / "lista.txt").write_text("\n".join(lista) + "\n", encoding="utf-8")
    args_mux = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", tmp / "lista.txt"]
    if audio_total:
        wav = tmp / "audio.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(canales)
            w.setsampwidth(2)
            w.setframerate(sr)
            for bloque in audio_total:
                w.writeframes(bloque.tobytes())
        args_mux += ["-i", wav, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    args_mux += ["-c:v", "copy", "-movflags", "+faststart", salida]
    ejecutar(args_mux)

    # Palabras retimadas al vídeo montado (para los subtítulos)
    trans_ruta = carpeta / "transcripcion.json"
    if trans_ruta.exists():
        trans = json.loads(trans_ruta.read_text(encoding="utf-8"))
        nuevas = []
        for seg in trans["segmentos"]:
            for p in seg["palabras"]:
                medio = (p["i"] + p["f"]) / 2
                for m in mapa:
                    if m["orig_ini"] <= medio < m["orig_ini"] + m["dur"]:
                        off = m["nuevo_ini"] - m["orig_ini"]
                        i = max(p["i"] + off, m["nuevo_ini"])
                        f = min(p["f"] + off, m["nuevo_ini"] + m["dur"])
                        nuevas.append({"p": p["p"], "i": round(i, 3), "f": round(f, 3)})
                        break
        guardar_json(salida.with_suffix(".palabras.json"), {"video": str(salida), "palabras": nuevas})

    shutil.rmtree(tmp, ignore_errors=True)
    dv, da = duraciones(salida)
    avisar(f"Listo: {salida}")
    avisar(f"Duración {tiempo(dv)} · imagen {dv:.3f} s · sonido {da:.3f} s · diferencia {abs(dv - da) * 1000:.0f} ms")
    if abs(dv - da) > 0.1:
        avisar("AVISO: imagen y sonido difieren más de 0,1 s. Revisa el resultado.")


if __name__ == "__main__":
    main()
