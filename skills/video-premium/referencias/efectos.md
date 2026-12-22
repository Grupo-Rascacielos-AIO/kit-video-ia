# Los efectos de `plan.json`

Todos llevan `tipo` e `i` (segundo en que entra); casi todos, `f` (segundo en que sale). `x` e `y` van de 0 a 1. Con `"sonido": false` entra callado.
Los colores, las letras, la velocidad y el sonido salen del estilo: no se escriben aquí.

| Efecto | Para qué | Opciones |
|---|---|---|
| `titular` | La frase clave (6 palabras como mucho) | `texto`, `pequeno` (línea de apoyo), `y`, `tam` |
| `dato` | Una cifra | `a` (el número), `antes`, `despues`, `pie`, `decimales`, `y`, `x` |
| `fotos` | De 1 a 4 fotos de la casa | `fotos`: `[{"foto", "texto"}]`, `y`, `alto` (solo en `rotunda`) |
| `lista` | Cosas que se van nombrando | `puntos`: `[{"texto", "en", "dato"}]`, `y` |
| `etiqueta` | Dónde es, qué habitación es | `texto`, `y` |
| `subtitulo` | Una frase suelta con su estilo de subtítulos | `texto`, `y` |
| `fondo` | Tiñe el fondo con sus colores y deja a la persona natural (necesita recorte) | `fuerza` (de 0 a 1) |
| `cambio` | Su transición, para tapar un corte | `transicion` (si hoy quiere otra) |
| `acercar` | Un acercamiento de cámara | `cuanto` (0.08) |

`"capa": "detras"` pasa un título o una cifra por detrás de la persona (necesita recorte). Las fotos van detrás solas si hay recorte, para no taparle la cara.

## La misma línea en cada familia
| | `editorial` | `rotunda` | `lineas` | `a-mano` |
|---|---|---|---|---|
| `titular` | abajo a la izquierda, con una raya encima | bloques de color de lado a lado, línea a línea | arriba, centrado, entre cuatro esquinas | tira de papel torcida y subrayada |
| `dato` | cifra arriba y explicación al lado | franja maciza, el número salta | arco que se completa | círculo de rotulador |
| `fotos` | una ventana a la derecha | media pantalla | marco que se dibuja | instantáneas con cinta |
| `lista` | renglones con línea fina | barras que entran por los dos lados | línea que baja de punto en punto | papel con vistos |

## Cabecera
```json
{"video": "base.mov", "alfa": "alfa", "salida": "final.mp4", "camara": [[0, 1.0], [8, 1.05]], "centro": [0.5, 0.42], "efectos": []}
```
- `camara`: acercamiento lento, `[segundo, zoom]`. Quítalo si no quiere zooms.
- `musica`: `{"archivo": "tema.mp3", "volumen_db": -20}`. Si no lo pones, usa la de su estilo (si dijo que sí a la música). `false` = sin música.
- `estilo`: otro archivo de estilo solo para este vídeo.
- `sonidos_carpeta`: carpeta con sus propios sonidos (`barrido`, `golpe`, `tic`, `brillo`, `pop`, `subida`, `lapiz`).

## Repartir el tiempo
Empieza por la frase más fuerte y busca dónde hace falta ver algo para entenderla: ahí va el gráfico. Lo demás, sin nada. Entre un gráfico y el
siguiente deja respirar según su ritmo: `tranquilo` 1 o 2 segundos, `medio` medio segundo, `rapido` seguidos.
