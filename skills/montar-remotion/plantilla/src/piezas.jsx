import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Img, cancelRender, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

const tope = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'};
const RAPIDEZ = {tranquilo: 1.5, medio: 1, rapido: 0.65};

// ───────── Letras
export const usarFuentes = (e) => {
  const [espera] = useState(() => delayRender('Cargando tus letras'));
  useEffect(() => {
    Promise.all([['Titulos', e.archivos.titulos], ['Texto', e.archivos.texto]].map(async ([n, a]) => {
      const f = new FontFace(n, `url("${staticFile(a)}")`);
      document.fonts.add(await f.load());
    })).then(() => continueRender(espera)).catch(cancelRender);
  }, [e, espera]);
};

// ───────── Colores de tu paleta que se leen encima de otro
const luz = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
const contraste = (a, b) => { const [x, y] = [luz(a), luz(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
const paleta = (e) => Object.values(e.colores);
const encimaDe = (e, fondo) => paleta(e).reduce((m, c) => (contraste(c, fondo) > contraste(m, fondo) ? c : m));
const claro = (e) => paleta(e).reduce((m, c) => (luz(c) > luz(m) ? c : m));
const oscuro = (e) => paleta(e).reduce((m, c) => (luz(c) < luz(m) ? c : m));
const mayus = (e, t) => (e.textos.mayusculas ? String(t).toUpperCase() : t);

// ───────── Cómo entra y sale cada cosa, según tu familia de estilo
const usarEntrada = (e, largo, retraso = 0) => {
  const f = useCurrentFrame() - retraso;
  const {fps} = useVideoConfig();
  const familia = e.mezcla || e.familia;
  const n = Math.round(12 * (RAPIDEZ[e.ritmo] || 1));
  const suave = interpolate(f, [0, n], [0, 1], {...tope, easing: (x) => 1 - (1 - x) ** 3});
  const bote = spring({frame: f, fps, durationInFrames: n + 8, config: {damping: familia === 'a-mano' ? 9 : 14}});
  const sale = interpolate(f + retraso, [largo - 6, largo], [1, 0], tope);
  const estilos = {
    editorial: {opacity: suave, transform: `translateY(${(1 - suave) * 34}px)`},
    rotunda: {opacity: Math.min(1, bote * 2), transform: `scale(${0.72 + bote * 0.28})`},
    lineas: {clipPath: `inset(-20% ${(1 - suave) * 104}% -20% -4%)`},
    'a-mano': {opacity: Math.min(1, bote * 2), transform: `rotate(${(1 - bote) * -9 - 1.6}deg) scale(${0.85 + bote * 0.15})`},
  };
  return {...(estilos[familia] || estilos.editorial), ...(f < 0 ? {opacity: 0} : {}), filter: sale < 1 ? `blur(${(1 - sale) * 8}px) opacity(${sale})` : undefined};
};

const lado = (e) => (e.textos.alineacion === 'izquierda' ? {textAlign: 'left', alignItems: 'flex-start'} : {textAlign: 'center', alignItems: 'center'});
// y = altura en % desde arriba. Zona segura: nada importante en el 12 % de arriba ni en el 20 % de abajo.
const Sitio = ({y, e, children}) => (
  <AbsoluteFill style={{top: `${y}%`, bottom: 'auto', height: 'auto', padding: '0 7%', display: 'flex', flexDirection: 'column', transform: 'translateY(-50%)', ...lado(e)}}>{children}</AbsoluteFill>
);
const sombra = '0 3px 26px rgba(0,0,0,.45), 0 1px 4px rgba(0,0,0,.4)';

// ───────── Piezas
export const Titular = ({p, estilo: e, largo}) => {
  const {width} = useVideoConfig();
  const a = usarEntrada(e, largo), b = usarEntrada(e, largo, 3);
  const letras = String(p.texto).length;
  const tam = width * (p.tam || (p.detras ? Math.min(0.3, 1.55 / letras) : letras > 22 ? 0.085 : 0.115));
  return (
    <Sitio y={p.y ?? (p.detras ? 24 : 30)} e={p.detras ? {...e, textos: {...e.textos, alineacion: 'centro'}} : e}>
      {p.pequeno ? <div style={{...a, font: `${width * 0.042}px Texto`, color: claro(e), textShadow: sombra, marginBottom: width * 0.012}}>{p.pequeno}</div> : null}
      <div style={{...b, font: `${tam}px/1 Titulos`, color: claro(e), textShadow: sombra, letterSpacing: '-.02em', whiteSpace: p.detras ? 'nowrap' : 'normal', textWrap: 'balance'}}>{mayus(e, p.texto)}</div>
      {!p.detras && e.familia !== 'a-mano' ? <div style={{...b, width: width * 0.16, height: width * 0.009, background: e.colores.acento, marginTop: width * 0.022}} /> : null}
    </Sitio>
  );
};

export const Cifra = ({p, estilo: e, largo}) => {
  const f = useCurrentFrame();
  const {width} = useVideoConfig();
  const a = usarEntrada(e, largo), b = usarEntrada(e, largo, 6);
  const correr = Math.min(Math.round(largo * 0.55), 30);
  const v = interpolate(f, [0, correr], [p.desde ?? 0, p.hasta], {...tope, easing: (x) => 1 - 2 ** (-9 * x)});
  const n = (f >= correr ? p.hasta : v).toFixed(p.decimales || 0).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return (
    <Sitio y={p.y ?? 58} e={e}>
      <div style={{...a, background: e.colores.fondo, color: contraste(e.colores.texto, e.colores.fondo) >= 4 ? e.colores.texto : encimaDe(e, e.colores.fondo), padding: `${width * 0.026}px ${width * 0.045}px`, borderRadius: e.familia === 'lineas' ? 0 : width * 0.028, borderBottom: `${width * 0.009}px solid ${e.colores.acento}`, boxShadow: '0 24px 60px rgba(0,0,0,.3)'}}>
        <div style={{font: `${width * 0.17}px/1 Titulos`, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap'}}>{p.antes || ''}{n}{p.despues || ''}</div>
        {p.pie ? <div style={{...b, font: `${width * 0.04}px/1.25 Texto`, marginTop: width * 0.012}}>{p.pie}</div> : null}
      </div>
    </Sitio>
  );
};

export const Fotos = ({p, estilo: e, largo}) => {
  const f = useCurrentFrame();
  const {width, fps} = useVideoConfig();
  const n = p.fotos.length;
  return (
    <Sitio y={p.y ?? 50} e={{...e, textos: {...e.textos, alineacion: 'centro'}}}>
      <div style={{display: 'flex', gap: width * 0.024, justifyContent: 'center'}}>
        {p.fotos.map((x, k) => {
          const b = spring({frame: f - k * 4, fps, config: {damping: 14}});
          const fuera = interpolate(f, [largo - 6, largo], [1, 0], tope);
          const giro = e.familia === 'a-mano' ? (k % 2 ? 3 : -3) : (k - (n - 1) / 2) * -14;
          return (
            <div key={k} style={{width: width * (n > 2 ? 0.27 : n > 1 ? 0.41 : 0.7), opacity: Math.min(1, b * 2) * fuera, transform: `perspective(1400px) ${e.familia === 'a-mano' ? `rotate(${giro}deg)` : `rotateY(${giro}deg)`} translateY(${(1 - b) * 130}px)`, background: claro(e), padding: width * 0.009, borderRadius: e.familia === 'lineas' ? 0 : width * 0.02, boxShadow: '0 26px 60px rgba(0,0,0,.38)'}}>
              <Img src={staticFile(x.archivo)} style={{width: '100%', aspectRatio: '3/4', objectFit: 'cover', display: 'block', borderRadius: 'inherit'}} />
              {x.texto ? <div style={{font: `${width * 0.034}px/1.2 Texto`, color: encimaDe(e, claro(e)), textAlign: 'center', padding: `${width * 0.012}px 0`}}>{x.texto}</div> : null}
            </div>
          );
        })}
      </div>
    </Sitio>
  );
};

export const Lista = ({p, estilo: e, largo}) => {
  const f = useCurrentFrame();
  const {width, fps} = useVideoConfig();
  const a = usarEntrada(e, largo);
  const tinta = encimaDe(e, e.colores.fondo);
  return (
    <Sitio y={p.y ?? 52} e={e}>
      <div style={{...a, width: '100%', background: e.colores.fondo, color: tinta, borderRadius: e.familia === 'lineas' ? 0 : width * 0.028, padding: width * 0.04, boxShadow: '0 24px 60px rgba(0,0,0,.3)', textAlign: 'left'}}>
        {p.puntos.map((x, k) => {
          const b = spring({frame: f - Math.round(((x.en ?? p.en + 0.3 + k * 0.5) - p.en) * fps), fps, config: {damping: 15}});
          return (
            <div key={k} style={{display: 'flex', alignItems: 'center', gap: width * 0.028, padding: `${width * 0.018}px 0`, opacity: Math.min(1, b * 1.6), transform: `translateX(${(1 - b) * 40}px)`, font: `${width * 0.05}px/1.2 Texto`}}>
              <span style={{width: width * 0.03, height: width * 0.03, borderRadius: e.familia === 'lineas' ? 0 : '50%', background: e.colores.acento, flex: 'none', transform: `scale(${b})`}} />
              <span style={{flex: 1}}>{x.texto}</span>
              {x.dato ? <b style={{fontFamily: 'Titulos'}}>{x.dato}</b> : null}
            </div>
          );
        })}
      </div>
    </Sitio>
  );
};

// ───────── Subtítulos con tu estilo
const TAM = {pequeno: 0.052, medio: 0.064, grande: 0.084};
const ALTO = {arriba: 21, centro: 50, abajo: 71};
const enGrupos = (ps, max) => {
  const g = [];
  ps.forEach((p, k) => {
    const u = g[g.length - 1], antes = ps[k - 1];
    if (!u || u.length >= max || /[.!?…:;]$/.test(antes.p) || p.i - antes.f > 0.6) g.push([p]); else u.push(p);
  });
  return g;
};

export const Subtitulos = ({palabras, estilo: e, callar, alto}) => {
  const {width, height, fps} = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const grupos = React.useMemo(() => enGrupos(palabras, e.textos.palabras || 4), [palabras, e]);
  if (callar.some(([a, b]) => t >= a && t < b)) return null;
  const k = grupos.findIndex((g, i) => t >= g[0].i - 0.04 && t < Math.min(g[g.length - 1].f + 0.35, grupos[i + 1]?.[0].i ?? 1e9));
  if (k < 0) return null;
  const caja = e.textos.caja, solida = caja === 'solida', papel = caja === 'papel', linea = caja === 'linea';
  const base = solida ? e.colores.fondo : papel ? claro(e) : oscuro(e);
  const tinta = solida || papel ? encimaDe(e, base) : claro(e);
  const marca = e.textos.resaltado === 'color' && contraste(e.colores.acento, base) < 2.4 ? 'caja' : e.textos.resaltado;
  const lienzo = {
    font: `${Math.min(width, height) * (TAM[e.textos.tamano] || TAM.medio)}px/1.18 Texto`, color: tinta, maxWidth: '100%', textWrap: 'balance',
    ...(solida || papel ? {background: base, padding: '.28em .55em', borderRadius: papel ? 2 : '.22em', transform: papel ? `rotate(${k % 2 ? 1.6 : -1.6}deg)` : undefined, boxShadow: papel ? '0 14px 30px rgba(0,0,0,.3)' : undefined} : {textShadow: sombra}),
    ...(linea ? {background: `${base}99`, border: `3px solid ${e.colores.segundo}`, padding: '.28em .55em'} : {}),
    ...(caja === 'subrayado' ? {borderBottom: `.09em solid ${e.colores.acento}`, paddingBottom: '.08em'} : {}),
  };
  return (
    <Sitio y={alto ?? (width > height ? {arriba: 14, centro: 50, abajo: 85}[e.textos.posicion] : ALTO[e.textos.posicion])} e={e}>
      <div style={lienzo}>
        {grupos[k].map((p, i) => {
          const suena = t >= p.i - 0.04 && t < (grupos[k][i + 1]?.i ?? p.f + 0.35) - 0.04;
          const extra = !suena ? {} : marca === 'color' ? {color: e.colores.acento} : marca === 'caja' ? {background: e.colores.acento, color: encimaDe(e, e.colores.acento), boxShadow: `0 0 0 .12em ${e.colores.acento}`, borderRadius: '.08em', textShadow: 'none'} : marca === 'subrayado' ? {boxShadow: `0 .1em 0 ${e.colores.acento}`} : {};
          return <React.Fragment key={i}><span style={extra}>{mayus(e, p.p)}</span>{' '}</React.Fragment>;
        })}
      </div>
    </Sitio>
  );
};

// ───────── Tu sello: la marca fija de tus vídeos
export const Sello = ({estilo: e}) => {
  const f = useCurrentFrame();
  const {width: w, height: h, durationInFrames: d} = useVideoConfig();
  const c = e.colores.acento, g = w * 0.009;
  const t = e.sello?.tipo;
  if (t === 'marco') return <AbsoluteFill style={{inset: w * 0.026, width: 'auto', height: 'auto', border: `${g * 0.6}px solid ${c}`}} />;
  if (t === 'esquina') return <AbsoluteFill style={{left: w * 0.05, top: h * 0.05, width: w * 0.1, height: w * 0.1, borderLeft: `${g}px solid ${c}`, borderTop: `${g}px solid ${c}`}} />;
  if (t === 'progreso') return <AbsoluteFill style={{top: 'auto', bottom: 0, height: g * 1.2, width: `${((f + 1) / d) * 100}%`, background: c}} />;
  if (t === 'punto') return <AbsoluteFill style={{left: w * 0.06, top: h * 0.055, width: w * 0.026, height: w * 0.026, borderRadius: '50%', background: c}} />;
  if (t === 'firma' && e.sello.texto) return <AbsoluteFill style={{left: w * 0.06, top: h * 0.05, width: 'auto', height: 'auto', font: `${w * 0.034}px Texto`, color: claro(e), textShadow: sombra}}>{e.sello.texto}</AbsoluteFill>;
  return null;
};
