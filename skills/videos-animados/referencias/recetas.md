# Recetas para inventar escenas

Todas usan el motor de las plantillas: `tramo(t, empieza, dura)` da un número de 0 a 1, y `suave()`, `frena()` lo hacen natural.
`encajar()` busca el tamaño de letra que cabe, `escribe()` lo pinta, `zona()` da el sitio seguro y `sobre(color)` dice qué color se lee encima.

## Ideas por tipo de vídeo
| Tipo | Una imagen que lo explique | Cómo se mueve |
|---|---|---|
| Ranking | edificios por plantas, llaves apiladas, puertas de distinta altura | crecen de menor a mayor y al final manda uno |
| Comparativa de dos | una línea parte la pantalla y cada lado crece a su ritmo | la línea se corre hacia el que gana |
| Antes y después | el mismo dibujo con otra piel | una cortina que se arrastra |
| Proceso | un camino con paradas, un pasillo con puertas | el trazo avanza y se para |
| Letras en movimiento | la frase es el dibujo: «crece» crece, «baja» baja | palabra a palabra, con la voz o la música |
| Mapa de zonas | 4 o 5 manchas sencillas, sin calles, con su nombre | se colorean según el dato; una se levanta |
| Ficha de vivienda | el plano, la fachada, una llave | se dibuja, se levanta, se ilumina |
| Evolución de un precio | una línea que avanza con una casa encima | la cámara la sigue; el eje se ve y no engaña |

## Pasar una idea por cada familia
| | `editorial` | `rotunda` | `lineas` | `a-mano` |
|---|---|---|---|---|
| Fondo | liso y claro u oscuro, mucho aire | color macizo | cuadrícula fina | papel de puntos |
| Dibujo | formas grandes y pocas | bloques planos | solo trazo | trazo que tiembla y papeles |
| Entrada | funde y sube poco | golpe y tope | la línea se dibuja | salta y se asienta |
| Texto | pequeño, a la izquierda | llena la pantalla | fino, con números de medida | escrito, algo torcido |

## Un bloque de escenas mínimo
```js
function pintar(t) {
  const z = zona();
  c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1;
  c.fillStyle = TONO.fondo; c.fillRect(0, 0, W, H);
  const e = encajar(MAY('Una idea por escena'), z.w, z.h * .4, 200 * U);
  e.lineas.forEach((l, i) => {
    const p = frena(tramo(t, .2 + i * .15, .6 * RITMO));
    escribe(l, z.x, z.y + e.px * (i + 1) + (1 - p) * 60 * U, e.px, {alfa: p});
  });
}
```
Nada de `setInterval`, de `Math.random()` ni de animaciones CSS: todo depende de `t`. Para algo que parezca azar, `azar(número)`.

## Antes de entregar
- ¿Se entiende sin sonido? ¿Se lee en un móvil a un brazo de distancia?
- ¿La fuente o «Datos de ejemplo» se ve en todas las escenas con cifras?
- ¿Alguna escena está más de un segundo casi vacía?
- Con los ojos entornados, ¿se parece a otro vídeo suyo o a la plantilla? Tiene que parecerse a los suyos.
