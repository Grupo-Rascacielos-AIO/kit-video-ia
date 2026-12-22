---
name: editar-video
description: Quita silencios, fallos y coletillas de tus vídeos hablando a cámara, pone subtítulos con tu estilo y saca reels de un vídeo largo. «Edita este vídeo», «ponle subtítulos», «sácame 5 clips».
---

# Editar vídeo

De la grabación tal cual al vídeo limpio, con subtítulos dibujados con el estilo de la persona y, si quiere, varios reels verticales.
Todo pasa en su ordenador con programas gratuitos. No se sube nada.

**Antes de nada, su estilo.** Si no existe `~/.claude/mi-estilo-video.json`, PARA y haz la entrevista de la skill `mi-estilo`. Los programas
tampoco arrancan sin él. No inventes un estilo «mientras tanto».

## Archivos
| Archivo | Qué hace |
|---|---|
| `scripts/comprobar.py` | Dice si falta algo por instalar. Con un vídeo: si imagen y sonido duran lo mismo |
| `scripts/transcribir.py` | Pasa la voz a texto, con el segundo de cada palabra |
| `scripts/silencios.py` | Afina los cortes para no comerse sílabas y acorta las pausas según su ritmo |
| `scripts/montar.py` | Une los trozos sin que la voz se desfase. `--prueba 30` para una prueba |
| `scripts/subtitulos.py` | Dibuja los subtítulos con su letra, colores, caja, posición y manera de entrar |
| `scripts/fotogramas.py` | Saca fotogramas para mirarlos |

## Lo que pides
1. **El vídeo original** (no el reenviado por WhatsApp, que pierde calidad).
2. **Para qué es**: vídeo entero, un reel o varios clips.
3. **Si hoy quiere algo distinto**: «¿Hay algún vídeo que te guste para este? ¿Qué te gusta de él?». Coge el ritmo o la composición y pásalo por su estilo. Nunca lo calques.

## Reglas
- El original no se borra, no se mueve y no se pisa. Se trabaja en `edicion-<nombre>/`, al lado.
- Primero una prueba de 30 segundos. El vídeo entero, solo con su «sí».
- La voz no se toca: ni filtros ni compresores.
- Avisa del tiempo antes de cada paso largo.
- Habla con frases normales («he quitado la primera toma y tres muletillas»), no con comandos.

## 1 · Preparar el ordenador (solo la primera vez)
| | Mac | Windows |
|---|---|---|
| ffmpeg | `brew install ffmpeg` | `winget install --id Gyan.FFmpeg -e` |
| Python 3.12 | `brew install python@3.12` | `winget install --id Python.Python.3.12 -e` |
| Lo demás | `python3.12 -m venv ~/.claude/video-env` y `~/.claude/video-env/bin/pip install faster-whisper numpy pillow` | `py -3.12 -m venv %USERPROFILE%\.claude\video-env` y `%USERPROFILE%\.claude\video-env\Scripts\pip install faster-whisper numpy pillow` |

Usa Python 3.12, no el más nuevo: algunas piezas tardan meses en funcionar con las últimas versiones. Cuéntale en una línea qué instalas y para
qué. Después, `python` es siempre el de esa carpeta. Lanza `comprobar.py` hasta que no falte nada. La primera transcripción descarga el programa de voz (1,5 GB, una vez).

## 2 · Pasar la voz a texto
```
python scripts/transcribir.py "<vídeo>"            # el bueno
python scripts/transcribir.py "<vídeo>" --rapido   # ordenador lento o más de una hora
```
Deja `texto.txt` (frases con su tiempo) y `palabras.txt` (cada palabra con su número: `p120`).

## 3 · Decidir qué se queda (esto lo haces tú, leyendo)
Lee `texto.txt` entero y su estilo (`coletillas`, `no_quiero`). Fuera, por este orden:
1. Lo que pidió mientras grababa («esto córtalo», «la buena es la siguiente»). Manda sobre todo.
2. Frases repetidas: se queda la última que sale entera.
3. Arranques rotos («Yo creo que… mira, lo que pasa…»).
4. Sus coletillas, cuando no aportan. Si al quitarla queda raro, se deja.
5. Lo de antes de empezar y lo de después de despedirse.

Con ritmo `tranquilo` sé generoso con las pausas que tienen sentido. Con `rapido`, corta también las frases que no añaden nada.

Escribe `edicion-<nombre>/cortes.json` con lo que **se conserva**:
```json
{"salida": "montado.mp4", "formato": "original", "tramos": [{"palabras": [0, 30]}, {"palabras": [36, 56], "nota": "fuera la primera toma"}, [140.2, 152.8]]}
```
De palabra a palabra (las dos incluidas) o de segundo a segundo. `"tramos": []` conserva todo y solo quita silencios. Cuéntale en 3 frases qué has quitado.

## 4 · Prueba de 30 segundos
```
python scripts/silencios.py edicion-x/cortes.json
python scripts/montar.py edicion-x/cortes-final.json --prueba 30
python scripts/subtitulos.py edicion-x/montado-prueba.mp4
python scripts/fotogramas.py edicion-x/montado-prueba-subtitulado.mp4 --n 4
```
Mira los fotogramas: se lee, no tapa la cara ni las manos, no queda debajo de los botones de la app. Si tapa, `--altura 74` (en % desde arriba)
solo para este vídeo. Ábrele la prueba y pregunta por el ritmo y los textos.

## 5 · El vídeo entero
Igual, sin `--prueba`. Al final `comprobar.py` sobre el resultado: tiene que decir OK. Entrega el vídeo con subtítulos, el limpio sin ellos y el `.srt` para YouTube.
Si quiere tomas de recurso encima, van **antes** que los subtítulos (skill `tomas-de-recurso`).

## 6 · Clips de un vídeo largo
Propón los clips en una tabla: título, de qué minuto a qué minuto, y la primera frase. Cada uno cuenta una idea entera, empieza en la frase
fuerte y dura lo que diga `duracion_reel`. Que elija. Por cada uno, un `reel-01.json` con `"formato": "9:16"` y `"centro_x"` (dónde está la cara,
de 0 a 1; míralo en un fotograma). Haz uno, enséñaselo y sigue con los demás.

## 7 · Aprender
Pregunta: **«¿Qué cambio para la próxima?»** y apúntalo en `mi-estilo-video.json` (el campo que toque y una línea con fecha en `historial`).
Las palabras mal escritas van a `edicion.correcciones`.

## Fallos típicos
- Montar sin pasar por `silencios.py`: se comen principios y finales de palabra.
- Fiarse del texto en nombres propios: calles, barrios y apellidos salen mal muchas veces. Repásalos.
- Un vídeo que ya trae subtítulos quemados: pide el original.
- Música: esta skill no la pone. Mejor desde la biblioteca de la app al publicar, o con licencia.

## En la app de Claude o en ChatGPT (sin terminal)
Desde el chat no se puede cortar un vídeo. Pide la transcripción con tiempos (la da YouTube o CapCut), propón qué quitar y qué clips sacar con
sus minutos, y descríbele los subtítulos según su estilo para que lo haga en su editor. Con Claude Code o Codex se hace solo.
