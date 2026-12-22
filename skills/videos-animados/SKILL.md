---
name: videos-animados
description: Crea vídeos animados con IA a partir de una idea, unos datos o un artículo (infografías, rankings, pasos, fichas de casas). «Hazme un vídeo animado», «anima estos datos», «motion graphics».
---

# Vídeos animados

De una frase, unos datos o un artículo a un vídeo que se mueve: infografía, ranking, comparativa, proceso en pasos, letras en movimiento, mapa
sencillo de zonas o ficha de una vivienda. Sin cámara, sin actores y sin gastar créditos. Vale con Claude y con ChatGPT.

**Cómo funciona:** el vídeo es una sola página HTML con una función, `pintar(t)`, que dibuja lo que se ve en el segundo `t`. Un programa le hace
una foto a cada instante y las une. El mismo segundo da siempre la misma imagen, así que lo que se revisa es lo que sale.

**Antes de nada, su estilo.** Lee `~/.claude/mi-estilo-video.json`. Si no existe, PARA y haz la entrevista de la skill `mi-estilo`. En un chat sin
archivos, pide que lo suba o haz las preguntas de color, letra, ritmo y qué no quiere. Los colores que traen las plantillas son de muestra: no los uses.

## Lo que pides (en un solo mensaje)
1. **La idea en una frase**: ¿qué tiene que recordar quien lo vea?
2. **Los datos y de dónde salen.** Si no tiene fuente, dilo claro: irán con el rótulo «Datos de ejemplo».
3. **Dónde se va a ver**: vertical (Reels, TikTok), cuadrado u horizontal.
4. **Una referencia**, si la hay, y qué le gusta de ella: el ritmo, cómo entran las cosas, los dibujos… Se coge eso y se pasa por su estilo. Nunca se calca.

## Reglas que no se saltan
- **Cifras, solo con fuente en pantalla** (quién y qué año) o con «Datos de ejemplo» a la vista. No redondees a favor ni inventes para que quede bonito.
- **Las barras y las columnas empiezan en cero.** Siempre.
- **Una idea por escena y 7 palabras por pantalla** como mucho (las etiquetas de los datos van aparte).
- **Zona segura en vertical**: nada importante en el 12 % de arriba, en el 20 % de abajo ni en el borde derecho. La función `zona()` ya lo calcula.
- **Cada escena continúa la anterior**: algo se queda, crece o se transforma. No es un pase de diapositivas.
- El último segundo se queda quieto, para que dé tiempo a leer.
- Fichas de viviendas: solo datos confirmados. Si es una muestra, rótulo «Vivienda de ejemplo».

## 1 · El guion, en una tabla
De 8 a 15 segundos. Enséñaselo y espera su «sí» antes de dibujar nada.

| Segundo | Qué se lee | Qué se mueve |
|---|---|---|
| 0 a 2 | ¿Qué reforma sube más el precio? | La pregunta entra línea a línea y se recoge arriba |
| 2 a 6 | Ventanas, baño, cocina | Tres edificios crecen planta a planta |
| 6 a 9 | Gana la cocina | Se apagan dos y al tercero se le encienden las ventanas |

**Busca una imagen que explique el dato**, no un gráfico cualquiera: plantas de un edificio para los porcentajes, llaves para las ventas, pasos en
un camino para los plazos, metros cuadrados que se rellenan. En los 2 primeros segundos ya tiene que pasar algo.

## 2 · Elegir por dónde empezar
| Plantilla | Para qué | Qué se cambia |
|---|---|---|
| `plantillas/torres.html` | ranking, comparativa, antes y después | la lista `valores`, la pregunta y el final |
| `plantillas/plano.html` | ficha de una vivienda: el plano se dibuja y se levanta en 3D | `estancias` en metros, puertas, ventanas y ficha |
| `plantillas/pasos.html` | un proceso, plazos, consejos numerados | la lista `pasos` (de 3 a 5) |

Copia la plantilla a su carpeta de trabajo y cámbiale el bloque 1 (estilo) y el 2 (datos). Para otra idea, deja el motor (bloque 3) y escribe el
bloque 4 desde cero: recetas en `referencias/recetas.md`. **No entregues la plantilla con otros números y ya está**: adapta la imagen, la composición y
la forma de entrar a su familia de estilo.

## 3 · Tres fotogramas antes del vídeo
Instalación, una vez y dentro de la carpeta de trabajo: `npm install playwright-core` (hace falta Node, `ffmpeg` y tener Chrome o Edge).
```
node <skill>/scripts/renderizar.mjs mi-video.html --fotos 1 4 8
```
Míralos con `Read` y corrige antes de enseñarlos: textos cortados, cosas encima de otras, huecos muertos, letra pequeña. Después, enséñaselos.

## 4 · El vídeo
```
node <skill>/scripts/renderizar.mjs mi-video.html --salida mi-video.mp4
```
| Opción | Para qué |
|---|---|
| `--formato 1:1` | otro formato: `9:16`, `1:1` o `16:9` |
| `--datos datos.json` | cambiar los datos sin tocar la página (las fotos, con su ruta) |
| `--musica tema.mp3 --volumen 0.25` | música suya, con licencia. Baja sola al final |
| `--estilo otro.json` | probar otro estilo |

Sale en MP4 a 30 fotogramas por segundo. Antes de darlo por bueno, saca una hoja y mírala entera:
`ffmpeg -i mi-video.mp4 -vf "fps=2,scale=240:-1,tile=8x4" -frames:v 1 hoja.png`

Pregunta: «¿Qué cambiarías?», y apúntalo en su estilo.

## En la app de Claude o en ChatGPT (sin terminal)
1. Mismas preguntas y mismo guion en tabla.
2. Crea la **misma página HTML**: en Claude, como Artifact; en ChatGPT, en el lienzo o como archivo `.html` para descargar y abrir con doble clic.
   Un solo archivo, dibujado en un `<canvas>` con `pintar(t)`, y con botones **9:16**, **1:1**, **16:9** y **Reproducir**. Sin librerías de fuera.
   Si su letra no se carga, usa una parecida del sistema y dilo.
3. Explícale cómo pasarla a vídeo, de más fácil a más fino:
   - Abrir el archivo en Chrome y pulsar **Guardar vídeo** (las plantillas lo traen; dentro del chat puede estar bloqueado).
   - Grabar la pantalla mientras se reproduce: en Mac, Mayúsculas + Comando + 5; en Windows, Windows + Mayúsculas + R; o con el móvil.
   - Pedírselo a Claude Code o a Codex con esta skill: «pásame este HTML a vídeo».
