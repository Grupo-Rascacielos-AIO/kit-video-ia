"""Escribe .auditoria/catalogo.html: una página para mirar el catálogo con doble clic.

No necesita internet ni servidor: los datos van dentro de la página y las
miniaturas se leen de la carpeta miniaturas/ que está al lado.
"""
import json
from pathlib import Path

PLANTILLA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Catálogo de tomas</title>
<style>
:root { --fondo:#f6f5f2; --tarjeta:#fff; --texto:#1d1d1f; --suave:#6b6b70; --borde:#e2e0db;
        --acento:#1f5c4a; --aviso:#b3261e; --chip:#ecebe6; }
@media (prefers-color-scheme: dark) {
  :root { --fondo:#141414; --tarjeta:#1f1f1f; --texto:#f2f2f2; --suave:#a0a0a6; --borde:#333;
          --acento:#7cc4a8; --aviso:#ff8a80; --chip:#2b2b2b; }
}
* { box-sizing: border-box; }
body { margin:0; font:15px/1.45 -apple-system, "Segoe UI", Roboto, sans-serif; background:var(--fondo); color:var(--texto); }
header { position:sticky; top:0; z-index:2; background:var(--fondo); border-bottom:1px solid var(--borde); padding:14px 16px; }
h1 { margin:0 0 4px; font-size:20px; }
.resumen { color:var(--suave); font-size:13px; margin-bottom:10px; }
.filtros { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.chip { border:1px solid var(--borde); background:var(--chip); color:var(--texto); border-radius:999px; padding:5px 11px; font-size:13px; cursor:pointer; }
.chip.activo { background:var(--acento); border-color:var(--acento); color:#fff; }
.chip small { opacity:.75; }
input[type=search], select { border:1px solid var(--borde); background:var(--tarjeta); color:var(--texto); border-radius:8px; padding:6px 10px; font-size:14px; }
label.caja { font-size:13px; color:var(--suave); display:flex; gap:5px; align-items:center; }
main { padding:16px; display:grid; gap:14px; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); }
.toma { background:var(--tarjeta); border:1px solid var(--borde); border-radius:12px; overflow:hidden; display:flex; flex-direction:column; }
.toma img { width:100%; height:150px; object-fit:contain; background:#000; display:block; }
.cuerpo { padding:10px 12px 12px; display:flex; flex-direction:column; gap:5px; }
.nombre { font-weight:600; word-break:break-all; font-size:13px; }
.desc { font-size:14px; }
.datos { color:var(--suave); font-size:12px; }
.etiquetas { display:flex; flex-wrap:wrap; gap:4px; }
.etq { background:var(--chip); border-radius:6px; padding:2px 7px; font-size:12px; }
.etq.tema { background:var(--acento); color:#fff; }
.aviso { color:var(--aviso); font-size:12px; font-weight:600; }
.estrellas { color:#c8901a; letter-spacing:1px; }
.vacio { grid-column:1/-1; text-align:center; color:var(--suave); padding:40px; }
@media (max-width:480px) { main { grid-template-columns:1fr; } }
</style>
</head>
<body>
<header>
  <h1>Catálogo de tomas</h1>
  <div class="resumen" id="resumen"></div>
  <div class="filtros" id="temas"></div>
  <div class="filtros" style="margin-top:8px">
    <input type="search" id="buscar" placeholder="Buscar (nombre, inmueble, descripción)">
    <select id="orientacion"><option value="">Cualquier orientación</option><option value="vertical">Vertical</option><option value="horizontal">Horizontal</option><option value="cuadrada">Cuadrada</option></select>
    <select id="calidad"><option value="0">Cualquier calidad</option><option value="3">3 o más</option><option value="4">4 o más</option><option value="5">Solo 5</option></select>
    <label class="caja"><input type="checkbox" id="ocultar" checked> Ocultar duplicados e inservibles</label>
  </div>
</header>
<main id="lista"></main>
<script>
const DATOS = __DATOS__;
const estado = { tema: "", texto: "", orientacion: "", calidad: 0, ocultar: true };
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const util = t => !(estado.ocultar && (t.duplicado_de || t.inservible));
function cuenta(tema) { return DATOS.tomas.filter(t => util(t) && (tema === "(sin etiquetar)" ? !t.tema : t.tema === tema)).length; }
function pintarTemas() {
  const caja = document.getElementById("temas");
  const lista = ["", ...DATOS.temas, "(sin etiquetar)"];
  caja.innerHTML = lista.map(t => {
    const n = t ? cuenta(t) : DATOS.tomas.filter(util).length;
    if (t && !n) return "";
    return `<button class="chip ${estado.tema === t ? "activo" : ""}" data-tema="${esc(t)}">${esc(t || "Todo")} <small>${n}</small></button>`;
  }).join("");
  caja.querySelectorAll("button").forEach(b => b.onclick = () => { estado.tema = b.dataset.tema; pintar(); });
}
function pasa(t) {
  if (estado.ocultar && (t.duplicado_de || t.inservible)) return false;
  if (estado.tema === "(sin etiquetar)" && t.tema) return false;
  if (estado.tema && estado.tema !== "(sin etiquetar)" && t.tema !== estado.tema) return false;
  if (estado.orientacion && t.orientacion !== estado.orientacion) return false;
  if (estado.calidad && !(Number(t.calidad) >= estado.calidad)) return false;
  if (estado.texto) {
    const h = [t.ruta, t.inmueble, t.inmueble_sugerido, t.descripcion, t.tema].join(" ").toLowerCase();
    if (!h.includes(estado.texto)) return false;
  }
  return true;
}
function tarjeta(t) {
  const dur = t.tipo === "video" ? `${Number(t.duracion || 0).toFixed(1)} s · ` : "foto · ";
  const cal = Number(t.calidad) ? `<span class="estrellas">${"★".repeat(t.calidad)}${"☆".repeat(5 - t.calidad)}</span>` : "";
  const etq = [t.tema ? `<span class="etq tema">${esc(t.tema)}</span>` : "",
               t.plano ? `<span class="etq">${esc(t.plano)}</span>` : "",
               (t.inmueble || t.inmueble_sugerido) ? `<span class="etq">${esc(t.inmueble || t.inmueble_sugerido)}</span>` : ""].join("");
  const avisos = (t.motivos || []).length ? `<div class="aviso">${esc(t.motivos.join(" · "))}</div>` : "";
  return `<article class="toma">
    ${t.miniatura ? `<img loading="lazy" src="${esc(t.miniatura)}" alt="">` : ""}
    <div class="cuerpo">
      <div class="nombre">${esc(t.ruta)}</div>
      ${t.descripcion ? `<div class="desc">${esc(t.descripcion)}</div>` : ""}
      <div class="etiquetas">${etq} ${cal}</div>
      <div class="datos">${dur}${esc(t.orientacion || "")} ${t.ancho ? `${t.ancho}×${t.alto}` : ""}${t.fps ? ` · ${t.fps} fps` : ""}${t.audio ? " · con audio" : ""} · ${esc((t.fecha || "").slice(0, 10))}</div>
      ${avisos}
    </div></article>`;
}
function pintar() {
  pintarTemas();
  const visibles = DATOS.tomas.filter(pasa);
  const total = DATOS.tomas.length;
  const malas = DATOS.tomas.filter(t => t.duplicado_de || t.inservible).length;
  const sin = DATOS.tomas.filter(t => !t.tema && !t.duplicado_de && !t.inservible).length;
  document.getElementById("resumen").textContent =
    `${total} archivos · ${malas} duplicados o inservibles · ${sin} sin etiquetar · auditado el ${DATOS.generado} · viendo ${visibles.length}`;
  document.getElementById("lista").innerHTML = visibles.length ? visibles.map(tarjeta).join("")
    : `<div class="vacio">No hay tomas con estos filtros.</div>`;
}
document.getElementById("buscar").oninput = e => { estado.texto = e.target.value.trim().toLowerCase(); pintar(); };
document.getElementById("orientacion").onchange = e => { estado.orientacion = e.target.value; pintar(); };
document.getElementById("calidad").onchange = e => { estado.calidad = Number(e.target.value); pintar(); };
document.getElementById("ocultar").onchange = e => { estado.ocultar = e.target.checked; pintar(); };
pintar();
</script>
</body>
</html>
"""


def escribir_html(destino, catalogo):
    campos = ["id", "ruta", "tipo", "duracion", "ancho", "alto", "orientacion", "fps", "fecha",
              "audio", "duplicado_de", "inservible", "motivos", "inmueble_sugerido", "tema",
              "inmueble", "calidad", "plano", "descripcion", "miniatura"]
    datos = {
        "generado": catalogo.get("generado", ""),
        "temas": catalogo.get("temas", []),
        "tomas": [{k: t.get(k) for k in campos} for t in catalogo.get("tomas", [])],
    }
    # </ dentro de un <script> rompería la página: se escapa.
    texto = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    Path(destino).write_text(PLANTILLA.replace("__DATOS__", texto), encoding="utf-8")
