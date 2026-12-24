// Textos del estilo anuncio (comic/anuncio.py, modo «textos»): el video no tiene voz, asi que cada escena lleva un
// titular breve en Playfair Display (las palabras clave en cursiva y en el color de acento) y, si lo hay, un apoyo en
// Montserrat en versalitas espaciadas, con una linea fina entre ambos. Entran palabra a palabra (sube y aparece) y se van
// con un fundido antes del corte. En el cierre, una cartela clara con la llamada a la accion, la firma y la web.
// Las zonas de seguridad (seguro.arriba / seguro.abajo, fraccion del alto) dejan libre lo que tapan Reels y TikTok.
import {Circle, Gradient, Layout, makeScene2D, Node, Rect, Txt} from '@motion-canvas/2d';
import {all, easeInCubic, easeOutCubic, sequence, ThreadGenerator, usePlayback, waitFor} from '@motion-canvas/core';
import datos from '@datos';
import {Motion, TextoAnuncio} from '../tipos';

const D = datos as Motion;
const A = D.anuncio!;
const C = (A?.colores ?? {}) as NonNullable<Motion["anuncio"]>["colores"];   // sin anuncio (miniaturas, paneles…) no se usa: no romper al importar
const W = D.ancho, H = D.alto, FPS = D.fps;
const s = (n: number) => n / FPS;
const F_TIT = 'Playfair Display', F_TXT = 'Montserrat';

function* hasta(f: number): ThreadGenerator {
  while (usePlayback().frame < f) yield;
}

/** tamano del titular: que quepa en 2 lineas del ancho util (Playfair ~0,5 em por letra) */
function tamTitular(t: string, ancho: number): number {
  const n = Math.max(6, t.length);
  return Math.max(64, Math.min(H > W ? 118 : 96, Math.floor((ancho * 2 * 0.9) / (n * 0.52))));
}

function yDe(posicion: string): number {
  const arriba = -H / 2 + H * A.seguro.arriba + H * 0.1;
  const abajo = H / 2 - H * A.seguro.abajo - H * 0.1;
  return posicion === 'arriba' ? arriba : posicion === 'abajo' ? abajo : -H * 0.04;
}

export default makeScene2D(function* (view) {
  const ancho = W * 0.82;

  function* texto(t: TextoAnuncio): ThreadGenerator {
    if (!t.titular) return;
    const fs = tamTitular(t.titular, ancho);
    const claves = new Set(t.clave.map((c) => c.toLocaleLowerCase('es').replace(/[¿?¡!.,]/g, '')));
    const sombra = {shadowColor: C.sombra, shadowBlur: fs * 0.35, shadowOffset: [0, fs * 0.04] as [number, number]};
    const grupo = <Node y={yDe(t.posicion)} /> as Node;
    // velo suave detras del texto (legibilidad sobre el agua brillante): degradado radial que se desvanece, en elipse
    const R = fs * (t.apoyo ? 3.0 : 2.4);
    const velo = (
      <Circle size={R * 2} scaleX={2.1} opacity={0}
              fill={new Gradient({type: 'radial', fromRadius: 0, toRadius: R,
                                  stops: [{offset: 0, color: C.sombra}, {offset: 0.55, color: C.sombra.replace(/[\d.]+\)$/, '0.18)')},
                                          {offset: 1, color: C.sombra.replace(/[\d.]+\)$/, '0)')}]})} />
    ) as Circle;
    const caja = (
      <Layout layout direction={'column'} alignItems={'center'} gap={fs * 0.22} width={ancho} />
    ) as Layout;
    const fila = (
      <Layout layout direction={'row'} wrap={'wrap'} justifyContent={'center'} alignItems={'baseline'}
              gap={[fs * 0.24, fs * 0.02]} width={ancho} />
    ) as Layout;
    const palabras = t.titular.split(/\s+/).filter((w) => w).map((w) => {
      const clave = claves.has(w.toLocaleLowerCase('es').replace(/[¿?¡!.,]/g, ''));
      return (
        <Txt text={w} fontFamily={F_TIT} fontWeight={600} fontStyle={clave ? 'italic' : 'normal'} fontSize={fs}
             lineHeight={fs * 1.12} fill={clave ? C.acento : C.texto} opacity={0} {...sombra} />
      ) as Txt;
    });
    for (const p of palabras) fila.add(p);
    caja.add(fila);
    const linea = (<Rect width={fs * 1.6} height={3} radius={2} fill={C.segundo} opacity={0} scaleX={0} />) as Rect;
    let apoyo: Txt | null = null;
    if (t.apoyo) {
      caja.add(linea);
      apoyo = (
        <Txt text={t.apoyo.toLocaleUpperCase('es')} fontFamily={F_TXT} fontWeight={600} fontSize={Math.round(fs * 0.3)}
             letterSpacing={Math.round(fs * 0.12)} fill={C.texto} opacity={0} textAlign={'center'} textWrap
             width={ancho} {...sombra} shadowBlur={fs * 0.25} />
      ) as Txt;
      caja.add(apoyo);
    }
    grupo.add(velo); grupo.add(caja);
    view.add(grupo);
    const sale = Math.max(t.inicio + 12, t.fin - 9);       // el fundido acaba justo antes del corte
    yield* all(
      velo.opacity(1, s(14), easeOutCubic),
      sequence(s(3), ...palabras.map((p) => {
        const y0 = p.y();
        return (function* () {
          p.y(y0 + fs * 0.35);
          yield* all(p.opacity(1, s(12), easeOutCubic), p.y(y0, s(14), easeOutCubic));
        })();
      })),
      (function* () {
        if (!apoyo) return;
        yield* waitFor(s(Math.min(14, palabras.length * 3 + 6)));
        apoyo!.letterSpacing(Math.round(fs * 0.3));
        yield* all(linea.opacity(1, s(10)), linea.scale.x(1, s(14), easeOutCubic),
                   apoyo!.opacity(0.95, s(14), easeOutCubic), apoyo!.letterSpacing(Math.round(fs * 0.12), s(18), easeOutCubic));
      })(),
    );
    yield* hasta(sale);
    yield* all(grupo.opacity(0, s(8), easeInCubic), grupo.y(grupo.y() - fs * 0.15, s(8), easeInCubic));
    grupo.remove();
  }

  function* cierre(): ThreadGenerator {
    const c = A.cierre;
    yield* hasta(c.inicio);
    const ancho_c = W * 0.8;
    const y = H / 2 - H * A.seguro.abajo - H * 0.16;
    const panel = (
      <Rect y={y} width={ancho_c} layout direction={'column'} alignItems={'center'} padding={[54, 40, 50, 40]} gap={14}
            radius={44} fill={C.cierre_fondo} opacity={0} shadowColor={'rgba(60,30,40,0.25)'} shadowBlur={60}
            shadowOffset={[0, 14]} />
    ) as Rect;
    const cta = c.cta ? (
      <Txt text={c.cta} fontFamily={F_TIT} fontStyle={'italic'} fontWeight={500} fontSize={62} fill={C.cierre_acento}
           textAlign={'center'} textWrap width={ancho_c - 80} opacity={0} />
    ) as Txt : null;
    const firma = (
      <Txt text={c.firma} fontFamily={F_TXT} fontWeight={600} fontSize={128} letterSpacing={6} fill={C.cierre_texto} opacity={0} />
    ) as Txt;
    const linea = (<Rect width={180} height={3} radius={2} fill={C.cierre_acento} scaleX={0} />) as Rect;
    const web = (
      <Txt text={c.web} fontFamily={F_TXT} fontWeight={500} fontSize={46} letterSpacing={2} fill={C.cierre_texto} opacity={0} />
    ) as Txt;
    const pie = c.pie ? (
      <Txt text={c.pie.toLocaleUpperCase('es')} fontFamily={F_TXT} fontWeight={600} fontSize={20} letterSpacing={4}
           fill={C.cierre_texto} opacity={0} textAlign={'center'} textWrap width={ancho_c - 80} />
    ) as Txt : null;
    if (cta) panel.add(cta);
    panel.add(firma);
    panel.add(linea);
    panel.add(web);
    if (pie) panel.add(pie);
    view.add(panel);
    const y0 = panel.y();
    panel.y(y0 + 60);
    yield* all(panel.opacity(1, s(12), easeOutCubic), panel.y(y0, s(16), easeOutCubic), sequence(s(4),
      ...(cta ? [cta.opacity(1, s(12))] : []),
      firma.opacity(1, s(14), easeOutCubic),
      linea.scale.x(1, s(16), easeOutCubic),
      web.opacity(0.92, s(12)),
      ...(pie ? [pie.opacity(0.6, s(12))] : []),
    ));
  }

  yield* all(
    (function* () {
      for (const t of A.textos) {
        yield* hasta(t.inicio);
        yield* texto(t);
      }
    })(),
    cierre(),
  );
  yield* hasta(D.frames);
});
