import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cifra, Fotos, Lista, Sello, Subtitulos, Titular, usarFuentes} from './piezas.jsx';

const esFoto = (a) => /\.(jpe?g|png|webp)$/i.test(a);
const lleno = {width: '100%', height: '100%', objectFit: 'cover'};
const tope = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'};

// Cada toma dura un número entero de fotogramas: así la voz no se retrasa aunque haya muchos cortes.
export const colocar = (plan, fps) => {
  let n = 0;
  return plan.tomas.map((t) => {
    const largo = Math.max(1, Math.round((t.hasta - t.desde) * fps));
    n += largo;
    return {...t, inicio: n - largo, largo};
  });
};
export const duracion = (plan, fps) => colocar(plan, fps).reduce((s, t) => s + t.largo, 0);

// Las palabras se mueven con los cortes: si cambias una toma, los subtítulos la siguen.
const mover = (palabras, tomas, fps) => {
  const de = palabras.archivo;
  return tomas.filter((t) => t.archivo === de).flatMap((t) => (palabras.palabras || [])
    .filter((p) => p.i >= t.desde - 0.02 && p.i < t.hasta)
    .map((p) => ({...p, i: t.inicio / fps + p.i - t.desde, f: t.inicio / fps + Math.min(p.f, t.hasta) - t.desde})));
};

const Toma = ({t, transicion, primera, zoom}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const entra = primera || transicion !== 'empuje' ? 0 : interpolate(f, [0, 8], [100, 0], {...tope, easing: (x) => 1 - (1 - x) ** 3});
  const escala = interpolate(f, [0, t.largo], zoom);
  return (
    <AbsoluteFill style={{transform: `translateX(${entra}%)`}}>
      <OffthreadVideo src={staticFile(t.archivo)} trimBefore={Math.round(t.desde * fps)} muted={t.sin_voz === true}
        style={{...lleno, objectPosition: `${(t.centro_x ?? 0.5) * 100}% 50%`, transform: `scale(${escala})`}} />
    </AbsoluteFill>
  );
};

// El paso de un plano a otro, dibujado encima del corte.
const Paso = ({tipo, color}) => {
  const f = useCurrentFrame();
  if (tipo === 'fundido') return <AbsoluteFill style={{background: color, opacity: interpolate(f, [0, 5, 10], [0, 0.9, 0], tope)}} />;
  if (tipo === 'barrido') return <AbsoluteFill style={{background: color, transform: `translateX(${interpolate(f, [0, 5, 10], [-100, 0, 100], tope)}%)`}} />;
  return null;
};

const Encima = ({e}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const largo = Math.round(e.dura * fps);
  const estilo = {...lleno, transform: `scale(${interpolate(f, [0, largo], [1.02, 1.09])})`};
  return (
    <AbsoluteFill style={{opacity: interpolate(f, [0, 3], [0, 1], tope), overflow: 'hidden'}}>
      {esFoto(e.archivo) ? <Img src={staticFile(e.archivo)} style={estilo} />
        : <OffthreadVideo muted src={staticFile(e.archivo)} trimBefore={Math.round((e.desde || 0) * fps)} style={estilo} />}
    </AbsoluteFill>
  );
};

const Musica = ({m}) => {
  const {fps, durationInFrames: d} = useVideoConfig();
  const v = m.volumen ?? 0.12;
  return <Audio loop src={staticFile(m.archivo)} volume={(f) => interpolate(f, [0, fps * 0.4, d - fps, d], [0, v, v, 0], tope)} />;
};

const PIEZAS = {titular: Titular, cifra: Cifra, fotos: Fotos, lista: Lista};

export const Montaje = ({plan, estilo, palabras}) => {
  const {fps} = useVideoConfig();
  usarFuentes(estilo);
  const tomas = useMemo(() => colocar(plan, fps), [plan, fps]);
  const dichas = useMemo(() => mover(palabras, tomas, fps), [palabras, tomas, fps]);
  const s = (x) => Math.round(x * fps);
  const zoom = plan.camara || [1, 1.05];
  const piezas = (plan.piezas || []).filter((p) => PIEZAS[p.tipo]);
  const pinta = (p, k) => {
    const Pieza = PIEZAS[p.tipo];
    return <Sequence key={k} name={`${p.tipo}: ${p.texto || p.despues || p.pie || ''}`} from={s(p.en)} durationInFrames={s(p.dura)}><Pieza p={p} estilo={estilo} largo={s(p.dura)} /></Sequence>;
  };
  return (
    <AbsoluteFill style={{background: estilo.colores.fondo, overflow: 'hidden'}}>
      {tomas.map((t, k) => (
        <Sequence key={k} name={`Toma ${k + 1}`} from={t.inicio} durationInFrames={t.largo}>
          <Toma t={t} zoom={zoom} transicion={estilo.transicion} primera={k === 0} />
        </Sequence>
      ))}
      {(plan.encima || []).map((e, k) => <Sequence key={k} name={`Encima: ${e.archivo}`} from={s(e.en)} durationInFrames={s(e.dura)}><Encima e={e} /></Sequence>)}
      {piezas.filter((p) => p.detras).map(pinta)}
      {/* La persona recortada: tapa lo que va detrás. Lleva el mismo zoom que la toma de debajo. */}
      {plan.persona ? (
        <Sequence name="Persona recortada" from={s(plan.persona.en)} durationInFrames={s(plan.persona.dura)}>
          <Persona p={plan.persona} toma={tomas.find((t) => s(plan.persona.en) >= t.inicio && s(plan.persona.en) < t.inicio + t.largo)} zoom={zoom} />
        </Sequence>
      ) : null}
      {tomas.slice(1).map((t, k) => <Sequence key={k} name="Paso" from={Math.max(0, t.inicio - 5)} durationInFrames={10}><Paso tipo={estilo.transicion} color={estilo.colores.acento} /></Sequence>)}
      <Sello estilo={estilo} />
      {piezas.filter((p) => !p.detras).map(pinta)}
      {plan.subtitulos === false ? null : <Subtitulos palabras={dichas} estilo={estilo} callar={plan.sin_subtitulos || []} alto={plan.subtitulos_y} />}
      {plan.musica?.archivo ? <Musica m={plan.musica} /> : null}
    </AbsoluteFill>
  );
};

const Persona = ({p, toma, zoom}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!toma) return null;
  const escala = interpolate(f + Math.round(p.en * fps) - toma.inicio, [0, toma.largo], zoom);
  return <OffthreadVideo transparent muted src={staticFile(p.archivo)} style={{...lleno, objectPosition: `${(toma.centro_x ?? 0.5) * 100}% 50%`, transform: `scale(${escala})`}} />;
};
