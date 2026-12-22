"""Afina los cortes con la energía del audio y acorta las pausas largas.

Uso:
    python silencios.py CARPETA/cortes.json [--salida cortes-final.json]

cortes.json (lo escribe Claude) tiene esta forma:
    {
      "salida": "montado.mp4",            nombre del vídeo que saldrá (opcional)
      "formato": "original",              "original" o "9:16" (reel vertical)
      "centro_x": 0.5,                    solo en 9:16: dónde está la cara, de 0 (izquierda) a 1 (derecha)
      "tramos": [                         lo que se CONSERVA, en orden
        {"palabras": [0, 57]},            de la palabra p0 a la p57 (ver palabras.txt)
        [61.20, 75.80],                   o de un segundo a otro
        {"palabras": [140, 190], "nota": "segunda toma, la buena"}
      ]
    }
Si "tramos" está vacío o no existe, se conserva todo el vídeo y solo se quitan los silencios.

Qué hace con cada tramo:
  1. Mueve los bordes unas centésimas para no comerse el principio ni el final de una sílaba
     (mira el volumen del audio cada 10 ms).
  2. Acorta las pausas largas según el ritmo de tu estilo (tranquilo deja respirar, rápido casi no deja hueco).
Escribe cortes-final.json con los tramos en segundos, listo para montar.py.
"""
from __future__ import annotations

import argparse
import wave
from pathlib import Path

import numpy as np

from comun import audio_16k, avisar, fallar, guardar_json, leer_estilo, leer_json, tiempo

PASO = 0.01  # 10 ms


def energia(wav: Path) -> np.ndarray:
    with wave.open(str(wav), "rb") as w:
        sr = w.getframerate()
        datos = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    tam = int(sr * PASO)
    n = len(datos) // tam
    bloques = datos[: n * tam].reshape(n, tam)
    rms = np.sqrt(np.mean(bloques ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-9)


def umbral_voz(db: np.ndarray) -> float:
    fondo = float(np.percentile(db, 10))
    voz = float(np.percentile(db, 90))
    return fondo + max(8.0, 0.3 * (voz - fondo))


def palabras_por_numero(transcripcion: dict) -> dict:
    return {p["n"]: p for s in transcripcion["segmentos"] for p in s["palabras"]}


def a_segundos(tramo, palabras: dict) -> tuple[float, float]:
    if isinstance(tramo, dict) and "palabras" in tramo:
        a, b = tramo["palabras"]
        if a not in palabras or b not in palabras:
            fallar(f"El tramo {tramo} usa una palabra que no existe (mira palabras.txt).")
        return palabras[a]["i"], palabras[b]["f"]
    if isinstance(tramo, dict) and "desde" in tramo:
        return float(tramo["desde"]), float(tramo["hasta"])
    if isinstance(tramo, (list, tuple)) and len(tramo) == 2:
        return float(tramo[0]), float(tramo[1])
    fallar(f"No entiendo este tramo: {tramo}")


def afinar(ini: float, fin: float, db: np.ndarray, voz: np.ndarray, palabra_antes: float,
           palabra_despues: float, limite_ini: float, limite_fin: float) -> tuple[float, float]:
    """Mueve los bordes de un tramo al silencio más cercano (o al punto más flojo) sin cortar sílabas.

    palabra_antes: fin de la palabra anterior que NO se conserva (el principio no puede ir antes).
    palabra_despues: inicio de la palabra siguiente que NO se conserva (el final no puede pasar de ahí).
    """
    n = len(voz)

    def idx(t: float) -> int:
        return min(max(int(round(t / PASO)), 0), n - 1)

    # --- Principio: buscar el silencio justo antes de que empiece a hablar
    v_ini = idx(max(palabra_antes, ini - 0.40, limite_ini))
    v_fin = idx(ini)   # nunca después de donde Whisper oye la palabra (las «s» suenan flojo)
    ventana = range(v_ini, v_fin + 1)
    silencios = [k for k in ventana if not voz[k]]
    if silencios:
        k = silencios[-1]                 # último instante en silencio antes de la voz
        j = k
        while j > v_ini and not voz[j - 1] and (k - j) < 5:
            j -= 1                        # hasta 50 ms de aire antes
        a = j * PASO
    else:                                 # habla pegada: cortar en el punto más flojo
        a = min(ventana, key=lambda k: db[k]) * PASO
    # --- Final: buscar el silencio justo después de la última palabra
    v_ini = idx(fin)   # nunca antes de donde Whisper da por acabada la palabra
    v_fin = idx(min(palabra_despues, fin + 0.40, limite_fin))
    ventana = range(v_ini, max(v_ini, v_fin) + 1)
    silencios = [k for k in ventana if not voz[k]]
    if silencios:
        k = silencios[0]                  # primer instante en silencio tras la voz
        j = k
        while j < v_fin and not voz[j + 1] and (j - k) < 10:
            j += 1                        # hasta 100 ms de cola (las vocales se apagan despacio)
        b = (j + 1) * PASO
    else:
        b = (min(ventana, key=lambda k: db[k]) + 1) * PASO
    a = max(a, limite_ini)
    b = min(b, limite_fin)
    return a, max(b, a + 0.1)


def partir_pausas(ini: float, fin: float, voz: np.ndarray, pausa_detectar: float, pausa_maxima: float) -> list:
    """Parte un tramo en cada silencio largo, dejando «pausa_maxima» de pausa."""
    a, b = int(ini / PASO), int(fin / PASO)
    trozos, inicio_actual = [], ini
    k = a
    minimo = int(pausa_detectar / PASO)
    medio = pausa_maxima / 2
    while k < b:
        if not voz[k]:
            j = k
            while j < b and not voz[j]:
                j += 1
            if (j - k) >= minimo and k > a and j < b:
                corte_fin = k * PASO + medio
                corte_ini = j * PASO - medio
                if corte_fin - inicio_actual > 0.15:
                    trozos.append([inicio_actual, corte_fin])
                inicio_actual = corte_ini
            k = j
        else:
            k += 1
    if fin - inicio_actual > 0.15:
        trozos.append([inicio_actual, fin])
    return trozos


def main() -> None:
    ap = argparse.ArgumentParser(description="Afina cortes y acorta pausas.")
    ap.add_argument("cortes")
    ap.add_argument("--salida", help="por defecto, el mismo nombre terminado en -final.json")
    args = ap.parse_args()

    ruta = Path(args.cortes).expanduser().resolve()
    carpeta = ruta.parent
    cortes = leer_json(ruta)
    transcripcion = leer_json(carpeta / "transcripcion.json")
    video = Path(cortes.get("video") or transcripcion["video"])
    if not video.exists():
        fallar(f"No encuentro el vídeo original: {video}")
    estilo = leer_estilo()
    pausa_detectar = float(cortes.get("pausa_detectar", estilo["pausa_detectar"]))
    pausa_maxima = float(cortes.get("pausa_maxima", estilo["pausa_maxima"]))

    db = energia(audio_16k(video, carpeta))
    umbral = umbral_voz(db)
    voz = db > umbral
    # Rellena micro-huecos (< 60 ms) dentro de la voz para no partir palabras
    for k in range(1, len(voz) - 6):
        if not voz[k] and voz[k - 1]:
            j = k
            while j < len(voz) and not voz[j] and j - k < 6:
                j += 1
            if j < len(voz) and voz[j] and j - k < 6:
                voz[k:j] = True
    duracion = len(db) * PASO

    palabras = palabras_por_numero(transcripcion)
    tramos = [a_segundos(t, palabras) for t in (cortes.get("tramos") or [])] or [(0.0, duracion)]

    todas = sorted(palabras.values(), key=lambda p: p["i"])
    afinados = []
    for idx, (ini, fin) in enumerate(tramos):
        if fin <= ini:
            fallar(f"El tramo {idx + 1} termina antes de empezar ({ini} → {fin}).")
        # Palabras vecinas que se quedan fuera: los bordes no pueden comérselas
        antes = [p["f"] for p in todas if p["f"] <= ini + 0.02 and p["i"] < ini - 0.02]
        despues = [p["i"] for p in todas if p["i"] >= fin - 0.02 and p["f"] > fin + 0.02]
        palabra_antes = max(antes) if antes else 0.0
        palabra_despues = min(despues) if despues else duracion
        limite_ini = max(afinados[-1][1], 0.0) if afinados and afinados[-1][1] <= ini else 0.0
        limite_fin = duracion
        a, b = afinar(ini, fin, db, voz, palabra_antes, palabra_despues, limite_ini, limite_fin)
        afinados.append([a, b])

    finales = []
    for a, b in afinados:
        for t in partir_pausas(a, b, voz, pausa_detectar, pausa_maxima):
            if finales and abs(t[0] - finales[-1][1]) < 0.02:
                finales[-1][1] = t[1]  # tramos pegados: se unen
            else:
                finales.append(t)
    finales = [[round(a, 3), round(b, 3)] for a, b in finales]

    salida = Path(args.salida) if args.salida else carpeta / (ruta.stem + "-final.json")
    resultado = {k: v for k, v in cortes.items() if k != "tramos"}
    resultado["video"] = str(video)
    resultado["tramos"] = finales
    guardar_json(salida, resultado)
    total = sum(b - a for a, b in finales)
    avisar(f"Tramos: {len(tramos)} elegidos → {len(finales)} trozos tras quitar pausas.")
    avisar(f"Duración: {tiempo(sum(b - a for a, b in tramos))} elegidos → {tiempo(total)} montado "
           f"(original {tiempo(duracion)}).")
    avisar(f"Guardado: {salida}")


if __name__ == "__main__":
    main()
