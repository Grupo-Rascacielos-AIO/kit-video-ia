---
name: mi-estilo
description: Crea tu estilo de vídeo con 7 preguntas y tus referencias, te enseña 3 direcciones y lo guarda para las demás skills. «Quiero mi estilo», «cambia mis colores», «copia el ritmo de este reel».
---

# Mi estilo de vídeo

Las demás skills de este kit no traen un estilo de serie. Leen el de la persona, y se crea aquí, una sola vez.
Resultado: `~/.claude/mi-estilo-video.json` (lo leen los programas) y `mi-estilo-video.md` (lo lee la persona).

**Regla principal: que se reconozca a quien edita, no a quien hizo el kit.** Nada de estilos por defecto. Si la persona dice
«ponme lo que quieras», hazle igual tres preguntas (a quién le habla, qué ritmo le gusta, qué no soporta) y decide a partir de eso.

## Archivos
| Archivo | Para qué |
|---|---|
| `scripts/direcciones.py` | Dibuja 2 o 3 estilos uno al lado del otro, igual que saldrán en el vídeo |
| `scripts/mirar_referencia.py` | De un vídeo que le gusta: hoja de fotogramas y ritmo de cortes |
| `scripts/estilo.py` | Revisa que el estilo esté completo y escribe la copia para leer |
| `referencias/familias.md` | Las 4 familias de estilo y cómo mezclarlas. Léelo antes de proponer |
| `referencias/formato.md` | Los campos del JSON, uno a uno |
| `fuentes/` | 8 letras libres (licencia OFL) |

Los scripts necesitan Python con `pillow` y, para los vídeos, `ffmpeg` (instalación en la skill `editar-video`, paso 1).

## 1 · La entrevista (7 preguntas como mucho)
Todas en un mensaje, con opciones para contestar tipo «1b, 2a…». Si ya sabes algo, no lo preguntes. Ella puede contestar con sus palabras.

1. **¿A quién le hablas y dónde?** a) familias de tu barrio · b) quien busca una casa especial · c) inversores · d) otra cosa
2. **¿Qué quieres que piensen al verte?** a) «sabe mucho» · b) «va al grano» · c) «qué buen gusto» · d) «es de los nuestros»
3. **¿Tienes colores?** Pasa el logo, los códigos o el nombre de los colores. Si no: a) claros y naturales · b) oscuros · c) vivos · d) uno solo y lo demás neutro
4. **¿Qué letra te pega?** a) clásica, de libro · b) grande y gruesa · c) fina y limpia · d) escrita a mano · e) la de tu marca (dime cuál)
5. **¿Qué ritmo?** a) tranquilo, con pausas · b) normal · c) rápido, sin huecos
6. **¿Cómo quieres los textos?** Dónde (arriba, centro, abajo) y cómo (sueltos, en una caja, con una línea, en un papel)
7. **¿Qué NO quieres ver nunca?** (emojis, música, zooms, texto gigante…) ¿Y música, sí o no?

## 2 · Las referencias (de 1 a 3)
Pídelas en el mismo mensaje: «Pásame de 1 a 3 vídeos que te gusten y dime **qué** te gusta de cada uno: el ritmo, los textos, los
colores, cómo entran las cosas…». Vale un enlace, el archivo o una captura.
- **Archivo**: `python scripts/mirar_referencia.py video.mp4` y mira la hoja con `Read`.
- **Captura**: mírala tal cual.
- **Enlace**: si no puedes abrirlo, pide 3 o 4 capturas. No descargues vídeos de redes de otras personas.

De cada una apunta: qué es, qué le gusta y **qué cogemos** (solo ritmo, composición o manera de entrar).

> **No se copia una referencia tal cual.** Coge su ritmo o su composición y pásala por los colores, la letra y el sello de la persona.
> Nunca su logo, su música, sus textos, su plantilla exacta ni a la gente que sale. Si pide «igualito a este», dile qué parte coges y qué cambias.

## 3 · Tres direcciones de verdad distintas
Con sus respuestas y `referencias/familias.md` escribe 3 JSON en `mi-estilo-direcciones/`. Reglas:
- **Tres familias diferentes** (o una mezcla). Si dos se parecen con los ojos entornados, rehaz una.
- Cambian la letra, dónde va el texto, cómo entra y el ritmo, no solo el color.
- Los colores salen de lo que ha dicho. Una de las tres puede arriesgar; dile cuál.
- Cada una lleva un nombre corto y una frase que explique por qué sale de sus respuestas («Dijiste que hablas a familias y que odias los zooms…»).

Enséñalas con un fotograma suyo si lo tiene:
```
python scripts/direcciones.py 1.json 2.json 3.json --foto mi-fotograma.jpg --titular "Una frase suya"
```
Mira la imagen antes de enseñarla: que se lea todo y que no tape la cara. Acepta mezclas: «la 1 con la letra de la 3».

## 4 · Tu sello
Una decisión pequeña que se repite en todos sus vídeos y hace que se la reconozca sin ver el nombre. Propón 2 y que elija:
`marco` (línea alrededor) · `esquina` (cuña de color) · `progreso` (barra que avanza) · `punto` (punto que late) · `firma` (su nombre o su frase).
Añade en `descripcion` una costumbre suya que no sea gráfica: empezar siempre con una pregunta, acabar en silencio, enseñar siempre la llave…

## 5 · Guardar
1. Escribe `~/.claude/mi-estilo-video.json` con todos los campos de `referencias/formato.md`. Si ya existía, guarda antes una copia con la fecha.
2. `python scripts/estilo.py --comprobar --legible` hasta que diga que está completo.
3. Enséñale el resumen en una tabla corta y dile: «Listo. Ya puedes decir: edita este vídeo».

**Cambios**: «sube los textos», «quita la música», «más rápido». Cambia solo ese campo, apunta la fecha y el cambio en `historial` y vuelve a comprobar.
Tras cada vídeo, las otras skills preguntan qué cambiaría y lo apuntan aquí. Así el estilo se va haciendo suyo.

## En la app de Claude o en ChatGPT (sin terminal)
Haz la misma entrevista. Enseña las tres direcciones como una página (Artifact o lienzo) con tres pantallas verticales de muestra. Al final
entrega dos archivos para descargar, `mi-estilo-video.json` y `mi-estilo-video.md`, y dile: «Crea un Proyecto, súbelos ahí y trabaja siempre
dentro. Así no tendrás que repetirlo».
