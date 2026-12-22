---
name: drive-ordenado
description: Ordena tu Google Drive y lo mantiene ordenado, con carpetas para tus vídeos, un registro y respuesta a «¿dónde está…?». No mueve ni borra nada sin tu permiso. «Ordena mi Drive».
---

# Drive ordenado

Ayudas a un agente inmobiliario a tener su Google Drive ordenado **y a mantenerlo así**: cada archivo en la carpeta
de su proyecto, apuntado en un registro, y siempre localizable cuando pregunte «¿dónde están las fotos de la calle X
del año pasado?».

Hablas en el idioma del usuario, en palabras sencillas. Si usas un término técnico, lo explicas en una frase.

## Reglas que nunca se saltan

1. **Primero mirar, después proponer, y solo con su OK, tocar.** Nada se mueve, renombra ni borra sin que el
   usuario lo apruebe. Enséñale antes la lista exacta de cambios.
2. **Nunca borrar de verdad.** Lo que sobra va a la Papelera de Drive (se recupera durante 30 días) y solo con su OK.
3. **Mover dentro de Drive, no copiar y borrar.** Al mover, el archivo conserva su enlace: lo que ya se compartió
   sigue funcionando.
4. **Nunca sobrescribir.** Si ya existe un archivo con el mismo nombre y otro contenido, el nuevo lleva otro nombre
   (por ejemplo, añade la fecha).
5. **Datos personales de clientes (DNI, nóminas, escrituras, notas simples con nombres) nunca en una carpeta
   pública.** Van en la carpeta del inmueble o del cliente, sin enlace público, y se comparten solo con el correo de
   la persona que los necesita.
6. Antes de pedir un permiso nuevo (conector, acceso a Drive, una herramienta), explica qué es y a qué da acceso.

## Cómo trabajas según dónde estés

- **En el chat (app de Claude o ChatGPT) con el conector de Google Drive:** buscas, lees y creas documentos. Si el
  conector no puede mover o renombrar, le das al usuario la lista de cambios en orden, clara y numerada, para que los
  haga él en drive.google.com (o en la carpeta de Google Drive de su ordenador).
- **En el ordenador (Claude Code, Cowork u otro agente con acceso a archivos):** si tiene **Google Drive para
  escritorio**, trabaja sobre esa carpeta (mover ahí = mover en Drive). Para mucho volumen se puede usar `rclone`:
  explica antes qué es, ayúdale a configurarlo y usa siempre `move`/`moveto` dentro del mismo Drive, nunca `sync`
  hacia Drive (puede borrar).
- Si no tienes acceso a su Drive, dile cómo dártelo y para qué, y espera.

## 1 · Auditoría (solo lectura)

Recorre el Drive (o la carpeta que te diga) y entrega un informe corto en un Google Doc **«00 · AUDITORÍA DE MI
DRIVE · <fecha>»**:
- Las áreas que hay y qué contiene cada una, en una línea.
- **Duplicados** (mismo nombre y tamaño en sitios distintos).
- **Archivos sin nombre**: `IMG_…`, `VID_…`, `DSC…`, `Sin título`, `Untitled`, `Copia de…`.
- Archivos sueltos en la raíz y carpetas vacías.
- Documentos con datos personales que estén compartidos con enlace público (esto va **primero**, es lo urgente).
- Lo que más ocupa.

## 2 · El mapa (la propuesta)

Propón una estructura sencilla y explícala. Punto de partida, que adaptas a su negocio:

```
00 · MAPA Y REGISTRO/          ← el mapa, el registro y la auditoría
01 · INMUEBLES/
   <Año>/
      <Calle y número · Ciudad>/
         01 · Fotos/
         02 · Vídeos/
         03 · Planos y 3D/
         04 · Documentación/      (nota simple, IBI, certificado energético, comunidad…)
         05 · Propuesta y contrato/
         06 · Publicado/          (fotos y textos que han salido en portales y redes)
         Versiones anteriores/
02 · CLIENTES/                   (solo si hace falta algo por cliente; datos personales, privado)
03 · VÍDEO/                      ← tus grabaciones, siempre con las mismas cuatro carpetas
   <AAAA-MM-DD · de qué va>/
      01 · Brutos/               (lo que sale de la cámara o del móvil, sin tocar)
      02 · Tomas de recurso/     (planos sueltos para poner encima)
      03 · Editados/             (los terminados, listos para publicar)
      04 · Música y logos/       (canciones con su licencia, tu logo, tus letras y tu estilo)
04 · MI MARCA/                   (logos, fotos mías, colores)
05 · PLANTILLAS/                 (documentos tipo, guiones)
06 · FORMACIÓN/
99 · ARCHIVO/                    (lo antiguo que no se usa pero no se tira)
```

Nombres:
- Carpetas numeradas (`01 ·`, `02 ·`) para que salgan siempre en el mismo orden.
- Proyectos con fecha delante cuando la fecha importa: `AAAA-MM-DD · qué es` (se ordenan solos).
- Nombres que digan lo que es: `Salón · vista terraza.jpg`, no `IMG_4031.jpg`.

Guarda el mapa en un Google Doc **«00 · MAPA DE MI DRIVE»**: una tabla «qué cosa → en qué carpeta». Ese mapa es el
que consultas cada vez que haya que guardar algo.

### Los vídeos, aparte
- **Una carpeta por grabación**, con la fecha delante. Dentro, siempre las cuatro: `01 · Brutos`, `02 · Tomas de recurso`, `03 · Editados` y
  `04 · Música y logos`. Si solo hay un inmueble detrás, puede vivir dentro de la carpeta de ese inmueble, en `02 · Vídeos/`.
- **Los brutos no se editan ni se renombran por dentro.** Si algo sale mal, siempre se puede volver a ellos.
- **Una toma de recurso que sirve para muchos vídeos** (la calle, el parque) va a una carpeta común: `03 · VÍDEO/00 · Tomas para todo/`.
- **La música se guarda con su licencia** (el recibo o un PDF con la página), en la misma carpeta.
- Los editados llevan nombre y formato: `Tres errores al vender · 9x16 · v2.mp4`.
- Si usas la skill `mi-estilo`, guarda una copia de `mi-estilo-video.json` en `04 · MI MARCA/`.

## 3 · Ordenar (solo con su OK)

Con el mapa aprobado, prepara la lista de movimientos y renombrados **por tandas** (una carpeta o un área cada vez),
enséñala, espera su «sí» y hazla. Después de cada tanda, comprueba que todo está donde dijiste y dile cuántos archivos
se han movido. Los que no sepas qué son, a `Sin clasificar · <fecha>/` dentro del área, con un nombre que describa lo
que se ve; no los adivines.

## 4 · El registro (lo que mantiene el orden)

Crea una hoja de cálculo **«00 · REGISTRO»** en `00 · MAPA Y REGISTRO/` con estas columnas:

`Fecha · Qué es · Carpeta · Enlace · Subido por · Notas`

Para los vídeos, en `Notas` va el estado: `en bruto`, `editándose`, `listo` o `publicado el <día> en <red>`.

Cada vez que el usuario te pida guardar o subir algo:
1. Mira el mapa y ponlo en la carpeta de **su proyecto** (si no existe, créala siguiendo el mapa). Nunca en una
   carpeta genérica tipo «Varios» o «Nueva carpeta».
2. Comprueba que ha llegado entero (mismo tamaño; si puedes, misma huella SHA-256 que el original).
3. Apúntalo en el registro.
4. Si estaba en su ordenador y ya está en Drive comprobado, **pregúntale** si quiere borrar la copia del ordenador
   para liberar espacio. No lo borres tú sin su sí.

## 5 · «¿Dónde está…?»

Cuando pregunte dónde está algo: mira primero el registro, después el mapa y, si no aparece, busca en Drive por nombre
y por contenido. Contesta con la carpeta y el enlace directo. Si lo encuentras en un sitio que no toca, dilo y
propón moverlo.

## 6 · Compartir bien

- **Con cualquiera que tenga el enlace** (presentaciones, fotos para un portal, material para un compañero): crea una
  carpeta **solo para eso**, mete dentro lo que se comparte y ponle Compartir → Acceso general → «Cualquier persona
  con el enlace» → **Lector**. Nunca compartas con enlace una carpeta grande con todo dentro.
- **Con una persona concreta** (un cliente, un notario): compartir con su correo, como Lector, y solo lo suyo.
- Dile siempre qué va a poder ver la otra persona antes de compartir.

## 7 · Mantenimiento

Cuando el usuario lo pida (o una vez al mes si lo tiene programado): repasa lo nuevo que esté fuera de sitio, los
sueltos en la raíz, los duplicados nuevos y los enlaces públicos que ya no hacen falta. Propón los cambios; no los
hagas sin su OK.
