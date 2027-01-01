#!/usr/bin/env python3
"""Pone tomas de recurso encima de un vídeo, a pantalla completa, con la transición y el ritmo de tu estilo.
El audio no se toca.

Uso:
    python poner-tomas.py "<video>" tomas.json                 # crea <video>-con-tomas.mp4
    python poner-tomas.py "<video>" tomas.json --salida final.mp4
    python poner-tomas.py "<video>" tomas.json --comprobar     # solo revisa el tomas.json, no renderiza

Formato de tomas.json (rutas absolutas o relativas a la carpeta del tomas.json):
{
  "tomas": [
    {"en": 3.2, "dura": 3, "archivo": "/ruta/a/cocina.mp4", "desde": 1.0,
     "idea": "«una cocina recién reformada»", "motivo": "cocina, calidad 5, vertical"}
  ]
}
- en:      segundo del vídeo principal en el que empieza la toma
- dura:    cuántos segundos se ve (si no lo pones, lo decide el ritmo de tu estilo)
- desde:   (opcional) segundo de la toma desde el que empezar; por defecto 0
- archivo: vídeo o foto. Las fotos se ven fijas durante «dura».

La toma se escala y se recorta al centro para cubrir todo el cuadro (una toma
horizontal en un vídeo vertical se recorta por los lados). Se usa siempre el
audio del vídeo principal; el sonido de la toma no se oye.

Si junto al vídeo está su <video>.palabras.json (lo deja montar.py de la skill editar-video), lo copia al lado
del vídeo nuevo para poder ponerle los subtítulos después: los tiempos son los mismos.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402
import estilo as tu  # noqa: E402

# Cuánto dura cada toma según el ritmo de tu estilo: (mínimo, normal, máximo) en segundos
DURACION = {"tranquilo": (3.0, 4.0, 6.0), "medio": (1.8, 2.6, 4.0), "rapido": (0.8, 1.4, 2.4)}


def leer_tomas(ruta_json, est):
    datos = json.loads(Path(ruta_json).read_text(encoding="utf-8"))
    lista = datos.get("tomas", []) if isinstance(datos, dict) else datos
    base = Path(ruta_json).resolve().parent
    tomas = []
    for i, t in enumerate(lista, 1):
        archivo = Path(str(t.get("archivo", ""))).expanduser()
        if not archivo.is_absolute():
            archivo = (base / archivo).resolve()
        tomas.append({
            "n": i,
            "archivo": archivo,
            "en": float(t.get("en", 0)),
            "dura": float(t.get("dura", DURACION[est["ritmo"]][1])),
            "desde": float(t.get("desde", 0) or 0),
            "idea": t.get("idea", ""),
        })
    return sorted(tomas, key=lambda x: x["en"])


def fps_texto(v):
    """Fotogramas por segundo como fracción exacta (24/1, 30000/1001…) para no cambiarlos."""
    for clave in ("r_frame_rate", "avg_frame_rate"):
        valor = v.get(clave) or ""
        if 1 <= comun.fps_a_numero(valor) <= 120:
            return valor
    return "30/1"


def info_video(ffprobe, ruta):
    info = comun.ffprobe_json(ffprobe, ruta)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        return None
    ancho, alto = int(v["width"]), int(v["height"])
    if abs(comun.rotacion(v)) in (90, 270):
        ancho, alto = alto, ancho
    try:
        duracion = float(info.get("format", {}).get("duration") or v.get("duration") or 0)
    except ValueError:
        duracion = 0.0
    return {
        "ancho": ancho, "alto": alto, "duracion": duracion,
        "fps": fps_texto(v),
        "audio": any(s.get("codec_type") == "audio" for s in info.get("streams", [])),
        "es_foto": Path(ruta).suffix.lower() in comun.EXT_FOTO,
    }


def comprobar(tomas, principal, ffprobe, est):
    """Revisa el plan y devuelve (avisos, errores)."""
    avisos, errores = [], []
    corta, _, larga = DURACION[est["ritmo"]]
    fin_anterior = -1.0
    orient_p = "vertical" if principal["alto"] > principal["ancho"] else "horizontal"
    for t in tomas:
        etiqueta = f"Toma {t['n']} ({t['archivo'].name}, en {t['en']:.2f} s)"
        if not t["archivo"].exists():
            errores.append(f"{etiqueta}: no existe el archivo")
            continue
        if t["dura"] <= 0:
            errores.append(f"{etiqueta}: «dura» tiene que ser mayor que 0")
            continue
        if t["en"] < 0 or t["en"] >= principal["duracion"]:
            errores.append(f"{etiqueta}: empieza fuera del vídeo (dura {principal['duracion']:.2f} s)")
            continue
        if t["en"] + t["dura"] > principal["duracion"]:
            t["dura"] = round(principal["duracion"] - t["en"], 3)
            avisos.append(f"{etiqueta}: se pasaba del final; la acorto a {t['dura']:.2f} s")
        if t["en"] < fin_anterior - 0.01:
            avisos.append(f"{etiqueta}: se solapa con la anterior; se verá la de más abajo en la lista")
        fin_anterior = max(fin_anterior, t["en"] + t["dura"])
        if not corta <= t["dura"] <= larga:
            avisos.append(f"{etiqueta}: dura {t['dura']:.1f} s (con tu ritmo «{est['ritmo']}», entre {corta:g} y {larga:g} s)")
        try:
            it = info_video(ffprobe, t["archivo"])
        except Exception:
            it = None
        if not it:
            errores.append(f"{etiqueta}: no se puede leer como vídeo ni como foto")
            continue
        t["es_foto"] = it["es_foto"]
        if not it["es_foto"]:
            disponible = it["duracion"] - t["desde"]
            if disponible <= 0.2:
                errores.append(f"{etiqueta}: «desde» ({t['desde']} s) está después del final de la toma ({it['duracion']:.2f} s)")
                continue
            if disponible < t["dura"]:
                t["dura"] = round(disponible, 3)
                avisos.append(f"{etiqueta}: la toma solo tiene {disponible:.2f} s desde «desde»; la acorto")
        orient_t = "vertical" if it["alto"] > it["ancho"] else "horizontal"
        if orient_t != orient_p:
            avisos.append(f"{etiqueta}: es {orient_t} y el vídeo {orient_p}: se recorta al centro (se pierde parte del cuadro)")
    return avisos, errores


def entrada(est, t):
    """(filtro de la toma, posición) para que entre y salga con la transición de tu estilo."""
    d = min({"fundido": 0.45, "barrido": 0.3, "empuje": 0.28}.get(est["transicion"], 0) * tu.factor_ritmo(est), t["dura"] / 3)
    ini, fin = t["en"], t["en"] + t["dura"]
    if est["transicion"] == "fundido":
        return f",format=yuva420p,fade=t=in:st={ini:.3f}:d={d:.3f}:alpha=1,fade=t=out:st={fin - d:.3f}:d={d:.3f}:alpha=1", "0:0"
    if est["transicion"] in ("barrido", "empuje"):
        eje, tam = ("x", "W") if est["transicion"] == "barrido" else ("y", "H")
        frena = f"pow(1-min(1,(t-{ini:.3f})/{d:.3f}),3)-pow(max(0,(t-{fin - d:.3f})/{d:.3f}),3)"
        return "", f"{eje}='{tam}*({frena})'" + (":y=0" if eje == "x" else ":x=0")
    return "", "0:0"


def renderizar(ffmpeg, video, principal, tomas, salida, calidad, est):
    W, H, fps = principal["ancho"], principal["alto"], principal["fps"]
    W, H = W - W % 2, H - H % 2
    args = [ffmpeg, "-nostdin", "-v", "error", "-stats", "-y", "-i", str(video)]
    for t in tomas:
        if t.get("es_foto"):
            args += ["-loop", "1", "-framerate", str(fps), "-t", f"{t['dura']:.3f}", "-i", str(t["archivo"])]
        else:
            args += ["-ss", f"{t['desde']:.3f}", "-t", f"{t['dura']:.3f}", "-an", "-i", str(t["archivo"])]
    filtros = [f"[0:v]scale={W}:{H},setsar=1,format=yuv420p[base0]"]
    for i, t in enumerate(tomas, 1):
        fin = t["en"] + t["dura"]
        extra, sitio = entrada(est, t)
        filtros.append(
            f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
            f"fps={fps},format=yuv420p,trim=duration={t['dura']:.3f},setpts=PTS-STARTPTS+{t['en']:.3f}/TB{extra}[t{i}]"
        )
        filtros.append(
            f"[base{i - 1}][t{i}]overlay={sitio}:eof_action=pass:enable='between(t,{t['en']:.3f},{fin:.3f})'[base{i}]"
        )
    args += ["-filter_complex", ";".join(filtros), "-map", f"[base{len(tomas)}]"]
    if principal["audio"]:
        args += ["-map", "0:a:0", "-c:a", "copy"]
    args += ["-c:v", "libx264", "-preset", "medium", "-crf", str(calidad), "-pix_fmt", "yuv420p",
             "-r", str(fps), "-movflags", "+faststart", "-t", f"{principal['duracion']:.3f}", str(salida)]
    import subprocess
    r = subprocess.run(args, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        comun.salir("ffmpeg ha fallado. Revisa los avisos de arriba.")


def main():
    p = argparse.ArgumentParser(description="Pone tomas de recurso encima de un vídeo.")
    p.add_argument("video")
    p.add_argument("tomas")
    p.add_argument("--salida")
    p.add_argument("--comprobar", action="store_true", help="solo revisa el plan, no crea el vídeo")
    p.add_argument("--calidad", type=int, default=18, help="CRF de x264: 18 muy buena (por defecto), 23 más ligera")
    a = p.parse_args()

    est = tu.cargar()
    video = Path(a.video).expanduser().resolve()
    if not video.exists():
        comun.salir(f"No existe el vídeo: {video}")
    ffmpeg, ffprobe = comun.buscar_programa("ffmpeg"), comun.buscar_programa("ffprobe")
    principal = info_video(ffprobe, video)
    if not principal or principal["es_foto"]:
        comun.salir("El primer archivo tiene que ser un vídeo.")
    tomas = leer_tomas(a.tomas, est)
    if not tomas:
        comun.salir("tomas.json no tiene ninguna toma.")

    print(f"Vídeo: {video.name} · {principal['ancho']}×{principal['alto']} · {comun.fps_a_numero(principal['fps'])} fps · "
          f"{principal['duracion']:.2f} s · {'con' if principal['audio'] else 'sin'} audio")
    avisos, errores = comprobar(tomas, principal, ffprobe, est)
    for t in tomas:
        print(f"  {t['en']:6.2f} s → {t['en'] + t['dura']:6.2f} s  {t['archivo'].name}"
              + (f" (desde {t['desde']:.1f} s)" if t["desde"] else "") + (f"  · {t['idea']}" if t["idea"] else ""))
    for x in avisos:
        print("  AVISO", x)
    for x in errores:
        print("  ERROR", x)
    if errores:
        comun.salir("Corrige tomas.json y vuelve a probar.")
    if a.comprobar:
        print("Comprobado. No se ha creado ningún vídeo (--comprobar).")
        return

    salida = Path(a.salida).expanduser().resolve() if a.salida else video.with_name(video.stem + "-con-tomas.mp4")
    if salida == video:
        comun.salir("La salida no puede ser el mismo archivo que el vídeo original.")
    renderizar(ffmpeg, video, principal, tomas, salida, a.calidad, est)
    palabras, copia = video.with_suffix(".palabras.json"), salida.with_suffix(".palabras.json")
    if palabras.exists() and palabras != copia:
        shutil.copyfile(palabras, copia)
    final = info_video(ffprobe, salida)
    print(f"\nListo: {salida}")
    print(f"  Duración: {final['duracion']:.2f} s (original {principal['duracion']:.2f} s)")


if __name__ == "__main__":
    main()
