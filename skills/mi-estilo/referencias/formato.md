# El archivo `mi-estilo-video.json`

Todos los campos marcados con * son obligatorios. Sin ellos, las demás skills paran.

```json
{
  "version": 1,
  "nombre": "",
  "familia": "",
  "mezcla": "",
  "colores": {"fondo": "#RRGGBB", "texto": "#RRGGBB", "acento": "#RRGGBB", "segundo": "#RRGGBB"},
  "fuentes": {"titulos": "", "texto": ""},
  "textos": {"posicion": "", "alineacion": "", "caja": "", "tamano": "", "mayusculas": false, "palabras": 4, "resaltado": ""},
  "ritmo": "",
  "transicion": "",
  "musica": {"usar": false, "archivo": "", "volumen_db": -20},
  "sello": {"tipo": "", "texto": "", "descripcion": ""},
  "no_quiero": [],
  "referencias": [{"que": "", "me_gusta": "", "cogemos": ""}],
  "edicion": {"coletillas": [], "correcciones": {}, "duracion_reel": [20, 45]},
  "historial": []
}
```

| Campo | Valores | Qué cambia |
|---|---|---|
| `familia` * | `editorial`, `rotunda`, `lineas`, `a-mano` | composición de títulos, cifras, fotos y listas |
| `mezcla` | otra familia o vacío | de quién coge el movimiento y el sonido |
| `colores` * | cuatro códigos | todo |
| `fuentes` * | nombre de la fuente | títulos y textos |
| `textos.posicion` * | `arriba`, `centro`, `abajo` | altura de los subtítulos |
| `textos.alineacion` * | `izquierda`, `centro` | |
| `textos.caja` * | `ninguna`, `solida`, `linea`, `subrayado`, `papel` | lo que lleva detrás el texto |
| `textos.tamano` * | `pequeno`, `medio`, `grande` | |
| `textos.palabras` | de 1 a 8 | palabras en cada golpe de subtítulo |
| `textos.resaltado` * | `color`, `caja`, `subrayado`, `no` | la palabra que está sonando |
| `ritmo` * | `tranquilo`, `medio`, `rapido` | pausas al cortar, velocidad de las entradas, duración de las tomas |
| `transicion` * | `corte`, `fundido`, `barrido`, `empuje` | cómo se pasa de un plano a otro |
| `sello.tipo` * | `marco`, `esquina`, `progreso`, `punto`, `firma` | la marca fija de sus vídeos |
| `musica.archivo` | ruta de una canción con licencia | solo suena si `usar` es `true` |
| `edicion.correcciones` | `{"ideal ista": "Idealista"}` | palabras que el ordenador oye mal |
| `edicion.coletillas` | `["o sea", "en plan"]` | muletillas que quiere quitar |
