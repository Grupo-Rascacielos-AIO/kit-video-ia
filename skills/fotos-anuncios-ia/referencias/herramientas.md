# Cómo usarla con cada IA

El prompt sirve para todas. Cambia dónde se pega y cómo se adjunta tu foto.

Aquí no hay precios. Cambian a menudo y dependen de tu plan. Míralo en la web de cada una antes de empezar. Los botones también cambian de sitio: si no ves uno, busca el que más se parezca.

## Cuál elijo

| Si quieres | Usa |
|---|---|
| Que se parezca a ti y elegir el formato exacto | Higgsfield con Nano Banana Pro |
| Lo más fácil, hablando y corrigiendo | ChatGPT |
| La que ya pagas | Esa. Mira «Cualquier otra» |

## Higgsfield con Nano Banana Pro

**A mano, en su web:**
1. Entra en higgsfield.ai con tu cuenta y abre la parte de imagen.
2. En el modelo, elige **Nano Banana Pro**. Si hay uno más nuevo de la misma familia, también vale.
3. Adjunta tu foto como referencia. Mejor de 2 a 4 fotos tuyas, nítidas y con luz de día.
4. Pega el prompt.
5. Elige la proporción en el menú: **4:5**, **9:16** o **16:9**. No la dejes solo escrita.
6. Elige calidad **2K**. Sobra para anuncios.
7. Mira cuánto cuesta en el propio botón antes de pulsar. Haz una sola imagen para probar.

**Con Claude, para que lo haga él:**
- En la app: entra en los conectores de Claude, añade uno personalizado, llámalo Higgsfield y pega la dirección que da su página oficial, higgsfield.ai/mcp. Inicia sesión tú.
- En Claude Code: en esa misma página está cómo instalar su programa. Se inicia sesión en el navegador.
- Claude te dice el coste, tú dices que sí y él la lanza. Nunca pegues claves en el chat.

**Notas para Claude** (con el programa de Higgsfield instalado):
- `higgsfield model get nano_banana_2` enseña las opciones. Ese es hoy el nombre interno de Nano Banana Pro. Compruébalo, porque puede cambiar.
- `higgsfield generate cost nano_banana_2 --prompt "..." --aspect_ratio 4:5 --resolution 2k` dice el coste **sin gastar**. Úsalo siempre antes de pedir el sí.
- Si una foto adjunta da error al enviarla, súbela antes con `higgsfield upload create foto.jpg --json` y usa el `id` que devuelve.
- Al leer la respuesta, no confundas la foto de referencia con el resultado.

**Prompt:** usa el completo, con las diez partes. Si no se parece a ti, acorta la escena y pon lo de la cara al principio.

## ChatGPT

1. Abre un chat, o entra en **Imágenes**.
2. Pulsa para adjuntar y sube tu foto. En algunas cuentas puedes guardarla como referencia para no subirla cada vez.
3. Pega el prompt.
4. Elige la proporción en el menú, o escríbela en la primera línea: «Imagen vertical 4:5».
5. Para corregir, díselo en el mismo chat: «Cambia solo la mano derecha. Lo demás, igual». En la web también puedes señalar el punto de la imagen.
6. Para otro formato, prueba la opción de cambiar el tamaño. Después revisa el texto y la cara, porque puede rehacerlos.

**Prompt:** entiende muy bien frases normales. Deja las diez partes y añade al principio: «Crea una imagen con esta descripción. No me hagas preguntas y no cambies el texto entre comillas».

**Ojo:** descarga la imagen y comprueba la medida. A veces la proporción no es la que pediste. Cuántas puedes hacer depende de tu plan.

## Cualquier otra

Gemini, Canva, Firefly, Midjourney, Freepik o la que tengas. Antes de pegar, mira cuatro cosas:

| Pregunta | Si la respuesta es no |
|---|---|
| ¿Deja adjuntar una foto tuya? | Haz ideas sin tu cara y pon tu foto de verdad después |
| ¿Deja elegir 4:5, 9:16 y 16:9? | Pide la más parecida, con aire alrededor, y termina en Canva |
| ¿Escribe bien en español? | Pide la foto sin texto y pon tú las letras |
| ¿Te deja usar las imágenes en anuncios? | No la uses para esto. Míralo en sus condiciones |

**Prompt corto**, para las que se lían con textos largos:

```text
[Qué se ve y qué está pasando], en [lugar concreto de tu zona]. Fotografía [plano y lente]. Luz [de dónde viene y cómo es]. Colores [dos colores] con un solo detalle en [tu color]. Texturas de [dos materiales]. [Zona] vacía y limpia. Sin texto, sin logos, sin marcas.
```

## Lo que ninguna hace bien

- **Tu logo.** Lo inventa. Ponlo tú después.
- **Teléfonos, precios y webs.** Baila números. Ponlos tú después.
- **Un sitio real solo con el nombre.** Hace uno parecido. Adjunta una foto tuya de ese lugar.
- **Medir.** No sabe si en ese salón cabe un sofá de tres metros.
- **Garantizar tu cara.** Se parece más o menos. Decides tú, con tu foto al lado.
- **Decirte si algo es legal.** Eso lo compruebas tú.

## Cuida tus fotos

- No subas fotos con documentos, matrículas, caras de clientes o de menores, ni direcciones a la vista.
- Para subir fotos de la casa de un cliente, pídele permiso antes.
- Mira en los ajustes si la herramienta usa tus imágenes para aprender. Si puedes apagarlo, apágalo.
