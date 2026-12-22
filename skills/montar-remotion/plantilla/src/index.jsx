import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Montaje, duracion} from './Montaje.jsx';
import plan from '../plan.json';
import estilo from '../estilo.json';
import palabras from '../palabras.json';

const MEDIDAS = {'9:16': [1080, 1920], '4:5': [1080, 1350], '1:1': [1080, 1080], '16:9': [1920, 1080]};
const FPS = 30;

// Al guardar plan.json, la vista previa cambia sola.
const Raiz = () => {
  const [width, height] = MEDIDAS[plan.formato] || MEDIDAS['9:16'];
  return (
    <Composition id="Montaje" component={Montaje} fps={FPS} width={width} height={height}
      durationInFrames={duracion(plan, FPS)} defaultProps={{plan, estilo, palabras}} />
  );
};

registerRoot(Raiz);
