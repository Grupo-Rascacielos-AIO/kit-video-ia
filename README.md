# Kit de vídeo con IA para agentes inmobiliarios

Diez skills gratis para ver y editar tus vídeos, crear vídeos animados y anuncios en foto, y tener tu Google Drive ordenado. Sirven con Claude, Claude Code, ChatGPT y Codex.

Una skill es una carpeta con instrucciones: le enseña a la IA a hacer bien una tarea concreta.

**Este kit no trae un estilo hecho.** Primero te pregunta quién eres, qué colores y qué letra usas, qué ritmo te gusta y qué vídeos te inspiran.
Con eso crea tu estilo y todo lo demás sale con él. Dos personas con el mismo kit no hacen el mismo vídeo.

## Las skills

| Skill | Qué hace | Cómo se pide |
|---|---|---|
| **mi-estilo** | Siete preguntas, tus referencias y tres direcciones para elegir. Empieza por aquí | «Quiero mi estilo de vídeo» |
| **editar-video** | Quita silencios, fallos y muletillas, pone subtítulos y saca reels de un vídeo largo | «Edita este vídeo» |
| **ver-videos** | La IA ve y escucha un vídeo y te explica el gancho, los cortes, los textos y el ritmo. También revisa el tuyo antes de publicarlo | «Mira este vídeo» |
| **tomas-de-recurso** | Revisa y ordena tus tomas, y pone la mejor encima de lo que dices | «Ordena mis tomas» |
| **video-premium** | Títulos, cifras, fotos y transiciones con tu estilo, delante o detrás de ti | «Edítalo premium» |
| **montar-remotion** | Prepara tu ordenador para editar y monta por capas, viéndolo en una línea de tiempo | «Prepara mi ordenador para editar» |
| **transiciones-ia** | La reforma que aparece, el boceto que se hace real. Con el coste por delante | «Hazme una transición con IA» |
| **videos-animados** | Infografías, rankings, procesos y fichas de casas que se mueven | «Hazme un vídeo animado de estos datos» |
| **fotos-anuncios-ia** | Fotos y anuncios con tu cara y tu marca, en tres formatos | «Hazme un anuncio en foto» |
| **drive-ordenado** | Ordena tu Drive y lo mantiene así, con sitio para tus vídeos | «Ordena mi Drive» |

## Qué necesitas

| Quieres | Dónde |
|---|---|
| Crear tu estilo, guiones, vídeos animados sencillos, textos para fotos, ordenar Drive | App de Claude o ChatGPT |
| Cortar, subtitular y montar vídeos de verdad | **Claude Code** o **Codex**, en tu ordenador |

La IA te ayuda a instalar los programas la primera vez. Tus vídeos no salen de tu ordenador.

| Programa | Para qué | Precio |
|---|---|---|
| ffmpeg | Corta y une | Gratis |
| Whisper | Escucha y escribe lo que dices | Gratis |
| Python y Node | Mueven los demás | Gratis |
| Remotion | Monta por capas, con línea de tiempo | Gratis hasta 3 personas en tu empresa. Con 4 o más, [licencia de pago](https://www.remotion.dev/docs/license) |
| yt-dlp | Abre un vídeo público para estudiarlo | Gratis |

Solo `montar-remotion` usa Remotion. Las demás funcionan sin él.

Las transiciones y las fotos con IA usan la herramienta que tú tengas; si es de pago, te avisa del coste antes.

## Instalar

**App de Claude**
1. Descarga [todas.zip](https://github.com/Grupo-Rascacielos-AIO/kit-video-ia/raw/main/zips/todas.zip) y ábrelo: dentro hay un ZIP por skill.
2. En Claude, entra en la configuración, busca el apartado de **Skills** y sube los ZIP uno a uno, sin descomprimirlos.
3. Abre un chat y escribe: «Quiero mi estilo de vídeo».

**Claude Code** (escribe estas dos líneas)
```
/plugin marketplace add Grupo-Rascacielos-AIO/kit-video-ia
/plugin install video-ia@kit-video-ia
```

**Codex**: dile «Instala las skills de https://github.com/Grupo-Rascacielos-AIO/kit-video-ia».

**ChatGPT**: crea un Proyecto, sube el archivo `SKILL.md` de la skill que quieras (está dentro de su ZIP) y pide: «Sigue estas instrucciones».

## Por dónde empezar
1. «Quiero mi estilo de vídeo». Ten a mano tu logo y uno o dos vídeos que te gusten.
2. Un vídeo corto, de un minuto: «Edita este vídeo».
3. Dile qué cambiarías. Lo apunta y el siguiente ya sale mejor.

## Ejemplos
En la carpeta [muestras](muestras) hay dos vídeos hechos enteros con `videos-animados`. Los datos y la vivienda son inventados.

## Tres reglas de la casa
- **Las referencias inspiran, no se copian.** Coge el ritmo o la composición y pásalo por tu marca.
- **Nada inventado.** Las cifras llevan su fuente o el rótulo «Datos de ejemplo». Lo creado con IA, «Recreación con IA».
- **Tus originales no se tocan.** Nada se borra ni se mueve sin tu permiso.

## Licencias
El kit es libre (MIT). Remotion no va dentro: se instala desde su sitio y tiene [su propia licencia](https://www.remotion.dev/docs/license). Las letras de las carpetas `fuentes/` vienen de Google Fonts con licencia SIL Open Font License; cada una lleva la suya al lado.

<sub>Para quien modifique el kit: `python3 scripts/empaquetar-zips.py` revisa las skills y vuelve a crear los ZIP.</sub>
