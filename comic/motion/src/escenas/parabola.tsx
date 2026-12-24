// Textos del estilo parabola (comic/parabola.py, modo «textos»): el gancho grande al empezar (Archivo Black en mayusculas
// con contorno, la palabra clave en oro), la referencia de la cita (el versiculo va en los subtitulos, con su misma letra)
// sobre un degradado oscuro abajo, y la llamada final. Las zonas de seguridad (seguro.arriba,
// seguro.abajo y la columna de botones de la derecha, en fraccion del cuadro) dejan libre lo que tapan Shorts, Reels y TikTok.
import {Gradient, Layout, makeScene2D, Rect, Txt} from '@motion-canvas/2d';
import {all, easeInCubic, easeOutBack, easeOutCubic, sequence, ThreadGenerator, usePlayback} from '@motion-canvas/core';
import datos from '@datos';
import {Motion} from '../tipos';

const D = datos as Motion;
const PB = D.parabola!;
const C = (PB?.colores ?? {}) as NonNullable<Motion['parabola']>['colores'];
const W = D.ancho, H = D.alto, FPS = D.fps;
const K = W / 1080;          // las medidas fijas estan pensadas para 1080 de ancho: escalan con el render (1440, 2160)
const s = (n: number) => n / FPS;
const F_GANCHO = 'Archivo Black', F_TXT = 'Montserrat';

function* hasta(f: number): ThreadGenerator {
  while (usePlayback().frame < f) yield;
}
const limpia = (w: string) => w.toLocaleLowerCase('es').replace(/[¿?¡!.,:;«»"]/g, '');

export default makeScene2D(function* (view) {
  const util = W * (1 - 2 * 0.06 - PB.seguro.derecha * 0.35);          // ancho util (sin la columna de botones)
  const cx = -W * PB.seguro.derecha * 0.18;                             // algo a la izquierda

  function* gancho(): ThreadGenerator {
    const g = PB.gancho;
    if (!g.texto) return;
    yield* hasta(g.inicio);
    const palabras = g.texto.toLocaleUpperCase('es').split(/\s+/).filter((w) => w);
    const claves = new Set(g.clave.map(limpia));
    const n = Math.max(4, g.texto.length);
    const fs = Math.max(90 * K, Math.min(190 * K, Math.floor((util * 1.8) / (n * 0.68))));
    const fila = (
      <Layout layout direction={'row'} wrap={'wrap'} justifyContent={'center'} alignItems={'center'} gap={[fs * 0.28, 0]}
              width={util} x={cx} y={-H / 2 + H * (PB.seguro.arriba + 0.15)} />
    ) as Layout;
    const txts = palabras.map((w) => (
      <Txt text={w} fontFamily={F_GANCHO} fontSize={fs} lineHeight={fs * 1.05}
           fill={claves.has(limpia(w)) ? C.clave : C.texto} stroke={'#1E1408'} lineWidth={fs * 0.16} strokeFirst
           lineJoin={'round'} shadowColor={C.sombra} shadowBlur={fs * 0.4} shadowOffset={[0, fs * 0.06]} scale={0.6} opacity={0} />
    ) as Txt);
    for (const t of txts) fila.add(t);
    view.add(fila);
    yield* sequence(s(3), ...txts.map((t) => all(t.opacity(1, s(5)), t.scale(1, s(9), easeOutBack))));
    yield* hasta(g.fin - 6);
    yield* all(fila.opacity(0, s(6), easeInCubic), fila.y(fila.y() - fs * 0.2, s(6), easeInCubic));
    fila.remove();
  }

  function* cita(): ThreadGenerator {
    // el versiculo va en los subtitulos (Archivo Black en mayusculas, con contorno y la palabra que suena en oro; pedido
    // el 2026-12-11): aqui solo el degradado de abajo, que ayuda a leerlo sobre el decorado, y la referencia fija encima
    const c = PB.cita;
    if (!c) return;
    yield* hasta(c.inicio);
    const velo = (
      <Rect width={W} height={H * 0.52} y={H * 0.24} opacity={0}
            fill={new Gradient({type: 'linear', from: [0, -H * 0.26], to: [0, H * 0.26],
                                stops: [{offset: 0, color: 'rgba(20,12,4,0)'}, {offset: 0.38, color: C.tarjeta},
                                        {offset: 1, color: C.tarjeta}]})} />
    ) as Rect;
    const fs = Math.round(c.fs * 0.58);
    const ref = (
      <Txt text={`${c.ref}  ·  ${c.version}`.toLocaleUpperCase('es')} fontFamily={F_GANCHO} fontSize={fs} fill={C.ref}
           letterSpacing={Math.round(fs * 0.06)} stroke={C.sombra} lineWidth={fs * 0.2} strokeFirst lineJoin={'round'}
           x={c.x - W / 2} y={c.y - H / 2 - c.alto / 2 - fs * 0.9} opacity={0} />
    ) as Txt;
    view.add(velo); view.add(ref);
    const y0 = ref.y(); ref.y(y0 + c.fs * 0.33);
    yield* all(velo.opacity(1, s(10)), ref.opacity(1, s(10), easeOutCubic), ref.y(y0, s(10), easeOutCubic));
    yield* hasta(c.fin - 8);
    yield* all(ref.opacity(0, s(8), easeInCubic), velo.opacity(0, s(8)));
    ref.remove(); velo.remove();
  }

  function* cta(): ThreadGenerator {
    const c = PB.cta;
    if (!c.texto) return;
    yield* hasta(c.inicio);
    const k = K;
    const fs = Math.round(44 * k);
    const caja = (
      <Rect layout direction={'column'} alignItems={'center'} padding={[22 * k, 38 * k]} radius={60 * k} fill={C.tarjeta}
            stroke={C.tarjeta_borde} lineWidth={2 * k} x={cx} y={-H / 2 + H * (PB.seguro.arriba + 0.17)} opacity={0}>
        <Txt text={c.texto} fontFamily={F_TXT} fontWeight={700} fontSize={fs} fill={C.texto} textAlign={'center'} textWrap
             width={Math.min(util, c.texto.length * fs * 0.56)} />
      </Rect>
    ) as Rect;
    view.add(caja);
    const y0 = caja.y(); caja.y(y0 - 30 * k);
    yield* all(caja.opacity(1, s(10), easeOutCubic), caja.y(y0, s(12), easeOutCubic));
    yield* hasta(c.fin - 4);
    yield* caja.opacity(0, s(4));
  }

  yield* all(gancho(), cita(), cta());
  yield* hasta(D.frames);
});
