"""Efectos de sonido fabricados con matemáticas (sin derechos de nadie): barrido, golpe, tic, brillo, pop, subida y lápiz.

Si en el plan pones "sonidos_carpeta", usa antes los archivos de ahí que se llamen igual (barrido.wav, golpe.mp3…).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

from comun import programa

HZ = 48000


def _t(s: float) -> np.ndarray:
    return np.arange(int(HZ * s)) / HZ


def _suave(x: np.ndarray, n: int) -> np.ndarray:
    return np.convolve(x, np.ones(n) / n, "same")


def barrido(s: float = 0.45) -> np.ndarray:
    t = _t(s)
    r = np.random.default_rng(3).normal(size=len(t))
    aire = _suave(r, 6) - _suave(r, 90)
    grave = _suave(r, 60) * 1.6
    u = t / s
    vol = np.sin(np.pi * u ** 0.75) ** 2.2
    return (aire * (0.35 + 0.65 * u) + grave * (1 - u)) * vol * 0.55


def golpe(s: float = 0.7) -> np.ndarray:
    t = _t(s)
    f = 42 + 85 * np.exp(-t * 26)
    cuerpo = np.sin(2 * np.pi * np.cumsum(f) / HZ) * np.exp(-t * 6.5)
    chasquido = _suave(np.random.default_rng(5).normal(size=len(t)), 5) * np.exp(-t * 95) * 0.5
    return np.tanh((cuerpo + chasquido) * 1.5) * 0.85


def tic(s: float = 0.045) -> np.ndarray:
    t = _t(s)
    return (np.sin(2 * np.pi * 2300 * t) + 0.5 * np.sin(2 * np.pi * 3900 * t)) * np.exp(-t * 130) * 0.32


def brillo(s: float = 1.1) -> np.ndarray:
    t = _t(s)
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in
               ((1318, .30, 5), (1976, .20, 6), (2637, .13, 8), (3951, .06, 11))) * np.minimum(1, t * 400)


def pop(s: float = 0.13) -> np.ndarray:
    t = _t(s)
    f = 280 + 520 * np.exp(-t * 45)
    return np.sin(2 * np.pi * np.cumsum(f) / HZ) * np.exp(-t * 34) * 0.42


def subida(s: float = 0.8) -> np.ndarray:
    t = _t(s)
    u = t / s
    r = np.random.default_rng(9).normal(size=len(t))
    return ((_suave(r, 4) - _suave(r, 40)) * 0.5 + 0.18 * np.sin(2 * np.pi * np.cumsum(240 + 900 * u ** 2) / HZ)) * u ** 2.4 * 0.6


def lapiz(s: float = 0.5) -> np.ndarray:
    t = _t(s)
    r = np.random.default_rng(12).normal(size=len(t))
    roce = _suave(r, 3) - _suave(r, 14)
    return roce * (0.35 + 0.65 * np.abs(np.sin(2 * np.pi * 7.5 * t))) * np.sin(np.pi * t / s) * 0.5


def leer(ruta: Path) -> np.ndarray:
    """Cualquier audio → estéreo a 48 kHz."""
    r = subprocess.run([programa("ffmpeg"), "-nostdin", "-v", "error", "-i", str(ruta), "-f", "f32le", "-ac", "2",
                        "-ar", str(HZ), "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)


def cargar(nombre: str, carpeta: Path | None) -> np.ndarray:
    if carpeta:
        for f in sorted(carpeta.glob(nombre + ".*")):
            return leer(f)
    mono = globals()[nombre]()
    return np.stack([mono, mono], 1)


def db(x: float) -> float:
    return 10 ** (x / 20)


def mezclar(voz: Path | None, segundos: float, golpes: list, musica: dict | None, carpeta: Path | None) -> np.ndarray:
    """La voz va tal cual. Música y efectos se colocan alrededor y se frenan solo ellos si hay riesgo de saturar.

    golpes = [(segundo, nombre, volumen_db), …]
    """
    n = int(round(segundos * HZ))
    base = np.zeros((n, 2))
    if voz is not None:
        v = leer(voz)[:n]
        base[:len(v)] += v
    resto = np.zeros((n, 2))
    if musica:
        m = leer(Path(musica["archivo"]).expanduser())[int(float(musica.get("desde", 0)) * HZ):][:n].copy()
        k = min(len(m), int(HZ * 0.25))
        m[-k:] *= np.linspace(1, 0, k)[:, None]
        resto[:len(m)] += m * db(float(musica.get("volumen_db", -16)))
    cache: dict = {}
    for seg, nombre, vol in golpes:
        s = cache.setdefault(nombre, cargar(nombre, carpeta))
        i = max(0, int(seg * HZ))
        trozo = s[:max(0, n - i)]
        resto[i:i + len(trozo)] += trozo * db(vol)
    techo = 0.97
    hueco = np.maximum(techo - np.abs(base), 0.05)
    exceso = np.maximum(np.abs(resto) / hueco, 1).max(1)
    exceso = np.maximum.reduce([np.roll(exceso, d) for d in range(-240, 241, 48)])
    return np.clip(base + resto / _suave(exceso, 480)[:, None], -1, 1)
