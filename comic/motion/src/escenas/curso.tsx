// Escenas del curso «IA para abogados» (~/blender/curso/agente_curso.py, modo «motion»): una por tramo `motion` del
// guion, elegida por `curso.escena` (curso_chat, curso_caso, curso_checklist, curso_norma, curso_comparativa,
// curso_flujo, curso_cifra; curso_apertura y curso_cierre en las lecciones sin presentador). Estilo de marca Vervux: fondo opaco #10121B, Plus Jakarta Sans, degradado #2F6BFF→#7B4DFF
// en UNA sola palabra del titular, margen seguro del 6 % del ancho y franja inferior libre (~14 %) para los subtitulos
// .vtt del reproductor. Los fotogramas `f` de cada elemento los calcula agente_curso.py con la voz real del tramo.
import {Circle, CubicBezier, Gradient, Img, Layout, Line, makeScene2D, Node, Rect, Txt} from '@motion-canvas/2d';
import {all, chain, createSignal, easeInOutCubic, easeOutBack, easeOutCubic, ThreadGenerator, usePlayback, Vector2, waitFor} from '@motion-canvas/core';
import datos from '@datos';
import {Curso, Motion} from '../tipos';

const D = datos as Motion;
const C = D.curso as Curso;
const K = (C?.colores ?? {}) as Curso['colores'];     // este modulo se carga tambien al renderizar paneles, subtitulos... (sin datos de curso)
const W = D.ancho, H = D.alto, FPS = D.fps;
const F = 'Plus Jakarta Sans';
const s = (n: number) => n / FPS;
const MX = Math.round(W * 0.06);                    // 115 px a 1920
const X0 = -W / 2 + MX, X1 = W / 2 - MX;            // bordes del area segura
const Y_TIT = -H / 2 + 64 + 34;                     // centro del titular
const Y_ABAJO = H / 2 - Math.round(H * 0.14) - 12;  // limite inferior (franja de subtitulos)

function* hasta(f: number): ThreadGenerator {
  while (usePlayback().frame < f) yield;
}

const degradado = (w: number) => new Gradient({type: 'linear', from: [-w / 2, 0], to: [w / 2, 0],
  stops: [{offset: 0, color: K.azul}, {offset: 1, color: K.violeta}]});

const limpia = (w: string) => w.toLocaleLowerCase('es').normalize('NFD').replace(/[̀-ͯ]/g, '')
  .replace(/[¿?¡!.,:;«»"“”()]/g, '');

/** Fondo vivo: dos halos y unos puntos que derivan despacio todo el tramo, para que la imagen nunca se congele. */
function fondoVivo(view: Node): ThreadGenerator {
  const t = createSignal(0);
  const halo = (x: number, y: number, r: number, color: string, vx: number, vy: number, fase: number) =>
    view.add(<Circle size={r * 2} x={() => x + Math.sin(t() * vx + fase) * 280} y={() => y + Math.cos(t() * vy + fase) * 160}
                     fill={new Gradient({type: 'radial', from: [0, 0], to: [0, 0], fromRadius: 0, toRadius: r,
                                         stops: [{offset: 0, color}, {offset: 1, color: 'rgba(16,18,27,0)'}]})} />);
  halo(W * 0.32, -H * 0.42, W * 0.42, 'rgba(123,77,255,0.25)', 0.72, 0.58, 0);
  halo(-W * 0.34, H * 0.46, W * 0.36, 'rgba(47,107,255,0.23)', 0.63, 0.69, 2.1);
  for (let i = 0; i < 28; i++) {
    const a = (i * 0.61803) % 1, b = (i * 0.41421) % 1, r = 4 + (i % 4) * 1.8;
    const x = (a - 0.5) * W * 1.04, y = (b - 0.5) * H * 1.04, v = 0.55 + (i % 5) * 0.11;
    view.add(<Circle size={r * 2} x={() => x + Math.sin(t() * v + i) * 46} y={() => y + Math.cos(t() * v * 0.8 + i * 2) * 34}
                     fill={i % 2 ? K.azul_claro : K.violeta} opacity={0.16 + (i % 3) * 0.06} />);
  }
  return (function* () { while (true) { t(usePlayback().frame / FPS); yield; } })();
}

/** Titular en una fila: la palabra clave (una sola) con el degradado de marca */
function titular(view: Node): Layout {
  const fila = (<Layout layout direction={'row'} gap={18} alignItems={'center'} x={X0} y={Y_TIT} offset={[-1, 0]} opacity={0} />) as Layout;
  const clave = limpia(C.clave || '');
  let usada = false;
  for (const w of (C.titulo || '').split(/\s+/).filter((x) => x)) {
    const es = !usada && clave !== '' && limpia(w) === clave;
    if (es) usada = true;
    const n = Math.max(3, w.length) * 34;
    fila.add(<Txt text={w} fontFamily={F} fontWeight={800} fontSize={60} fill={es ? degradado(n) : K.texto} />);
  }
  view.add(fila);
  if (C.subtitulo) {
    view.add(<Txt text={C.subtitulo} fontFamily={F} fontWeight={500} fontSize={30} fill={K.tenue}
                  x={X0} y={Y_TIT + 58} offset={[-1, 0]} opacity={0} />);
  }
  return fila;
}

function rotulo(view: Node): Rect | null {
  if (!C.rotulo) return null;
  const r = (
    <Rect layout padding={[10, 22]} radius={999} stroke={K.ambar} lineWidth={3} fill={'rgba(255,181,71,0.10)'}
          x={X1} y={Y_TIT} offset={[1, 0]} opacity={0}>
      <Txt text={C.rotulo.toLocaleUpperCase('es')} fontFamily={F} fontWeight={800} fontSize={24} letterSpacing={2} fill={K.ambar} />
    </Rect>
  ) as Rect;
  view.add(r);
  return r;
}

function pie(view: Node): Txt | null {
  if (!C.fuente_pie) return null;
  const t = (<Txt text={`Fuente: ${C.fuente_pie}`} fontFamily={F} fontWeight={500} fontSize={22} fill={K.tenue}
                  x={X0} y={Y_ABAJO} offset={[-1, 1]} opacity={0} />) as Txt;
  view.add(t);
  return t;
}

// ------------------------------------------------------------------ curso_chat
function* chat(view: Node): ThreadGenerator {
  const ch = C.chat!;
  const ancho = Math.min(1400, X1 - X0), alto = Y_ABAJO - (Y_TIT + 80) - 20;
  const ventana = (
    <Rect layout direction={'column'} width={ancho} height={alto} y={(Y_TIT + 80 + Y_ABAJO) / 2} radius={26}
          fill={K.panel} stroke={K.borde} lineWidth={2} clip opacity={0} gap={ch.mensajes.length > 3 ? 14 : 22} padding={[0, 0, 30, 0]} />
  ) as Rect;
  ventana.add(
    <Rect layout direction={'row'} alignItems={'center'} gap={14} padding={[0, 28]} width={ancho} height={64} shrink={0} fill={K.cabecera}>
      <Circle size={14} fill={'#FF5F57'} /><Circle size={14} fill={'#FEBC2E'} /><Circle size={14} fill={'#28C840'} />
      <Txt text={'Asistente de IA'} fontFamily={F} fontWeight={700} fontSize={24} fill={K.tenue} marginLeft={14} />
    </Rect>,
  );
  const lleno = ch.mensajes.length > 3;             // con cuatro mensajes, menos aire para que el ultimo no toque el borde
  const cuerpo = (<Layout layout direction={'column'} gap={lleno ? 10 : 24} padding={lleno ? [0, 40] : [6, 40]} width={ancho} />) as Layout;
  ventana.add(cuerpo);
  view.add(ventana);
  // si la conversacion no cabe, sube sola como en un chat real; si cabe, no se mueve nada
  cuerpo.shrink(0);
  (ventana.childAs(0) as Rect).zIndex(1);
  yield (function* () {
    let y = 0;
    while (true) {
      const meta = Math.max(0, cuerpo.height() + 64 + (lleno ? 14 : 22) + 30 - alto);
      y = Math.abs(meta - y) < 0.5 ? meta : y + (meta - y) * 0.16;
      if (y > 0) cuerpo.margin([-y, 0, 0, 0]);
      yield;
    }
  })();
  yield* ventana.opacity(1, s(8), easeOutCubic);

  for (const m of ch.mensajes) {
    yield* hasta(m.f);
    const esUsuario = m.rol === 'usuario', esSistema = m.rol === 'sistema';
    const burbuja = (
      <Rect layout direction={'column'} gap={6} padding={[18, 26]} radius={22} maxWidth={esSistema ? ancho - 120 : 980}
            alignSelf={esUsuario ? 'end' : esSistema ? 'center' : 'start'}
            fill={esUsuario ? K.azul : esSistema ? 'rgba(255,181,71,0.08)' : K.burbuja_ia}
            stroke={esSistema ? K.ambar : undefined} lineWidth={esSistema ? 2 : 0} opacity={0} />
    ) as Rect;
    if (!esUsuario) {
      burbuja.add(<Txt text={esSistema ? 'VERIFICACIÓN' : 'ASISTENTE'} fontFamily={F} fontWeight={800} fontSize={18}
                       letterSpacing={2} fill={esSistema ? K.ambar : K.tenue} />);
    }
    const lineas = m.texto.split('\n');
    const filas: {caja: Rect; txt: Txt; texto: string}[] = [];
    for (const l of lineas) {
      const txt = (<Txt text={''} fontFamily={F} fontWeight={500} fontSize={30} lineHeight={42} textWrap
                        fill={K.texto} />) as Txt;
      const caja = (<Rect layout padding={[2, 8]} radius={8} fill={'rgba(0,0,0,0)'}>{txt}</Rect>) as Rect;
      burbuja.add(caja);
      filas.push({caja, txt, texto: l});
    }
    cuerpo.add(burbuja);
    yield* burbuja.opacity(1, s(5), easeOutCubic);
    // tecleo: reparte los caracteres entre f y f_fin
    const total = lineas.reduce((a, l) => a + l.length, 0) || 1;
    const f0 = m.f, f1 = Math.max(m.f + 1, m.f_fin);
    let hechas = 0;
    for (const fl of filas) {
      const ini = f0 + (hechas / total) * (f1 - f0), fin = f0 + ((hechas + fl.texto.length) / total) * (f1 - f0);
      while (usePlayback().frame < fin) {
        const k = Math.max(0, Math.min(1, (usePlayback().frame - ini) / Math.max(1, fin - ini)));
        fl.txt.text(fl.texto.slice(0, Math.round(k * fl.texto.length)));
        yield;
      }
      fl.txt.text(fl.texto);
      hechas += fl.texto.length;
    }
    for (const [lista, color, fondo] of [[m.rojo, K.rojo, 'rgba(255,77,94,0.18)'], [m.verde, K.verde, 'rgba(43,217,143,0.16)']] as const) {
      for (const r of lista ?? []) {
        const fila = filas.find((x) => x.texto.includes(r.texto)) ?? filas.find((x) => limpia(x.texto).includes(limpia(r.texto)));
        (r as any)._fila = fila; (r as any)._color = color; (r as any)._fondo = fondo;
      }
    }
  }
}

function* resaltes(): ThreadGenerator {
  // los resaltes pueden caer despues de que llegue otro mensaje: se lanzan aparte, por su fotograma
  const todos = (C.chat?.mensajes ?? []).flatMap((m) => [...(m.rojo ?? []), ...(m.verde ?? [])]).sort((a, b) => a.f - b.f);
  for (const r of todos) {
    yield* hasta(r.f);
    const fila = (r as any)._fila as {caja: Rect; txt: Txt} | undefined;
    if (!fila) continue;
    yield* all(fila.caja.fill((r as any)._fondo, s(6)), fila.txt.fill((r as any)._color, s(6)));
  }
}

// ------------------------------------------------------------------ curso_caso
function* caso(view: Node): ThreadGenerator {
  const cs = C.caso!.casos;
  const n = cs.length, paso = (X1 - X0) / n, yLinea = Y_TIT + 250;   // la linea baja para centrar las tarjetas
  const base = (<Line points={[[X0, yLinea], [X1, yLinea]]} stroke={K.borde} lineWidth={4} lineCap={'round'} opacity={0} />) as Line;
  const prog = (<Line points={[[X0, yLinea], [X1, yLinea]]} stroke={degradado(X1 - X0)} lineWidth={6} lineCap={'round'} end={0} />) as Line;
  view.add(base); view.add(prog);
  yield* base.opacity(1, s(8));
  for (let i = 0; i < n; i++) {
    const c = cs[i];
    yield* hasta(c.f);
    const x = X0 + paso * (i + 0.5);
    const nodo = (<Circle size={30} x={x} y={yLinea} fill={degradado(30)} shadowColor={K.violeta} shadowBlur={24} scale={0} />) as Circle;
    const fecha = (<Txt text={c.fecha.toLocaleUpperCase('es')} fontFamily={F} fontWeight={800} fontSize={30} letterSpacing={2}
                        fill={K.azul_claro} x={x} y={yLinea - 50} opacity={0} />) as Txt;
    const ancho = Math.min(780, paso - 50);
    const tarjeta = (
      <Rect layout direction={'column'} gap={20} padding={[40, 44]} width={ancho} radius={24} fill={K.panel} stroke={K.borde}
            lineWidth={2} x={x} y={yLinea + 56} offset={[0, -1]} opacity={0}>
        <Txt text={c.titulo} fontFamily={F} fontWeight={800} fontSize={52} fill={K.texto} textWrap />
        <Txt text={c.resumen} fontFamily={F} fontWeight={500} fontSize={36} lineHeight={50} fill={K.texto_2} textWrap />
        {c.fuente ? <Txt text={`Fuente: ${c.fuente}`} fontFamily={F} fontWeight={500} fontSize={24} fill={K.tenue} textWrap marginTop={10} /> : null}
      </Rect>
    ) as Rect;
    view.add(nodo); view.add(fecha); view.add(tarjeta);
    const y0 = tarjeta.y();
    tarjeta.y(y0 + 30);
    yield* all(
      prog.end((i + 0.5) / n, s(10), easeInOutCubic),
      nodo.scale(1, s(10), easeOutBack),
      fecha.opacity(1, s(10)),
      tarjeta.opacity(1, s(12), easeOutCubic), tarjeta.y(y0, s(12), easeOutCubic),
    );
  }
  if (n > 0) yield* prog.end(1, s(18), easeInOutCubic);
}

// ------------------------------------------------------------------ curso_checklist
function* checklist(view: Node): ThreadGenerator {
  const ps = C.checklist!.pasos;
  const top = Y_TIT + 110, alto = Y_ABAJO - top, fila = Math.min(200, alto / ps.length);
  const g = ps.length <= 4 ? {tit: 54, det: 40, num: 96} : {tit: 48, det: 36, num: 84};   // legible en celular
  const filas = ps.map((p, i) => {
    const num = (
      <Rect layout width={g.num} height={g.num} radius={g.num / 2} fill={K.cabecera} stroke={K.borde} lineWidth={2}
            justifyContent={'center'} alignItems={'center'}>
        <Txt text={String(p.numero)} fontFamily={F} fontWeight={800} fontSize={g.num * 0.47} fill={K.tenue} />
      </Rect>
    ) as Rect;
    const tit = (<Txt text={p.titulo} fontFamily={F} fontWeight={800} fontSize={g.tit} fill={K.texto} />) as Txt;
    const det = (<Txt text={p.detalle} fontFamily={F} fontWeight={500} fontSize={g.det} fill={K.texto_2} />) as Txt;
    const caja = (
      <Layout layout direction={'row'} gap={30} alignItems={'center'} x={X0} y={top + fila * (i + 0.5)} offset={[-1, 0]} opacity={0.28}>
        {num}
        <Layout layout direction={'column'} gap={6}>{tit}{det}</Layout>
      </Layout>
    ) as Layout;
    view.add(caja);
    return {caja, num, numTxt: num.children()[0] as Txt};
  });
  let previo: (typeof filas)[number] | null = null;
  for (let i = 0; i < ps.length; i++) {
    yield* hasta(ps[i].f);
    const f = filas[i];
    const tareas: ThreadGenerator[] = [
      f.caja.opacity(1, s(8)), f.caja.x(X0 + 18, s(8), easeOutCubic),
      f.num.fill(degradado(g.num), s(8)), f.num.stroke(K.violeta, s(8)), f.numTxt.fill(K.texto, s(8)),
    ];
    if (previo) {
      const p = previo;
      tareas.push(p.caja.x(X0, s(8), easeOutCubic), p.num.fill(K.hecho, s(8)), p.num.stroke(K.hecho, s(8)));
    }
    yield* all(...tareas);
    previo = f;
  }
}

// ------------------------------------------------------------------ curso_norma
function* norma(view: Node): ThreadGenerator {
  // una cita, o varias seguidas (claves.json) cuando la voz lee mas de una norma: cada una releva a la anterior
  const citas = C.norma!.citas ?? [C.norma!];
  let previa: Rect | null = null;
  for (const c of citas) {
    yield* hasta(c.f);
    if (previa) { yield* previa.opacity(0, s(7)); previa.remove(); }
    previa = yield* unaCita(view, c);
  }
}

function* unaCita(view: Node, nm: {referencia: string; texto: string; palabra_clave: string; f_clave: number}): Generator<any, Rect, any> {
  // solo la frase clave seguida: una «y» suelta del resto de la cita no se colorea
  const clave = (nm.palabra_clave || '').split(/\s+/).map(limpia).filter((x) => x);
  const palabras = `«${nm.texto}»`.split(/\s+/).filter((x) => x);
  const ini = clave.length ? palabras.findIndex((_, i) => clave.every((c, k) => limpia(palabras[i + k] ?? '') === c)) : -1;
  const ancho = X1 - X0 - 200;
  const fila = (<Layout layout direction={'row'} wrap={'wrap'} gap={[14, 6]} width={ancho} />) as Layout;
  const claves: Txt[] = [];
  for (const [i, w] of palabras.entries()) {
    const t = (<Txt text={w} fontFamily={F} fontWeight={600} fontSize={42} lineHeight={60} fill={K.texto} />) as Txt;
    if (ini >= 0 && i >= ini && i < ini + clave.length) claves.push(t);
    fila.add(t);
  }
  const tarjeta = (
    <Rect layout direction={'column'} gap={26} padding={[48, 60]} width={ancho + 120} radius={26} fill={K.panel}
          stroke={K.borde} lineWidth={2} y={(Y_TIT + 80 + Y_ABAJO) / 2} opacity={0}>
      <Txt text={nm.referencia.toLocaleUpperCase('es')} fontFamily={F} fontWeight={800} fontSize={26} letterSpacing={2} fill={K.azul_claro} />
      {fila}
    </Rect>
  ) as Rect;
  view.add(tarjeta);
  yield* tarjeta.opacity(1, s(10), easeOutCubic);
  yield* hasta(nm.f_clave);
  yield* all(...claves.map((t) => t.fill(degradado(Math.max(120, t.width())), s(8))));
  return tarjeta;
}

// ------------------------------------------------------------------ curso_comparativa
function* comparativa(view: Node): ThreadGenerator {
  const cp = C.comparativa!;
  const n = cp.columnas.length, ancho = X1 - X0, col = ancho / n;
  const top = Y_TIT + 120, letra = n <= 2 ? {cab: 46, celda: 40} : {cab: 40, celda: 38};
  const cab = cp.columnas.map((c, j) => (
    <Txt text={c} fontFamily={F} fontWeight={800} fontSize={letra.cab} fill={K.texto} x={X0 + col * (j + 0.5)} y={top} opacity={0} />
  ) as Txt);
  const raya = (<Line points={[[X0, top + 40], [X1, top + 40]]} stroke={degradado(ancho)} lineWidth={4} end={0} />) as Line;
  for (const t of cab) view.add(t);
  view.add(raya);
  yield* hasta(cp.f);
  yield* all(raya.end(1, s(12), easeInOutCubic), ...cab.map((t) => t.opacity(1, s(10))));
  const alto = (Y_ABAJO - top - 70) / Math.max(1, cp.filas.length);
  for (let i = 0; i < cp.filas.length; i++) {
    yield* hasta(cp.f_filas[i]);
    const y = top + 70 + alto * (i + 0.5);
    const celdas = cp.filas[i].map((c, j) => (
      <Txt text={c} fontFamily={F} fontWeight={j === 0 ? 700 : 500} fontSize={letra.celda} lineHeight={letra.celda + 12} textWrap textAlign={'center'}
           width={col - 40} fill={j === 0 ? K.texto : K.texto_2} x={X0 + col * (j + 0.5)} y={y} opacity={0} />
    ) as Txt);
    for (const c of celdas) view.add(c);
    yield* all(...celdas.map((c) => c.opacity(1, s(8))));
  }
}

// ------------------------------------------------------------------ curso_flujo
const RAMA = /^(S[ií]|No)\s*(?:->|→|:)\s*/i;

/** Arbol de decision (nodos «Sí -> …» / «No -> …»): preguntas en la columna izquierda, cada «Sí» sale a la derecha
 *  hacia su resultado y cada «No» baja a la pregunta siguiente o al ultimo resultado. */
function* arbol(view: Node): ThreadGenerator {
  const fl = C.flujo!;
  const filas = fl.nodos.filter((x) => !/^S[ií]/i.test(x)).length;
  const caja = 640, xIzq = X0 + caja / 2 + 40, xDer = X1 - caja / 2 - 40;
  const top = Y_TIT + 70, paso = (Y_ABAJO - top) / filas, altoCaja = Math.min(150, paso - 74);
  let fila = 0;
  for (let i = 0; i < fl.nodos.length; i++) {
    yield* hasta(fl.f_nodos[i]);
    const m = fl.nodos[i].match(RAMA), rama = m ? m[1] : '', texto = fl.nodos[i].replace(RAMA, '');
    const si = /^s/i.test(rama), pregunta = texto.trim().endsWith('?');
    if (rama && !si) fila++;
    const p = new Vector2(si ? xDer : xIzq, top + paso * (fila + 0.5));
    const caj = (
      <Rect layout padding={[14, 28]} width={caja} height={altoCaja} radius={22} fill={pregunta ? K.panel : 'rgba(47,107,255,0.20)'}
            stroke={pregunta ? K.borde : degradado(caja)} lineWidth={pregunta ? 3 : 4} justifyContent={'center'} alignItems={'center'}
            x={p.x} y={p.y} scale={0.85} opacity={0}>
        <Txt text={texto} fontFamily={F} fontWeight={700} fontSize={38} lineHeight={48} textWrap textAlign={'center'} width={caja - 56} fill={K.texto} />
      </Rect>
    ) as Rect;
    const tareas: ThreadGenerator[] = [caj.opacity(1, s(8)), caj.scale(1, s(10), easeOutBack)];
    if (rama) {
      const desde = si ? new Vector2(xIzq + caja / 2 + 8, p.y) : new Vector2(xIzq, p.y - paso + altoCaja / 2 + 6);
      const fin = si ? new Vector2(xDer - caja / 2 - 10, p.y) : new Vector2(xIzq, p.y - altoCaja / 2 - 8);
      const flecha = (<Line points={[desde, fin]} stroke={K.violeta} lineWidth={5} endArrow arrowSize={16} end={0} />) as Line;
      const medio = desde.add(fin).scale(0.5);
      const chapa = (
        <Rect layout padding={[4, 18]} radius={999} fill={K.violeta} opacity={0} x={si ? medio.x - 12 : medio.x + 58} y={si ? medio.y - 38 : medio.y}>
          <Txt text={rama} fontFamily={F} fontWeight={800} fontSize={28} fill={K.texto} />
        </Rect>
      ) as Rect;
      view.add(flecha); view.add(chapa);
      tareas.push(flecha.end(1, s(8)), chapa.opacity(1, s(8)));
    }
    view.add(caj);
    yield* all(...tareas);
  }
}

function* flujo(view: Node): ThreadGenerator {
  const fl = C.flujo!;
  if (fl.nodos.some((x) => RAMA.test(x))) { yield* arbol(view); return; }
  const n = fl.nodos.length, porFila = n > 5 ? Math.ceil(n / 2) : n;
  const filas = Math.ceil(n / porFila), ancho = X1 - X0;
  const paso = ancho / porFila, caja = Math.min(n <= 3 ? 440 : 300, paso - 90), letra = n <= 3 ? 38 : 30;
  const top = Y_TIT + 100, alto = (Y_ABAJO - top) / filas;
  let anterior: Vector2 | null = null;
  for (let i = 0; i < n; i++) {
    yield* hasta(fl.f_nodos[i]);
    const fi = Math.floor(i / porFila), co = i % porFila;
    const p = new Vector2(X0 + paso * (co + 0.5), top + alto * (fi + 0.5));
    const r = (
      <Rect layout padding={[26, 24]} width={caja} radius={20} fill={K.panel} stroke={degradado(caja)} lineWidth={3}
            justifyContent={'center'} x={p.x} y={p.y} scale={0.8} opacity={0}>
        <Txt text={fl.nodos[i]} fontFamily={F} fontWeight={700} fontSize={letra} lineHeight={letra + 10} textWrap textAlign={'center'}
             width={caja - 48} fill={K.texto} />
      </Rect>
    ) as Rect;
    view.add(r);
    const tareas: ThreadGenerator[] = [r.opacity(1, s(8)), r.scale(1, s(10), easeOutBack)];
    if (anterior) {
      const a = anterior, misma = Math.abs(a.y - p.y) < 1;
      const desde = misma ? new Vector2(a.x + caja / 2 + 10, a.y) : new Vector2(a.x, a.y + alto * 0.28);
      const hastaP = misma ? new Vector2(p.x - caja / 2 - 10, p.y) : new Vector2(p.x, p.y - alto * 0.28);
      const flecha = (<Line points={[desde, hastaP]} stroke={K.violeta} lineWidth={4} endArrow arrowSize={14} end={0} />) as Line;
      view.add(flecha);
      tareas.push(flecha.end(1, s(8)));
    }
    yield* all(...tareas);
    anterior = p;
  }
}

// ------------------------------------------------------------------ curso_cifra
function* cifra(view: Node): ThreadGenerator {
  const cf = C.cifra!;
  yield* hasta(cf.f);
  const t = (<Txt text={cf.valor} fontFamily={F} fontWeight={800} fontSize={200} fill={degradado(Math.max(300, cf.valor.length * 110))}
                  y={-20} scale={0.7} opacity={0} />) as Txt;
  view.add(t);
  yield* all(t.opacity(1, s(8)), t.scale(1, s(12), easeOutBack));
}

// ------------------------------------------------------------------ curso_apertura (lecciones sin presentador)
/** Titulo grande -> el camino de riesgo (rojo) -> el mapa de tareas, con un aro que las recorre hasta el final. */
function* apertura(view: Node): ThreadGenerator {
  const ap = C.apertura!;
  const clave = limpia(C.clave || '');
  const bloque = (<Layout layout direction={'column'} gap={26} alignItems={'start'} x={X0} y={0} offset={[-1, 0]} opacity={0} />) as Layout;
  bloque.add(
    <Rect layout padding={[10, 26]} radius={999} fill={degradado(260)}>
      <Txt text={ap.leccion.toLocaleUpperCase('es')} fontFamily={F} fontWeight={800} fontSize={30} letterSpacing={3} fill={K.texto} />
    </Rect>,
  );
  const fila = (<Layout layout direction={'row'} gap={28} alignItems={'center'} />) as Layout;
  for (const w of C.titulo.split(/\s+/)) {
    fila.add(<Txt text={w} fontFamily={F} fontWeight={800} fontSize={108}
                  fill={limpia(w) === clave ? degradado(w.length * 62) : K.texto} />);
  }
  bloque.add(fila);
  view.add(bloque);
  bloque.y(40);
  yield* all(bloque.opacity(1, s(10), easeOutCubic), bloque.y(0, s(16), easeOutCubic));

  // --- el camino de riesgo
  yield* hasta(ap.f_riesgo);
  const xU = X0 + 130, yU = 70;
  const usted = (
    <Node x={xU} y={yU} scale={0}>
      <Circle size={190} fill={K.panel} stroke={degradado(190)} lineWidth={5} />
      <Circle size={52} y={-26} fill={K.texto} />
      <Circle size={104} y={52} startAngle={180} endAngle={360} closed fill={K.texto} />
      <Txt text={'Usted'} y={134} fontFamily={F} fontWeight={800} fontSize={38} fill={K.texto} />
    </Node>
  ) as Node;
  const anR = 1140, xR = X1 - anR / 2, yR = -130;
  const rojo = (<CubicBezier p0={[xU + 98, yU - 24]} p1={[xU + 210, yU - 40]} p2={[xU + 130, yR]} p3={[xR - anR / 2 - 14, yR]}
                             stroke={K.rojo} lineWidth={7} lineDash={[18, 14]} lineDashOffset={() => -usePlayback().frame * 1.6} endArrow arrowSize={20} end={0} />) as CubicBezier;
  const caja = (
    <Rect layout direction={'row'} alignItems={'center'} justifyContent={'center'} gap={30} width={anR} height={136} radius={28}
          x={xR} y={yR} fill={'rgba(255,90,106,0.13)'} stroke={K.rojo} lineWidth={4} opacity={0} scale={0.9}>
      <Txt text={ap.riesgo} fontFamily={F} fontWeight={800} fontSize={58} fill={K.texto} />
    </Rect>
  ) as Rect;
  view.add(rojo); view.add(usted); view.add(caja);
  yield* all(
    bloque.y(-330, s(14), easeInOutCubic), bloque.scale(0.52, s(14), easeInOutCubic),
    usted.scale(1, s(14), easeOutBack),
    chain(waitFor(s(6)), rojo.end(1, s(14), easeInOutCubic)),
    chain(waitFor(s(10)), all(caja.opacity(1, s(10)), caja.scale(1, s(12), easeOutBack))),
  );
  yield* hasta(ap.f_rotulo);
  const alerta = (
    <Rect layout alignItems={'center'} gap={18} padding={[14, 30]} radius={999} fill={K.rojo} x={xR} y={yR + 116} scale={0}>
      <Txt text={ap.rotulo_riesgo} fontFamily={F} fontWeight={800} fontSize={38} fill={'#FFFFFF'} />
    </Rect>
  ) as Rect;
  view.add(alerta);
  yield* alerta.scale(1, s(12), easeOutBack);

  // --- el mapa de tareas
  yield* hasta(ap.f_mapa);
  const col = Math.ceil(ap.nodos.length / 2), an = 330, al = 104, x1 = X1 - an / 2, x0 = xR - anR / 2 + an / 2;
  const pos = ap.nodos.map((_, i) => new Vector2(x0 + (x1 - x0) * (i % col) / Math.max(1, col - 1), i < col ? 50 : 212));
  const cajas = ap.nodos.map((t, i) => (
    <Rect layout width={an} height={al} radius={24} justifyContent={'center'} alignItems={'center'} x={pos[i].x} y={pos[i].y}
          fill={K.panel} stroke={K.borde} lineWidth={3} scale={0.7} opacity={0}>
      <Txt text={t} fontFamily={F} fontWeight={700} fontSize={42} fill={K.texto} />
    </Rect>
  ) as Rect);
  // un solo carril por fila, detras de las cajas: del «Usted» a la ultima tarea
  const carriles = [pos.slice(0, col), pos.slice(col)].filter((x) => x.length).map((fl) => (
    <Line points={[[xU + 98, yU + 20], [xU + 160, yU + 20], [xU + 160, fl[0].y], [fl[fl.length - 1].x, fl[0].y]]} radius={26}
          stroke={degradado(1500)} lineWidth={7} lineCap={'round'} end={0} />
  ) as Line);
  for (const c of carriles) view.add(c);
  for (const c of cajas) view.add(c);
  yield* all(
    alerta.opacity(0, s(7)), alerta.scale(0.8, s(7)),
    caja.opacity(0.34, s(10)), rojo.opacity(0.3, s(10)),
    ...carriles.map((c) => c.end(1, s(26), easeInOutCubic)),
    ...cajas.map((c, i) => chain(waitFor(s(5 + (i % col) * 5 + (i < col ? 0 : 2))), all(c.opacity(1, s(8)), c.scale(1, s(11), easeOutBack)))),
  );
  yield* hasta(ap.f_pregunta);
  const preg = (<Txt text={ap.pregunta} fontFamily={F} fontWeight={800} fontSize={48} fill={K.texto} x={xR} y={334} opacity={0} />) as Txt;
  const aro = (<Rect width={an + 22} height={al + 22} radius={32} stroke={K.verde} lineWidth={7} shadowColor={K.verde} shadowBlur={26}
                     x={pos[0].x} y={pos[0].y} opacity={0} />) as Rect;
  view.add(preg); view.add(aro);
  yield* all(preg.opacity(1, s(8)), aro.opacity(1, s(6)));
  // recorre las tareas en circulo (la fila de abajo, al reves) y se queda en la primera de abajo
  const vuelta = [...pos.slice(1, col), ...pos.slice(col).reverse()];
  for (const p of vuelta) {
    yield* waitFor(s(2));
    yield* all(aro.x(p.x, s(6), easeInOutCubic), aro.y(p.y, s(6), easeInOutCubic));
  }
  yield* aro.scale(1.06, s(5), easeOutCubic);
}

// ------------------------------------------------------------------ curso_cierre (lecciones sin presentador)
/** Lo que sigue, paso a paso; en la despedida el logo real viaja de su esquina al centro. */
function* cierre(view: Node): ThreadGenerator {
  const ci = C.cierre!;
  const n = ci.pasos.length, hueco = 110, an = (X1 - X0 - hueco * (n - 1)) / n, y = 20;
  const dentro = an - 100;                              // el detalle largo pasa a dos renglones y la tarjeta crece
  const al = ci.pasos.some((p) => p.detalle.length * 18.5 > dentro) ? 392 : 330;
  const xs = ci.pasos.map((_, i) => X0 + an / 2 + i * (an + hueco));
  const logo = view.children().find((c) => c instanceof Img) as Img;      // puesto desde el primer fotograma
  const puestos: Node[] = [];
  for (let i = 0; i < n; i++) {
    yield* hasta(ci.pasos[i].f);
    const p = ci.pasos[i];
    const tarjeta = (
      <Rect layout direction={'column'} gap={22} padding={[44, 50]} width={an} height={al} radius={30} justifyContent={al > 330 ? 'start' : 'center'}
            fill={K.panel} stroke={degradado(an)} lineWidth={4} x={xs[i]} y={y + 50} opacity={0}>
        <Rect layout width={84} height={84} radius={42} fill={degradado(84)} justifyContent={'center'} alignItems={'center'}>
          <Txt text={String(i + 1)} fontFamily={F} fontWeight={800} fontSize={42} fill={K.texto} />
        </Rect>
        <Txt text={p.titulo} fontFamily={F} fontWeight={800} fontSize={56} fill={K.texto} />
        <Txt text={p.detalle} fontFamily={F} fontWeight={500} fontSize={36} fill={K.texto_2} textWrap width={dentro} lineHeight={48} />
      </Rect>
    ) as Rect;
    view.add(tarjeta); puestos.push(tarjeta);
    const tareas: ThreadGenerator[] = [tarjeta.opacity(1, s(9), easeOutCubic), tarjeta.y(y, s(13), easeOutBack)];
    if (i > 0) {
      const fl = (<Line points={[[xs[i - 1] + an / 2 + 16, y], [xs[i] - an / 2 - 16, y]]} stroke={K.violeta} lineWidth={7}
                        endArrow arrowSize={22} end={0} />) as Line;
      view.add(fl); puestos.push(fl);
      tareas.push(fl.end(1, s(10), easeInOutCubic));
    }
    yield* all(...tareas);
  }
  yield* hasta(ci.f_logo);
  const resto = view.children().filter((c) => c instanceof Layout && !(c instanceof Rect) && !(c instanceof Img) && !(c instanceof Circle)
                                              && !(c instanceof Line) && !(c instanceof Txt));      // el titular
  const luz = (<Circle size={1500} opacity={0} fill={new Gradient({type: 'radial', from: [0, 0], to: [0, 0], fromRadius: 0, toRadius: 750,
                       stops: [{offset: 0, color: 'rgba(92,92,255,0.34)'}, {offset: 1, color: 'rgba(16,18,27,0)'}]})} />) as Circle;
  view.add(luz); logo.moveToTop();
  yield* all(
    ...puestos.map((x) => x.opacity(0, s(9))), ...resto.map((x) => (x as Layout).opacity(0, s(9))),
    chain(waitFor(s(4)), all(
      logo.x(0, s(22), easeInOutCubic), logo.y(-20, s(22), easeInOutCubic),
      logo.width(860, s(22), easeInOutCubic), logo.height(860 * ci.logo_alto / ci.logo_ancho, s(22), easeInOutCubic),
      luz.opacity(1, s(26)))),
  );
  const resta = Math.max(1, D.frames - 2 - usePlayback().frame);      // sigue creciendo muy despacio: nada queda quieto
  yield* all(logo.width(900, s(resta)), logo.height(900 * ci.logo_alto / ci.logo_ancho, s(resta)), luz.scale(1.15, s(resta)));
  yield* hasta(D.frames - 1);                       // el redondeo de resta no puede dar un fotograma de mas
}

export default makeScene2D(function* (view) {
  view.add(<Rect width={W} height={H} fill={K.fondo} />);            // base opaca (el render exporta con alfa)
  yield fondoVivo(view);
  if (C.escena === 'curso_apertura') {              // lleva su propio titular, que empieza en grande
    yield* apertura(view);
    yield* hasta(D.frames - 1);
    return;
  }
  if (C.cierre) {                                   // el logo ya esta en su esquina al empezar: el tramo anterior tambien lo lleva
    const ci = C.cierre;
    const logo = (<Img src={ci.logo} width={270} height={270 * ci.logo_alto / ci.logo_ancho} x={W / 2 - MX - 135} y={Y_TIT} />) as Img;
    view.add(logo);
    yield logo.toPromise();
  }
  const tit = titular(view);
  const rot = rotulo(view);
  const fp = pie(view);
  const sub = view.children().find((c) => c instanceof Txt && (c as Txt).text() === C.subtitulo) as Txt | undefined;
  yield* hasta(C.f_titulo);
  yield* all(tit.opacity(1, s(10), easeOutCubic), tit.x(X0, s(10)),
             ...(sub ? [sub.opacity(1, s(12))] : []), ...(rot ? [rot.opacity(1, s(12))] : []), ...(fp ? [fp.opacity(1, s(12))] : []));
  const cuerpo: Record<string, (v: Node) => ThreadGenerator> = {
    curso_chat: chat, curso_caso: caso, curso_checklist: checklist, curso_norma: norma,
    curso_comparativa: comparativa, curso_flujo: flujo, curso_cifra: cifra, curso_cierre: cierre,
  };
  yield* all(cuerpo[C.escena](view), C.escena === 'curso_chat' ? resaltes() : waitFor(0));
  yield* hasta(D.frames - 1);           // el rango de Motion Canvas incluye el ultimo fotograma: N PNG
});
