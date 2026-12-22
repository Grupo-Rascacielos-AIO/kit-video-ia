#!/usr/bin/env node
/* Pasa a vídeo un HTML de la skill videos-animados. No sube nada a ningún sitio.

   Instalación (una vez, dentro de la carpeta de trabajo):   npm install playwright-core
   También hace falta ffmpeg y tener instalado Chrome (o Edge).

   node renderizar.mjs mi-video.html --fotos 1 4 8                 tres fotogramas de prueba (PNG)
   node renderizar.mjs mi-video.html --salida mi-video.mp4         el vídeo entero
   Opciones: --formato 9:16|1:1|16:9 · --fps 30 · --datos datos.json · --estilo otro-estilo.json
             --musica cancion.mp3 (con licencia) · --volumen 0.25                                            */
import {createRequire} from 'node:module';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const aqui = path.dirname(fileURLToPath(import.meta.url));
const fallar = m => { console.error('ERROR: ' + m); process.exit(1); };
const args = process.argv.slice(2), op = {fotos: []}; let html;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--fotos') while (args[i + 1] && !args[i + 1].startsWith('--')) op.fotos.push(parseFloat(args[++i]));
  else if (args[i].startsWith('--')) op[args[i].slice(2)] = args[++i];
  else html = path.resolve(args[i]);
}
if (!html || !fs.existsSync(html)) fallar('Dime qué HTML quieres pasar a vídeo.');

// 1 · el estilo de quien lo usa: sin él no se hace nada
const rutaEstilo = op.estilo ? path.resolve(op.estilo) : process.env.MI_ESTILO_VIDEO || path.join(os.homedir(), '.claude', 'mi-estilo-video.json');
if (!fs.existsSync(rutaEstilo)) fallar('Todavía no tienes tu estilo guardado (mi-estilo-video.json).\nPara aquí y haz primero la entrevista de la skill «mi-estilo».');
const estilo = JSON.parse(fs.readFileSync(rutaEstilo, 'utf8'));
for (const k of ['fondo', 'texto', 'acento', 'segundo'])
  if (!/^#[0-9a-f]{6}$/i.test(estilo.colores?.[k] || '')) fallar(`En tu estilo falta el color «${k}» (formato #RRGGBB). Vuelve a la skill «mi-estilo».`);
if (!estilo.fuentes?.titulos || !estilo.fuentes?.texto) fallar('En tu estilo faltan las fuentes. Vuelve a la skill «mi-estilo».');

// 2 · datos aparte (opcional). Las fotos locales se meten dentro para que el navegador deje leer el lienzo
let datos = null;
if (op.datos) {
  const base = path.dirname(path.resolve(op.datos));
  const meter = v => {
    if (Array.isArray(v)) return v.map(meter);
    if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, meter(x)]));
    if (typeof v === 'string' && /\.(jpe?g|png|webp)$/i.test(v)) {
      const f = path.resolve(base, v); if (!fs.existsSync(f)) fallar('No encuentro la foto ' + v);
      const ext = path.extname(f).slice(1).toLowerCase().replace('jpg', 'jpeg');
      return `data:image/${ext};base64,` + fs.readFileSync(f).toString('base64');
    }
    return v;
  };
  datos = meter(JSON.parse(fs.readFileSync(op.datos, 'utf8')));
}

// 3 · fuentes: las del kit, las tuyas (~/.claude/fuentes-video) o las que estén junto al HTML
const limpio = s => s.toLowerCase().replace(/[^a-z0-9]/g, '');
const carpetas = [path.join(path.dirname(html), 'fuentes'), path.join(os.homedir(), '.claude', 'fuentes-video'), path.join(aqui, '..', 'fuentes')];
let css = '';
for (const nombre of new Set([estilo.fuentes.titulos, estilo.fuentes.texto])) {
  let archivo = null;
  for (const d of carpetas) {
    if (archivo || !fs.existsSync(d)) continue;
    archivo = fs.readdirSync(d).filter(f => /\.(ttf|otf|woff2?)$/i.test(f)).find(f => limpio(f.split('-')[0]) === limpio(nombre));
    if (archivo) archivo = path.join(d, archivo);
  }
  if (archivo) css += `@font-face{font-family:"${nombre}";src:url(data:font/ttf;base64,${fs.readFileSync(archivo).toString('base64')});font-weight:1 1000}\n`;
  else console.warn(`AVISO: no encuentro la fuente «${nombre}». Si está instalada en el ordenador se usa esa; si no, deja su .ttf en ~/.claude/fuentes-video/`);
}

// 4 · navegador
let chromium;
for (const base of [path.join(process.cwd(), 'x.js'), html, import.meta.url]) {
  try { ({chromium} = createRequire(base)('playwright-core')); break; } catch {}
}
if (!chromium) fallar('Falta una pieza gratuita. En la carpeta donde estás trabajando ejecuta:  npm install playwright-core');
let nav;
for (const channel of ['chrome', 'msedge', 'chromium']) { try { nav = await chromium.launch({channel, headless: true}); break; } catch {} }
if (!nav) fallar('No encuentro Chrome ni Edge en este ordenador. Instala Chrome y vuelve a probar.');
const pag = await nav.newPage({viewport: {width: 1200, height: 900}});
const errores = []; pag.on('pageerror', e => errores.push(e.message));
await pag.addInitScript(([e, d]) => { window.MI_ESTILO = e; if (d) window.MIS_DATOS = d; }, [estilo, datos]);
let texto = fs.readFileSync(html, 'utf8');
if (css) texto = texto.replace('</head>', `<style>${css}</style></head>`);
await pag.route('**/*', r => r.request().url() === pathToFileURL(html).href ? r.fulfill({contentType: 'text/html; charset=utf-8', body: texto}) : r.continue());
await pag.goto(pathToFileURL(html).href);
await pag.evaluate(() => window.listo).catch(() => {});
if (errores.length) { await nav.close(); fallar('El HTML da un error: ' + errores[0]); }
if (op.formato) await pag.evaluate(f => window.formato(f), op.formato);
const {duracion} = await pag.evaluate(() => window.VIDEO), fps = parseInt(op.fps || 30);
const foto = async t => Buffer.from((await pag.evaluate(t => { window.pintar(t); return document.getElementById('lienzo').toDataURL('image/png'); }, t)).split(',')[1], 'base64');
const sinExt = html.replace(/\.html?$/i, '');

if (op.fotos.length) {
  for (const t of op.fotos) { const f = `${sinExt}-${t.toFixed(1)}s.png`; fs.writeFileSync(f, await foto(t)); console.log('Fotograma: ' + f); }
  await nav.close();
} else {
  const salida = path.resolve(op.salida || sinExt + '.mp4'), total = Math.round(duracion * fps);
  const ff = ['-nostdin', '-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'png', '-framerate', String(fps), '-i', '-'].filter(x => x !== '-nostdin');
  if (op.musica) ff.push('-i', path.resolve(op.musica));
  ff.push('-map', '0:v', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709');
  if (op.musica) ff.push('-map', '1:a', '-af', `volume=${op.volumen || 0.25},afade=t=in:d=0.3,afade=t=out:st=${Math.max(0, duracion - 1)}:d=1`, '-c:a', 'aac', '-b:a', '192k');
  ff.push('-t', String(duracion), '-map_metadata', '-1', '-movflags', '+faststart', salida);
  const p = spawn('ffmpeg', ff, {stdio: ['pipe', 'inherit', 'inherit']});
  p.on('error', () => fallar('No encuentro ffmpeg. Instálalo y vuelve a probar.'));
  p.stdin.on('error', () => {});
  const fin = once(p, 'close'), t0 = Date.now();
  for (let k = 0; k < total; k++) {
    if (!p.stdin.write(await foto(k / fps))) await once(p.stdin, 'drain');
    if (k && k % (fps * 2) === 0) console.log(`${Math.round(k / total * 100)} %`);
  }
  p.stdin.end(); const [codigo] = await fin; await nav.close();
  if (codigo) fallar('ffmpeg no ha podido unir los fotogramas.');
  console.log(`Listo: ${salida} · ${duracion} s · ${Math.round((Date.now() - t0) / 1000)} s de trabajo`);
}
