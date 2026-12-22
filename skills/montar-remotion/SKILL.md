---
name: montar-remotion
description: Prepara tu ordenador para editar y monta vídeos por capas con Remotion. «Prepara mi ordenador para editar», «móntalo en Remotion», «quiero ver la línea de tiempo».
---

# Montar con Remotion

Remotion es un programa que monta vídeos en tu ordenador. La persona pide los cambios hablando, tú los escribes y ella los ve en una mesa de
montaje con su línea de tiempo: vídeo, tomas, títulos, cifras, fotos, subtítulos y música, cada cosa en su pista.

**Antes de nada, su estilo.** Si no existe `~/.claude/mi-estilo-video.json`, PARA y haz la entrevista de la skill `mi-estilo`.

## Cuál uso
| Quiere | Skill |
|---|---|
| Quitar silencios y poner subtítulos | `editar-video`. Más rápida y sin Remotion |
| Un montaje por capas que se retoca muchas veces, o verlo mientras se cambia | **Esta** |
| Un vídeo sin grabarse | `videos-animados` |

Lo normal es encadenarlas: `editar-video` limpia la toma y esta la viste.

## Archivos
| Archivo | Qué hace |
|---|---|
| `scripts/equipo.py` | Mira todo lo que hace falta para editar y dice cómo instalar lo que falte. No instala nada |
| `scripts/crear.py` | Prepara el montaje con su vídeo, sus colores y sus letras. Añade tomas, fotos o música |
| `plantilla/` | El proyecto de Remotion. Se copia, no se toca |

## La licencia, dila antes de instalar
Remotion es **gratis para una persona sola y para empresas de hasta 3 personas**. Con 4 o más hace falta su licencia de empresa, de pago
(https://www.remotion.dev/docs/license). Pregunta cuántas personas son en su negocio. Si son más de 3, díselo y que decida: el resto del kit
funciona sin Remotion.

## 1 · Preparar el ordenador
`python scripts/equipo.py`. Lee lo que falta, explícalo en una línea cada cosa («esto es para que la IA oiga lo que dices») e instálalo de uno en
uno con su permiso. Lo marcado como EXTRA, solo si lo va a usar. Vuelve a pasarlo hasta que no falte nada.

## 2 · Crear el montaje
```
python scripts/crear.py "<edicion-x/montado.mp4>"
cd remotion-montado
npm install
npm run estudio
```
Usa el vídeo **limpio y sin subtítulos** de `editar-video`: trae al lado `montado.palabras.json` y así los subtítulos salen solos. `npm run estudio`
abre la mesa en el navegador; déjalo abierto. Al guardar `plan.json`, la imagen cambia sola. Para añadir material:
```
python scripts/crear.py --medio "<cocina.mp4>" --en remotion-montado
```

## 3 · El plan
Todo el montaje está en `plan.json`. Los segundos cuentan desde el principio del montaje.
```json
{
  "formato": "9:16",
  "camara": [1, 1.05],
  "tomas": [{"archivo": "montado.mp4", "desde": 0, "hasta": 8.9}, {"archivo": "montado.mp4", "desde": 9.4, "hasta": 20}],
  "encima": [{"archivo": "cocina.mp4", "en": 3.3, "dura": 1.5}],
  "piezas": [
    {"tipo": "titular", "en": 0.2, "dura": 2, "pequeno": "En pleno centro", "texto": "Tu ático"},
    {"tipo": "cifra", "en": 5, "dura": 1.6, "hasta": 92, "despues": " m²", "pie": "Útiles"},
    {"tipo": "fotos", "en": 7, "dura": 2, "fotos": [{"archivo": "hoy.jpg", "texto": "Hoy"}, {"archivo": "reforma.jpg", "texto": "Recreación con IA"}]},
    {"tipo": "lista", "en": 10, "dura": 3, "puntos": [{"texto": "Terraza", "en": 10.2}, {"texto": "Garaje", "en": 11, "dato": "2"}]}
  ],
  "musica": {"archivo": "musica.mp3", "volumen": 0.12},
  "sin_subtitulos": [[0, 2]]
}
```
| Campo | Para qué |
|---|---|
| `tomas` | Los trozos que se ven y se oyen, en orden. `centro_x` (0 a 1) dice dónde está la cara si se recorta |
| `encima` | Tomas o fotos que tapan la imagen. La voz sigue |
| `piezas` | `y` la sube o la baja (en % desde arriba). `tam` cambia el tamaño del titular |
| `subtitulos` | `false` los quita. `subtitulos_y` los mueve solo en este vídeo |

Reglas de montaje:
- Escribe los tiempos leyendo `palabras.json`: cada pieza entra **con la palabra** que la explica, nunca después.
- Una idea, una pieza. Máximo dos cosas a la vez, y nunca encima de la cara.
- Nada importante en el 12 % de arriba ni en el 20 % de abajo: ahí van los botones de la app.
- Las cifras, con su fuente o «Datos de ejemplo». Lo hecho con IA, «Recreación con IA».
- La música, con licencia para lo que se va a publicar.

## 4 · Texto detrás de la persona (extra)
Necesita la skill `video-premium` y un trozo corto, de 2 a 4 segundos, dentro de una sola toma:
```
python scripts/crear.py --trozo 0 2.2 --en remotion-montado
python ../video-premium/scripts/recortar_persona.py remotion-montado/trozo.mov --salida remotion-montado/alfa
python scripts/crear.py --persona --en remotion-montado
```
Añade al plan la línea `persona` que te da y pon `"detras": true` en el titular. Una palabra corta, de 5 a 9 letras. Avisa antes: tarda de 1 a 3
segundos por fotograma. Mira 3 fotogramas del borde del pelo.

## 5 · Revisar y entregar
```
npm run foto -- --frame=45     una imagen, para mirar sin esperar
npm run prueba                 vídeo entero a la mitad de tamaño
npm run montar                 el bueno, en salida/final.mp4
```
Mira tú varios fotogramas antes de enseñar nada: que se lea, que no tape la cara y que cada pieza entre a tiempo. Enséñale la prueba, cambia lo que
pida y saca el bueno solo con su «sí». Una sola orden a la vez en cada carpeta.

## 6 · Ir más allá
Para piezas que la plantilla no trae, edita `src/piezas.jsx` en **su** montaje. Las instrucciones oficiales de Remotion para tu IA se instalan
desde su sitio, dentro del montaje: `npx skills add remotion-dev/skills`. Los componentes sueltos que encuentre por internet, míralos por dentro antes.

## 7 · Aprender
Pregunta: **«¿Qué cambio para la próxima?»** y apúntalo en `mi-estilo-video.json`. El original no se toca nunca.
