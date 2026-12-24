// Escenas del curso «IA para abogados» (~/blender/curso/agente_curso.py, modo «motion»): una por tramo `motion` del
// guion, elegida por `curso.escena` (curso_chat, curso_caso, curso_checklist, curso_norma, curso_comparativa,
// curso_flujo, curso_cifra). Estilo de marca Vervux: fondo opaco #10121B, Plus Jakarta Sans, degradado #2F6BFF→#7B4DFF
// en UNA sola palabra del titular, margen seguro del 6 % del ancho y franja inferior libre (~14 %) para los subtitulos
// .vtt del reproductor. Los fotogramas `f` de cada elemento los calcula agente_curso.py con la voz real del tramo.
import {Circle, Gradient, Layout, Line, makeScene2D, Node, Rect, Txt} from '@motion-canvas/2d';
import {all, easeInOutCubic, easeOutBack, easeOutCubic, ThreadGenerator, usePlayback, Vector2, waitFor} from '@motion-canvas/core';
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
          fill={K.panel} stroke={K.borde} lineWidth={2} clip opacity={0} gap={22} padding={[0, 0, 30, 0]} />
  ) as Rect;
  ventana.add(
    <Rect layout direction={'row'} alignItems={'center'} gap={14} padding={[0, 28]} width={ancho} height={64} fill={K.cabecera}>
      <Circle size={14} fill={'#FF5F57'} /><Circle size={14} fill={'#FEBC2E'} /><Circle size={14} fill={'#28C840'} />
      <Txt text={'Asistente de IA'} fontFamily={F} fontWeight={700} fontSize={24} fill={K.tenue} marginLeft={14} />
    </Rect>,
  );
  const cuerpo = (<Layout layout direction={'column'} gap={24} padding={[6, 40]} width={ancho} />) as Layout;
  ventana.add(cuerpo);
  view.add(ventana);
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
  const top = Y_TIT + 110, alto = Y_ABAJO - top, fila = Math.min(124, alto / ps.length);
  const filas = ps.map((p, i) => {
    const num = (
      <Rect layout width={72} height={72} radius={36} fill={K.cabecera} stroke={K.borde} lineWidth={2}
            justifyContent={'center'} alignItems={'center'}>
        <Txt text={String(p.numero)} fontFamily={F} fontWeight={800} fontSize={34} fill={K.tenue} />
      </Rect>
    ) as Rect;
    const tit = (<Txt text={p.titulo} fontFamily={F} fontWeight={800} fontSize={38} fill={K.texto} />) as Txt;
    const det = (<Txt text={p.detalle} fontFamily={F} fontWeight={500} fontSize={28} fill={K.texto_2} />) as Txt;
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
      f.num.fill(degradado(72), s(8)), f.num.stroke(K.violeta, s(8)), f.numTxt.fill(K.texto, s(8)),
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
  const nm = C.norma!;
  yield* hasta(nm.f);
  const clave = new Set((nm.palabra_clave || '').split(/\s+/).map(limpia).filter((x) => x));
  const ancho = X1 - X0 - 200;
  const fila = (<Layout layout direction={'row'} wrap={'wrap'} gap={[14, 6]} width={ancho} />) as Layout;
  const claves: Txt[] = [];
  for (const w of `«${nm.texto}»`.split(/\s+/).filter((x) => x)) {
    const t = (<Txt text={w} fontFamily={F} fontWeight={600} fontSize={42} lineHeight={60} fill={K.texto} />) as Txt;
    if (clave.has(limpia(w))) claves.push(t);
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
}

// ------------------------------------------------------------------ curso_comparativa
function* comparativa(view: Node): ThreadGenerator {
  const cp = C.comparativa!;
  const n = cp.columnas.length, ancho = X1 - X0, col = ancho / n;
  const top = Y_TIT + 120;
  const cab = cp.columnas.map((c, j) => (
    <Txt text={c} fontFamily={F} fontWeight={800} fontSize={34} fill={K.texto} x={X0 + col * (j + 0.5)} y={top} opacity={0} />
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
      <Txt text={c} fontFamily={F} fontWeight={j === 0 ? 700 : 500} fontSize={30} lineHeight={40} textWrap textAlign={'center'}
           width={col - 40} fill={j === 0 ? K.texto : K.texto_2} x={X0 + col * (j + 0.5)} y={y} opacity={0} />
    ) as Txt);
    for (const c of celdas) view.add(c);
    yield* all(...celdas.map((c) => c.opacity(1, s(8))));
  }
}

// ------------------------------------------------------------------ curso_flujo
function* flujo(view: Node): ThreadGenerator {
  const fl = C.flujo!;
  const n = fl.nodos.length, porFila = n > 5 ? Math.ceil(n / 2) : n;
  const filas = Math.ceil(n / porFila), ancho = X1 - X0;
  const paso = ancho / porFila, caja = Math.min(300, paso - 90);
  const top = Y_TIT + 100, alto = (Y_ABAJO - top) / filas;
  let anterior: Vector2 | null = null;
  for (let i = 0; i < n; i++) {
    yield* hasta(fl.f_nodos[i]);
    const fi = Math.floor(i / porFila), co = i % porFila;
    const p = new Vector2(X0 + paso * (co + 0.5), top + alto * (fi + 0.5));
    const r = (
      <Rect layout padding={[26, 24]} width={caja} radius={20} fill={K.panel} stroke={degradado(caja)} lineWidth={3}
            justifyContent={'center'} x={p.x} y={p.y} scale={0.8} opacity={0}>
        <Txt text={fl.nodos[i]} fontFamily={F} fontWeight={700} fontSize={30} lineHeight={40} textWrap textAlign={'center'}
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

export default makeScene2D(function* (view) {
  view.add(<Rect width={W} height={H} fill={K.fondo} />);            // base opaca (el render exporta con alfa)
  view.add(<Rect width={W} height={H} opacity={0.5}
                 fill={new Gradient({type: 'radial', from: [W * 0.32, -H * 0.42], to: [W * 0.32, -H * 0.42], fromRadius: 0, toRadius: W * 0.55,
                                     stops: [{offset: 0, color: 'rgba(123,77,255,0.22)'}, {offset: 1, color: 'rgba(16,18,27,0)'}]})} />);
  const tit = titular(view);
  const rot = rotulo(view);
  const fp = pie(view);
  const sub = view.children().find((c) => c instanceof Txt && (c as Txt).text() === C.subtitulo) as Txt | undefined;
  yield* hasta(C.f_titulo);
  yield* all(tit.opacity(1, s(10), easeOutCubic), tit.x(X0, s(10)),
             ...(sub ? [sub.opacity(1, s(12))] : []), ...(rot ? [rot.opacity(1, s(12))] : []), ...(fp ? [fp.opacity(1, s(12))] : []));
  const cuerpo: Record<string, (v: Node) => ThreadGenerator> = {
    curso_chat: chat, curso_caso: caso, curso_checklist: checklist, curso_norma: norma,
    curso_comparativa: comparativa, curso_flujo: flujo, curso_cifra: cifra,
  };
  yield* all(cuerpo[C.escena](view), C.escena === 'curso_chat' ? resaltes() : waitFor(0));
  yield* hasta(D.frames - 1);           // el rango de Motion Canvas incluye el ultimo fotograma: N PNG
});
