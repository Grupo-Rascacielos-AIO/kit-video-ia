---
name: transiciones-ia
description: Escenas y transiciones con IA para tus vídeos de casas (la reforma que aparece, el boceto que se hace real), elegidas según tu estilo y con el coste por delante. «Hazme una transición con IA».
---

# Transiciones con IA

El truco: **le das a la IA la primera imagen y la última, y ella hace el camino.** Así no inventa la casa.

```
fotograma tuyo  →  la misma foto, cambiada  →  vídeo corto que une las dos  →  se pega en tu vídeo
```

**Antes de nada, su estilo.** Lee `~/.claude/mi-estilo-video.json`. Si no existe, PARA y haz la entrevista de la skill `mi-estilo`. De ahí salen el
ritmo del movimiento, qué transición le pega y qué no quiere. Pregunta también si hay **una transición que haya visto y le guste**, y qué le gusta de ella.
Se coge la idea o el ritmo; no se calca.

## Reglas
- **El coste primero.** Mira el precio en la pantalla de la herramienta, dile cuánto es cada intento y que suelen hacer falta 2 o 3. Espera su «sí». Al acabar, di lo gastado.
- **Rótulo «Recreación con IA»** visible mientras se vea algo que no existe. Una reforma inventada nunca se presenta como el estado real.
- **No se cambia lo que el comprador va a encontrar**: metros, ventanas, vistas, columnas. Solo acabados, muebles y luz.
- Solo con imágenes propias y con personas que han dicho que sí. La cara no se toca: mejor de espaldas o sin nadie.

## 1 · La herramienta
Vale cualquiera que acepte primera y última imagen: Higgsfield, Kling, Veo, Runway… Si ya paga una, usa esa. Las cuentas, los pagos y las
contraseñas los pone siempre la persona. Si la herramienta tiene conector para Claude o ChatGPT, puedes lanzarlo tú con su permiso; si no, dale
las imágenes y el texto listos para pegar. Cómo elegir, en `referencias/motores.md`.

## 2 · Qué transición le pega
| Familia | Primera propuesta | Cámara |
|---|---|---|
| `editorial` | **Pasa el día**: la luz recorre la habitación hasta la noche | quieta |
| `rotunda` | **Cambio de golpe**: algo tapa la cámara y al pasar ya está reformado | rápida, de lado |
| `lineas` | **Del dibujo a la casa**: el plano o las líneas se convierten en foto | sube o gira despacio |
| `a-mano` | **El boceto se colorea**: un dibujo a lápiz se vuelve real | casi quieta |
| cualquiera | **Se amuebla sola**: habitación vacía y muebles que llegan en orden | empuje muy lento |

Son propuestas. Si su idea es otra, se hace la suya. Con ritmo `tranquilo`, 5 o 6 segundos; `medio`, 4; `rapido`, 3 o menos.

## 3 · Las dos imágenes
1. Un fotograma nítido de su vídeo: `ffmpeg -ss 12.4 -i casa.mov -frames:v 1 -q:v 1 inicio.jpg`
2. Esa misma imagen, cambiada con una IA de imagen:
```
Edita esta foto sin mover nada: mismo encuadre, misma perspectiva, mismas ventanas y mismas vistas.
Cambia solo: [suelo], [paredes], [muebles]. Colores de la decoración: [los de su estilo, suaves].
Foto real de interior, luz natural. Sin texto, sin logos, sin personas nuevas.
```
3. Ponlas una encima de otra. Si las ventanas no coinciden, repite la imagen: aquí es barato y en vídeo no.

## 4 · El texto para el vídeo
Moldes en `referencias/prompts.md`. Lleva siempre: qué es, qué pasa en cada segundo, qué no se puede mover y qué no queremos.

## 5 · Montarlo
- Corta su vídeo **justo en el fotograma** que usaste de inicio y pega ahí la transición: el empalme no se nota.
- Iguala tamaño y fotogramas: `ffmpeg -i ia.mp4 -vf "scale=1080:1920,fps=30" -c:v libx264 -crf 16 ia-30.mp4`
- El rótulo «Recreación con IA» se pone con `video-premium` (efecto `etiqueta`), con su letra y sus colores.
- Míralo a cámara lenta: puertas, manos, ventanas que bailan, letras deformadas.

## Cuándo no usarla
- Si enseñas la casa como está hoy a alguien que va a comprarla: vídeo real.
- Si con dos fotos y un corte se entiende igual.

## En la app de Claude o en ChatGPT
Funciona casi igual: preparas las imágenes y el texto en el chat y la persona los lleva a su herramienta (o lo lanzas tú si tiene el conector). El montaje, en su editor.
