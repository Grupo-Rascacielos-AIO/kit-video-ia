---
name: video-premium
description: Añade a tu vídeo títulos, cifras, fotos, listas y transiciones dibujados con tu estilo, delante o detrás de ti, con sonido. «Edítalo premium», «ponle efectos», «que parezca de productora».
---

# Vídeo premium

Un vertical de 6 a 30 segundos en el que cada idea que se dice tiene su gráfico. La misma instrucción se dibuja de cuatro maneras
distintas según la familia de estilo de la persona, así que dos agentes con el mismo plan no sacan el mismo vídeo.

**Antes de nada, su estilo.** Si no existe `~/.claude/mi-estilo-video.json`, PARA y haz la entrevista de la skill `mi-estilo`. Aquí no se eligen
colores ni letras: vienen de ahí.

| Archivo | Qué hace |
|---|---|
| `scripts/montar_premium.py` | Lee `plan.json` y su estilo, y monta el vídeo |
| `scripts/recortar_persona.py` | Separa a la persona del fondo (para poner cosas detrás o teñir el fondo) |
| `scripts/sonidos.py` | Fabrica los sonidos, sin derechos de nadie, y los mezcla sin tocar la voz |
| `referencias/efectos.md` | Los 9 efectos y cómo cambian en cada familia. Léelo antes del plan |
| `ejemplo/plan.json` | Un plan inventado, para ver el formato. No lo copies tal cual |

## Lo que pides
1. **Una toma buena**, vertical, con aire alrededor. Vale la que salga de `editar-video` (sin subtítulos).
2. **Fotos reales de esa casa** (de 2 a 4). Nunca de otra.
3. **Los datos que dice**, confirmados: metros, minutos, habitaciones. Lo que no sea seguro no sale en pantalla.
4. **Una referencia para este vídeo** y qué le gusta de ella. Si es un archivo, míralo con `mirar_referencia.py` de la skill `mi-estilo`.

## Reglas
- **La referencia no se copia.** Coge el ritmo o la composición y pásala por su marca. Di en una línea qué has cogido y qué has cambiado.
- **El plan sale de lo que dice este vídeo**, no de una plantilla. Un vídeo puede llevar dos efectos y otro seis. No repitas el orden del anterior.
- Un gráfico por idea y nunca más de dos cosas a la vez.
- El gráfico entra con la palabra. Saca los segundos de la transcripción.
- Si la persona se queda tapada, el plan está mal.
- El original no se toca. Se trabaja en `premium-<nombre>/`, al lado.

## Pasos
1. **Herramientas**: las de `editar-video` más una: `~/.claude/video-env/bin/pip install onnxruntime` (en Windows, `Scripts\pip`).
2. **Preparar la toma** a 30 fotogramas y vertical, sin acelerarla salvo que lo pida:
   `ffmpeg -ss INICIO -t DURACION -i toma.mov -vf "fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -c:v libx264 -crf 14 -c:a pcm_s16le premium-x/base.mov`
3. **Recortar a la persona**, si algo va detrás: `python scripts/recortar_persona.py premium-x/base.mov --salida alfa`. Calcula de 1 a 3 segundos
   por fotograma; lánzalo en segundo plano y avisa. La primera vez descarga 170 MB. Sin recorte también se puede: quita `alfa` del plan y no uses `fondo`.
4. **El plan, primero en una tabla**: qué dice · qué se ve · en qué segundo. Con su «sí», escribe `plan.json`.
5. **Mirar antes de montar**: `python scripts/montar_premium.py plan.json --fotos 0.5 1.8 3.2 5`. Abre las imágenes. ¿Se lee en un móvil? ¿Tapa la cara? ¿Hay algo debajo de los botones de la app (cuarto de abajo y borde derecho)? Mueve con `y`, `x` o `tam`.
6. **Montar**: el mismo comando sin `--fotos`. Míralo entero.
7. **Aprender**: «¿Qué cambiarías?». Lo que diga va a `mi-estilo-video.json`, con la fecha en `historial`.

## Fallos típicos
- Todos los efectos seguidos, sin respirar. Con ritmo `tranquilo`, deja uno o dos segundos limpios entre gráficos.
- Título largo: 6 palabras como mucho.
- Ropa del color del fondo: el recorte falla. Mejor otra toma.
- Canción conocida: te silencian el vídeo. Con licencia, o desde la app al publicar.

## En la app de Claude o en ChatGPT (sin terminal)
Desde el chat no se monta el vídeo. Sí puedes darle el plan (qué dice, qué se ve, en qué segundo) con sus colores y su letra para hacerlo en su
editor. Con Claude Code o Codex se hace solo.
