---
name: tomas-de-recurso
description: Revisa los vídeos y fotos que tienes en el ordenador o en Drive, te dice qué tomas sirven, las ordena sin borrar nada y pone la mejor encima de tu vídeo. «Ordena mis tomas», «ponme recursos».
---

# Tomas de recurso

Tomas de recurso son los planos que se ponen encima mientras alguien habla: la cocina, la calle, unas llaves. Con esta skill la persona sabe
**qué tiene**, lo tiene **ordenado** y puede ponerlo **encima de sus vídeos** en el segundo justo.

**Su estilo.** Para auditar y ordenar no hace falta. Para poner tomas encima de un vídeo sí: la duración de cada toma y la transición salen de
`~/.claude/mi-estilo-video.json`. Si no existe, PARA y haz la entrevista de la skill `mi-estilo`.

| Archivo | Qué hace |
|---|---|
| `scripts/auditar.py` | Mide cada archivo, saca tres fotogramas y señala duplicados y tomas flojas. No mueve nada |
| `scripts/etiquetar.py` | Junta miniaturas para mirarlas de golpe y guarda las etiquetas |
| `scripts/ordenar.py` | Propone carpetas (`--simular`), las aplica (`--aplicar`) o las deshace (`--deshacer`). Nunca borra |
| `scripts/poner-tomas.py` | Pone las tomas elegidas encima de un vídeo, con su ritmo y su transición |

Lo que genera queda en `.auditoria/`, dentro de la carpeta revisada. Hace falta `ffmpeg` y Python con `numpy` y `pillow` (skill `editar-video`, paso 1).

## Lo que pides
1. **Dónde están los vídeos.** Si no sabe la ruta, que arrastre la carpeta a la ventana.
2. **Qué suele grabar y qué le gusta enseñar**: detalles, espacios amplios, gente, barrio… Con eso eliges tomas que vayan con ella.
3. Para un vídeo concreto: el vídeo y, si quiere, **una referencia** de cómo le gusta que se mezclen las tomas con la cara.

Con Google Drive para ordenador instalado, la carpeta está en Mac en `~/Library/CloudStorage/` y en Windows suele ser la unidad `G:`.
**Ojo:** si los archivos están «solo en la nube», revisarlos los descarga. Pregunta cuánto ocupan y si hay sitio, ve por carpetas o usa `--saltar-nube`.

## 1 · Auditar
```
python scripts/auditar.py "<carpeta>"
```
De 1 a 2 segundos por vídeo. Avisa del tiempo antes. «Inservible» es orientativo: una toma de noche a propósito puede salir marcada.

## 2 · Etiquetar (mirándolas)
```
python scripts/etiquetar.py mosaico "<carpeta>"                    # 8 tomas por imagen
python scripts/etiquetar.py guardar "<carpeta>" etiquetas.json     # guarda cada tanda
python scripts/etiquetar.py resumen "<carpeta>"
```
```json
[{"id": "a1b2c3d4e5", "tema": "cocina", "inmueble": "Piso del parque", "calidad": 4, "plano": "detalle", "descripcion": "Mano abriendo un cajón, luz de mañana"}]
```
- La lista de temas está en `.auditoria/temas.txt` y se puede cambiar: que ponga los suyos.
- Calidad: 5, para un anuncio · 4, buena · 3, relleno · 2, si no hay otra · 1, no usar.
- Salta duplicados e inservibles. Con más de 200, pregunta por dónde empezar.
- Al acabar, dile qué tiene y **qué le falta por grabar**.

`.auditoria/catalogo.html` se abre con doble clic y tiene buscador y filtros.

## 3 · Ordenar (solo con su «sí»)
```
python scripts/ordenar.py "<carpeta>" --simular
python scripts/ordenar.py "<carpeta>" --aplicar
python scripts/ordenar.py "<carpeta>" --deshacer
```
Enseña la lista entera antes de aplicar. Nada se borra: lo dudoso va a `_revisar/`. Si la carpeta es compartida, avisa de que los demás también verán el cambio.

## 4 · Poner tomas encima de un vídeo
1. Lee lo que dice y en qué segundo (`transcripcion.json` de `editar-video`). Los tiempos tienen que ser **de ese mismo vídeo**, ya cortado.
2. Elige una toma por idea: del mismo inmueble, con la misma orientación, calidad 4 o 5 y sin repetir.
3. Escribe `tomas.json`. Si no pones `dura`, la decide su ritmo: tranquilo unos 4 s, medio unos 2,6 s, rápido unos 1,4 s.
```json
{"tomas": [{"en": 4.2, "archivo": "cocina.mp4", "desde": 1.5, "idea": "la cocina da al patio"}]}
```
4. Enséñale la lista (segundo · qué dice · qué toma) y comprueba: `python scripts/poner-tomas.py "<vídeo>" tomas.json --comprobar`
5. Crea el vídeo quitando `--comprobar`. Sale uno nuevo al lado; el sonido es el del original, sin tocar.
6. Mira tres fotogramas: uno dentro de cada toma y uno justo después.

**Cuántas:** depende de su estilo y de lo que cuente. Como guía, que se le vea la cara al empezar y al despedirse, y que ninguna toma esté de adorno.
Los subtítulos van **después** de las tomas, para que no los tapen: el `subtitulos.py` de `editar-video` se usa directamente sobre el vídeo con tomas (`poner-tomas.py` le deja al lado el `.palabras.json` que necesita).

## Reglas
- Nunca borrar. Nunca mover sin enseñar antes la lista.
- Solo tomas suyas o con licencia. Nada de portales, de otras agencias ni de redes de otros.
- Si se reconoce a clientes o vecinos, hace falta su permiso. Cuidado con documentos y direcciones que se lean.

## En la app de Claude o en ChatGPT (sin terminal)
Con el conector de Google Drive puedes listar sus vídeos por nombre, carpeta y fecha, y proponer un orden. No puedes verlos por dentro ni
montarlos. Para eso, Claude Code o Codex.
