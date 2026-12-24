import {makeProject} from '@motion-canvas/core';
import datos from '@datos';
import paneles from './escenas/paneles?scene';
import subtitulos from './escenas/subtitulos?scene';
import miniatura from './escenas/miniatura?scene';
import anuncio from './escenas/anuncio?scene';
import parabola from './escenas/parabola?scene';
import curso from './escenas/curso?scene';

// el mismo proyecto renderiza los paneles de datos (modo «paneles»), los subtitulos (modo «subtitulos»), las miniaturas
// (modo «miniatura») o los textos del estilo anuncio y del estilo parabola (modo «textos») segun el campo 'tipo' de motion.json
const tipo = (datos as {tipo?: string}).tipo;
// curso IA para abogados: tipo «curso», y la variante (curso_chat, curso_caso…) va en curso.escena
const escenas = {subtitulos, miniatura, anuncio, parabola, curso} as Record<string, typeof paneles>;
export default makeProject({scenes: [escenas[tipo ?? ''] ?? paneles]});
