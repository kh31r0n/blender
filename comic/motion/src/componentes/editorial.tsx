// Diseno «editorial» de los paneles (temas de maqueta fotografiada: arcilla, cobalto y hormigon; motion.json -> diseno).
// Sin bloque de fondo: el titular va en tinta sobre el propio estudio, con un velo suave que lo aclara, alineado a la
// izquierda y en minusculas. El titular se ve entero desde el principio, atenuado, y cada palabra se enciende con la voz: la franja
// nunca queda vacia. Las cifras y etiquetas van en tinta; el color solo lo llevan las marcas (barras, puntos, arco).
import {Circle, Gradient, Line, Node, Rect, Txt} from '@motion-canvas/2d';
import {
  all, createSignal, easeInCubic, easeInOutCubic, easeOutBack, easeOutCubic, ThreadGenerator, Vector2,
} from '@motion-canvas/core';
import {BH, BW, color, F_MONO, F_SANS, FPS, formato, hasta, medir, P, partir, s, texto, VERTICAL, Zona} from '../estilo';
import {Cinta, Numero, Panel, Titular, Visual} from '../tipos';

const M = VERTICAL ? 72 : 64;                         // margen izquierdo y derecho
const W = BW - 2 * M;
const X0 = -BW / 2 + M;
const TINTA = P.texto;
const SUAVE = P.texto + 'B8';                         // etiquetas: tinta al 72 %
const PISTA = P.texto + '24';                         // pistas, ejes y celdas vacias: tinta al 14 %

export interface Pieza { nodo: Node; anima: () => ThreadGenerator }
const vacio = (): Pieza => ({nodo: <Node /> as Node, anima: function* () {}});

/** texto con el ancla en su borde izquierdo (o derecho con ancla 1) */
function T(t: string | (() => string), fs: number, x: number, y: number, o: {peso?: number; fill?: string; ancla?: number; fam?: string; esp?: number} = {}): Txt {
  return <Txt text={t} fontFamily={o.fam ?? F_SANS} fontWeight={o.peso ?? 700} fontSize={fs} fill={o.fill ?? TINTA} x={x} y={y}
              offset={[o.ancla ?? -1, 0]} letterSpacing={(o.esp ?? -0.02) * fs} /> as Txt;
}
/** etiqueta con su punto de color delante: el color identifica, el texto se lee en tinta */
function marcada(t: string, col: string, fs: number, x: number, y: number): Node {
  const n = <Node x={x} y={y} /> as Node;
  n.add(<Circle size={fs * 0.5} fill={col} x={fs * 0.25} />);
  n.add(T(t, fs, fs * 0.82, 0, {peso: 600, fill: SUAVE, esp: 0}));
  return n;
}
/** primera letra en mayuscula; lo demas, como viene */
const cap = (t = '') => t.charAt(0).toLocaleUpperCase('es') + t.slice(1);

// ---------------------------------------------------------------- velo
export function velo(): {nodo: Node; entra: () => ThreadGenerator; sale: () => ThreadGenerator; llena: () => void} {
  const largo = (VERTICAL ? BH : BW) * 1.25, alfa = P.velo ?? 0.6;
  const h = (a: number) => P.fondo + Math.round(a * 255).toString(16).padStart(2, '0');
  const stops = [{offset: 0, color: h(alfa)}, {offset: 0.55, color: h(alfa * 0.72)}, {offset: 1, color: h(0)}];
  const nodo = (VERTICAL
    ? <Rect width={BW} height={largo} y={-BH / 2 + largo / 2} fill={new Gradient({type: 'linear', from: [0, -largo / 2], to: [0, largo / 2], stops})} />
    : <Rect width={largo} height={BH} x={-BW / 2 + largo / 2} fill={new Gradient({type: 'linear', from: [-largo / 2, 0], to: [largo / 2, 0], stops})} />) as Rect;
  nodo.opacity(0);
  return {nodo, entra: function* () { yield* nodo.opacity(1, s(10), easeOutCubic); }, sale: function* () { yield* nodo.opacity(0, s(8), easeInCubic); }, llena: () => nodo.opacity(1)};
}

// ---------------------------------------------------------------- reparto de la franja
const ALTO_CINTA = 66, AIRE = 44;
interface Reparto { cinta: number; titular: {x: number; y: number; fs: number; lineas: string[][]}; visual: Zona }

export function reparto(p: Panel): Reparto {
  const pal = p.titular.palabras.map((q) => q.tn ?? q.t);
  const top = -BH / 2 + (VERTICAL ? 96 : 80) + (p.cinta || p.visual.tipo === 'pasos' ? ALTO_CINTA : 0), fondo = BH / 2 - 26;
  const max = p.titular.grande ? 124 : 92, lin = p.titular.grande ? 3 : VERTICAL ? 2 : 3;
  let fs = max, lineas = partir(pal, fs, W);
  while (fs > 48 && (lineas.length > lin || lineas.some((l) => medir(l.join(' '), fs) > W))) { fs -= 2; lineas = partir(pal, fs, W); }
  const ht = lineas.length * fs * 1.08;
  const libre = fondo - top - ht - AIRE;
  const hv = p.titular.grande ? 0 : Math.min(libre, VERTICAL ? 330 : 420);
  // en vertical el bloque cuelga de arriba; en la columna horizontal va centrado
  const y0 = VERTICAL ? top : Math.max(top, -(ht + (hv ? AIRE + hv : 0)) / 2);
  return {cinta: VERTICAL ? -BH / 2 + 78 : y0 - ALTO_CINTA, titular: {x: X0, y: y0, fs, lineas}, visual: {x: 0, y: y0 + ht + AIRE + hv / 2, w: W, h: hv}};
}

// ---------------------------------------------------------------- titular
export function titular(t: Titular, r: Reparto['titular'], inicio: number): Pieza {
  const nodo = <Node /> as Node;
  // el naranja y el verde de las marcas son claros para texto: la palabra clave usa su version oscura (contraste >= 3)
  const col = (t.color === 'bueno' ? P.tinta_bueno : t.color === 'espera' || (t.color === 'neutro' && P.acento === P.espera) ? P.tinta_espera : t.color === 'neutro' ? P.tinta_bueno : null)
    ?? color(t.color === 'neutro' ? 'acento' : t.color);
  const {fs} = r, espacio = medir('a a', fs) - medir('aa', fs);
  const palabras: {n: Txt; b: Rect | null; clave: boolean; f: number}[] = [];
  let k = 0;
  r.lineas.forEach((linea, i) => {
    let x = r.x;
    const y = r.y + fs * 1.08 * (i + 0.5);
    for (const w of linea) {
      const q = t.palabras[k++], a = medir(w, fs), aire = q.clave && t.bloque ? fs * 0.16 : 0;
      x += x > r.x ? aire : aire * 0.9;
      const b = q.clave && t.bloque
        ? <Rect x={x + a / 2} y={y + fs * 0.03} width={a + fs * 0.3} height={fs * 1.02} radius={fs * 0.16} fill={col} opacity={0} scale={[0.9, 0.9]} /> as Rect : null;
      if (b) nodo.add(b);
      const n = T(w, fs, x, y, {peso: 800, esp: -0.03});
      n.opacity(0);
      nodo.add(n);
      palabras.push({n, b, clave: q.clave, f: q.f});
      x += a + espacio + aire;
    }
  });
  return {nodo, anima: function* () {
    yield* all(...palabras.map((q, i) => (function* () {
      const y = q.n.y();
      yield* hasta(inicio + 2 + i);
      q.n.y(y + fs * 0.16);
      yield* all(q.n.opacity(0.26, s(6), easeOutCubic), q.n.y(y, s(8), easeOutCubic));
      yield* hasta(q.f);
      yield* all(q.n.opacity(1, s(4), easeOutCubic), q.clave ? q.n.fill(q.b ? P.sobre ?? '#FFFFFF' : col, s(4)) : q.n.fill(TINTA, s(1)),
                 ...(q.b ? [q.b.opacity(1, s(3)), q.b.scale(1, s(7), easeOutBack)] : []));
    })()));
  }};
}

// ---------------------------------------------------------------- cinta de pasos: tramos finos y el nombre del paso activo
export interface Fichas { nodo: Node; pon: (activo: number, hechos: number[]) => void; n: number }
export function cinta(c: Cinta, y: number): Fichas {
  const nodo = <Node y={y} /> as Node, n = c.pasos.length, hueco = 10, w = (W - hueco * (n - 1)) / n;
  const act = createSignal(0), hechos = createSignal<number[]>([]);
  const nombre = createSignal('');
  for (let i = 0; i < n; i++) {
    nodo.add(<Rect x={X0 + i * (w + hueco)} offset={[-1, 0]} width={w} height={8} radius={4}
                   fill={() => (act() === i + 1 ? P.acento : hechos().includes(i + 1) ? P.texto + 'A0' : PISTA)} />);
  }
  nodo.add(T(() => nombre(), 32, X0, 38, {peso: 700, fill: SUAVE, esp: 0}));
  return {nodo, n, pon: (a, h) => { act(a); hechos(h); nombre(a ? `Paso ${a} de ${n} · ${cap(c.pasos[a - 1])}` : h.length >= n ? 'Ciclo completo' : ''); }};
}
/** ciclo rapido: los pasos se repiten cada vez mas deprisa */
export function* bucle(f: {n: number; pon: Fichas['pon']}, inicio: number, fin: number): ThreadGenerator {
  const a = inicio + Math.round(0.1 * (fin - inicio)), z = fin - Math.round(0.1 * (fin - inicio)), todos = Array.from({length: f.n}, (_, k) => k + 1);
  let d = 0.5 * FPS, t = a;
  yield* hasta(a);
  while (t < z) {
    for (let i = 1; i <= f.n && t < z; i++) { f.pon(i, todos.filter((k) => k < i)); t += Math.max(3, Math.round(d)); yield* hasta(t); }
    d *= 0.72;
  }
  f.pon(0, todos);
}

// ---------------------------------------------------------------- visuales
const entrada = function* (n: Node, dy = 26): ThreadGenerator {
  const y = n.y(); n.y(y + dy); n.opacity(0);
  yield* all(n.opacity(1, s(9), easeOutCubic), n.y(y, s(11), easeOutCubic));
};
const dur = (v: Visual, p: Panel) => Math.max(12, Math.min(Math.round(1.8 * FPS), Math.round(0.6 * (p.fin - v.f_accion))));
const ancho = (n: Numero, fs: number) => medir(texto(n, n.v), fs);

function contador(v: Visual, z: Zona, p: Panel): Pieza {
  if (!v.valor_num) return tarjeta({...v, items: [{etiqueta: v.etiqueta ?? '', valor: v.valor ?? '', color: v.color ?? 'neutro'}]}, z);
  const n0 = v.valor_num, n1 = v.hasta_num, fin = n1 ?? n0, val = createSignal(n0.v);
  let fs = Math.min(z.h * 0.86, 236);
  while (fs > 70 && Math.max(ancho(n0, fs), ancho(fin, fs)) > z.w * 0.62) fs -= 4;
  const nodo = <Node y={z.y} /> as Node, w = Math.max(ancho({...n0, suf: fin.suf, pre: fin.pre}, fs), ancho(fin, fs));
  const cifra = T(() => texto(fin, val()), fs, X0, 0, {peso: 800, esp: -0.03});
  nodo.add(cifra);
  const x = X0 + w + fs * 0.22, lineas = partir(cap(v.etiqueta).split(' '), 42, z.w - w - fs * 0.22 - 40), alto = lineas.length * 50 + (n1 ? 50 : 0);
  nodo.add(<Rect x={x - 6} offset={[-1, 0]} width={8} height={Math.max(alto, fs * 0.6)} radius={4} fill={color(v.color)} />);
  lineas.forEach((l, i) => nodo.add(T(l.join(' '), 42, x + 26, -alto / 2 + 25 + i * 50, {peso: 700, esp: -0.01})));
  if (n1) nodo.add(T(`antes ${texto(n0, n0.v)}`, 34, x + 26, alto / 2 - 25, {peso: 500, fill: SUAVE, esp: 0}));
  nodo.opacity(0);
  return {nodo, anima: function* () {
    yield* entrada(nodo); yield* hasta(v.f_accion);
    if (n1 && n1.v !== n0.v) yield* val(n1.v, s(dur(v, p)), easeOutCubic);
  }};
}

function cifras(v: Visual, z: Zona): Pieza {
  const items = (v.items ?? []).slice(0, 2), nodo = <Node y={z.y} /> as Node, col = z.w / 2;
  let fs = Math.min(z.h * 0.62, 168);
  while (fs > 56 && items.some((it) => medir(it.valor, fs) > col * 0.86)) fs -= 4;
  const grupos = items.map((it, i) => {
    const g = <Node x={X0 + i * (col + 18)} /> as Node;
    g.add(T(it.valor, fs, 0, -20, {peso: 800, esp: -0.03}));
    g.add(marcada(cap(it.etiqueta), color(it.color), 34, 0, fs * 0.5 + 18));
    g.opacity(0); nodo.add(g); return g;
  });
  const raya = <Line points={[[X0 + col - 18, -z.h * 0.3], [X0 + col - 18, z.h * 0.3]]} stroke={PISTA} lineWidth={3} end={0} /> as Line;
  nodo.add(raya);
  return {nodo, anima: function* () {
    yield* all(entrada(grupos[0]), raya.end(1, s(9), easeOutCubic), ...(grupos[1] ? [(function* () { yield* hasta(v.f + 4); yield* entrada(grupos[1]); })()] : []));
  }};
}

// barras horizontales: la etiqueta se lee entera y la comparacion va de izquierda a derecha
function barras(v: Visual, z: Zona): Pieza {
  const items = (v.items ?? []).filter((it) => it.num).slice(0, 4), nodo = <Node y={z.y} /> as Node, n = items.length;
  const wr = v.resultado ? Math.min(z.w * 0.34, 330) : 0, wb = z.w - wr - (wr ? 36 : 0);
  const paso = Math.min(z.h / n, 122), fsE = Math.min(32, paso * 0.28), g = Math.min(44, paso * 0.36), alto = paso * n;
  const max = Math.max(...items.map((it) => Math.abs(it.num!.v))) || 1, fsV = Math.min(48, g * 1.1);
  const libre = wb - Math.max(...items.map((it) => medir(it.valor, fsV))) - 22;
  const crecen: (() => ThreadGenerator)[] = [];
  items.forEach((it, i) => {
    const y = -alto / 2 + paso * i, yb = y + fsE * 1.45 + g / 2, w = Math.max(10, (Math.abs(it.num!.v) / max) * libre), k = createSignal(0);
    nodo.add(T(cap(it.etiqueta), fsE, X0, y + fsE * 0.62, {peso: 600, fill: SUAVE, esp: 0}));
    nodo.add(<Rect x={X0} y={yb} offset={[-1, 0]} width={() => Math.max(1, w * k())} height={g} radius={[0, 9, 9, 0]} fill={color(it.color)} />);
    const val = T(() => texto(it.num!, it.num!.v * k()), fsV, 0, yb, {peso: 800});
    val.x(() => X0 + w * k() + 16); nodo.add(val);
    crecen.push(function* () { yield* k(1, s(16), easeOutCubic); });
  });
  let res: Node | null = null;
  if (v.resultado) {
    const pal = v.resultado.split(' '); let fs = 118;
    while (fs > 44 && medir(pal[0], fs) > wr) fs -= 4;
    res = <Node x={X0 + z.w - wr} /> as Node;
    res.add(T(pal[0], fs, 0, pal.length > 1 ? -fs * 0.22 : 0, {peso: 800, esp: -0.03}));
    if (pal.length > 1) res.add(T(pal.slice(1).join(' '), Math.min(44, fs * 0.42), 0, fs * 0.5, {peso: 700, esp: -0.01}));
    res.opacity(0); nodo.add(res);
  }
  nodo.opacity(0);
  return {nodo, anima: function* () {
    yield* entrada(nodo, 16);
    yield* all(...crecen.map((g_, i) => (function* () { yield* hasta(v.f_accion + i * 6); yield* g_(); })()));
    if (res) yield* entrada(res, 18);
  }};
}

function linea(v: Visual, z: Zona): Pieza {
  const series = (v.items ?? []).filter((it) => (it.puntos ?? []).length >= 2).slice(0, 2), nodo = <Node y={z.y} /> as Node;
  const we = Math.max(0, ...series.map((it) => medir(cap(it.etiqueta), 30))) + 44, der = X0 + z.w - we, top = -z.h / 2 + (v.titulo ? 54 : 12), base = z.h / 2 - 10;
  const ys = series.flatMap((it) => it.puntos!), lo = Math.min(...ys), hi = Math.max(...ys);
  const py = (q: number) => base - 14 - ((q - lo) / (hi - lo || 1)) * (base - top - 28);
  if (v.titulo) nodo.add(T(cap(v.titulo), 32, X0, -z.h / 2 + 18, {peso: 600, fill: SUAVE, esp: 0}));
  for (const k of [0, 0.5, 1]) nodo.add(<Line points={[[X0, base - k * (base - top)], [der, base - k * (base - top)]]} stroke={k ? PISTA : P.texto + '66'} lineWidth={k ? 2 : 3} />);
  const fines = series.map((it) => py(it.puntos![it.puntos!.length - 1]));
  if (fines.length > 1 && Math.abs(fines[0] - fines[1]) < 38) { const s_ = fines[0] <= fines[1] ? -1 : 1, m = (fines[0] + fines[1]) / 2; fines[0] = m + s_ * 19; fines[1] = m - s_ * 19; }
  const trazos = series.map((it, j) => {
    const pts = it.puntos!, xy = pts.map((q, i) => new Vector2(X0 + 14 + (i / (pts.length - 1)) * (der - X0 - 28), py(q)));
    const l = <Line points={xy} stroke={color(it.color)} lineWidth={6} end={0} lineCap={'round'} lineJoin={'round'} radius={26} /> as Line;
    const punta = <Circle position={() => l.getPointAtPercentage(l.end()).position} size={22} fill={color(it.color)} stroke={P.fondo} lineWidth={5} opacity={0} /> as Circle;
    const lab = T(cap(it.etiqueta), 30, der + 18, fines[j], {peso: 700, esp: 0}); lab.opacity(0);
    nodo.add(l); nodo.add(punta); nodo.add(lab);
    return function* (): ThreadGenerator { punta.opacity(1); yield* l.end(1, s(Math.round(1.2 * FPS)), easeInOutCubic); yield* lab.opacity(1, s(6)); };
  });
  nodo.opacity(0);
  return {nodo, anima: function* () { yield* entrada(nodo, 16); yield* hasta(v.f_accion); yield* all(...trazos.map((g) => g())); }};
}

/** rejilla de celdas a la izquierda y la cifra con su etiqueta a la derecha (unidades y cola) */
function rejilla(z: Zona, total: number, cols: number, redonda: boolean, col: string, lleno: (i: number) => number, cifra: () => string, muestra: string, etiquetas: string[]): Node {
  const nodo = <Node y={z.y} /> as Node, filas = Math.ceil(total / cols), paso = Math.min(z.h / filas, (z.w * 0.58) / cols);
  for (let i = 0; i < total; i++) {
    const x = X0 + paso * (i % cols + 0.5), y = (Math.floor(i / cols) - (filas - 1) / 2) * paso;
    nodo.add(<Rect x={x} y={y} size={paso * 0.72} radius={redonda ? paso : paso * 0.2} fill={PISTA} />);
    nodo.add(<Rect x={x} y={y} size={paso * 0.72} radius={redonda ? paso : paso * 0.2} fill={col} opacity={() => lleno(i)} scale={() => 0.5 + 0.5 * lleno(i)} />);
  }
  const xl = X0 + paso * cols + 34, wl = z.w - paso * cols - 34; let fs = Math.min(150, z.h * 0.5);
  while (fs > 56 && medir(muestra, fs) > wl) fs -= 4;
  const ls = etiquetas.filter(Boolean).flatMap((t) => partir(t.split(' '), 34, wl).map((l) => l.join(' '))), h = fs * 0.95 + ls.length * 42;
  nodo.add(T(cifra, fs, xl, -h / 2 + fs * 0.45, {peso: 800, esp: -0.03}));
  ls.forEach((t, i) => nodo.add(T(t, 34, xl, -h / 2 + fs * 0.95 + 22 + i * 42, {peso: 600, fill: SUAVE, esp: 0})));
  nodo.opacity(0);
  return nodo;
}

function unidades(v: Visual, z: Zona): Pieza {
  const total = v.total ?? 100, m = Math.round(v.valor_num?.v ?? 0), k = createSignal(0);
  const nodo = rejilla(z, total, total > 40 ? 20 : 10, true, color(v.color), (i) => (i < m ? Math.max(0, Math.min(1, k() - i)) : 0), () => String(Math.min(m, Math.round(k()))), String(m),
                       [`de cada ${total}`, v.etiqueta ?? '']);
  return {nodo, anima: function* () { yield* entrada(nodo, 16); yield* hasta(v.f_accion); yield* k(m, s(Math.round(0.9 * FPS)), easeInOutCubic); }};
}

function cola(v: Visual, z: Zona, p: Panel): Pieza {
  const a = Math.round(v.valor_num?.v ?? 0), b = Math.round(v.hasta_num?.v ?? a), max = Math.max(1, a, b), n = Math.min(40, max), val = createSignal(a);
  const nodo = rejilla(z, n, Math.min(10, n), false, color(v.color), (i) => Math.max(0, Math.min(1, (n * val()) / max - i)), () => formato(Math.round(val()), 0), formato(max, 0), [cap(v.etiqueta)]);
  return {nodo, anima: function* () { yield* entrada(nodo, 16); yield* hasta(v.f_accion); if (a !== b) yield* val(b, s(dur(v, p)), easeInOutCubic); }};
}

// pasos: una linea de tiempo que se llena hasta el paso activo
function pasos(v: Visual, z: Zona, p: Panel): Pieza {
  const lista = v.pasos ?? [], n = lista.length;
  if (!n) return vacio();
  const nodo = <Node y={z.y - (v.rapido && v.valor_num ? z.h * 0.16 : 0)} /> as Node, hueco = z.w / n, r = Math.min(40, hueco * 0.26);
  const act = createSignal(0), hechos = createSignal<number[]>(v.hechos ?? []), xs = lista.map((_, i) => X0 + hueco * (i + 0.5)), avance = createSignal(0);
  const larga = Math.max(...lista.map((t) => medir(cap(t), 30))), fs = Math.min(32, (30 * (hueco - 14)) / larga);
  nodo.add(<Line points={[[xs[0], -24], [xs[n - 1], -24]]} stroke={PISTA} lineWidth={6} lineCap={'round'} />);
  nodo.add(<Line points={[[xs[0], -24], [xs[n - 1], -24]]} stroke={P.acento} lineWidth={6} lineCap={'round'} end={() => avance() / Math.max(1, n - 1)} />);
  lista.forEach((t, i) => {
    const on = () => act() === i + 1, ya = () => hechos().includes(i + 1);
    nodo.add(<Circle x={xs[i]} y={-24} size={() => r * 2 * (on() ? 1.22 : 1)} fill={() => (on() ? P.acento : ya() ? TINTA : P.fondo)} stroke={() => (on() ? P.acento : ya() ? TINTA : P.texto + '55')} lineWidth={4} />);
    nodo.add(<Txt text={String(i + 1)} fontFamily={F_SANS} fontWeight={800} fontSize={r * 0.95} x={xs[i]} y={-23} fill={() => (on() ? P.sobre ?? '#FFFFFF' : ya() ? P.fondo : SUAVE)} />);
    nodo.add(<Txt text={cap(t)} fontFamily={F_SANS} fontWeight={700} fontSize={fs} x={xs[i]} y={r * 1.22 + 12} fill={() => (on() ? TINTA : SUAVE)} />);
  });
  const pon = (a: number, h: number[]) => { act(a); hechos(h); };
  let val: ReturnType<typeof createSignal<number>> | null = null;
  if (v.rapido && v.valor_num) {
    val = createSignal(v.valor_num.v); const fin = v.hasta_num ?? v.valor_num, fz = Math.min(110, z.h * 0.34), vv = val;
    nodo.add(T(() => texto(fin, vv()), fz, X0, z.h * 0.42, {peso: 800, esp: -0.03}));
    nodo.add(T(cap(v.etiqueta), 38, X0 + Math.max(ancho(fin, fz), ancho(v.valor_num, fz)) + 24, z.h * 0.42, {peso: 600, fill: SUAVE, esp: 0}));
  }
  const previo = Math.max(0, ...(v.hechos ?? [0]).map((h) => h - 1)); avance(v.rapido ? 0 : previo);
  nodo.opacity(0);
  return {nodo, anima: function* () {
    yield* entrada(nodo, 16);
    if (v.rapido) {
      const a = p.inicio + Math.round(0.1 * (p.fin - p.inicio)), zf = p.fin - Math.round(0.1 * (p.fin - p.inicio));
      yield* all(bucle({n, pon: (i, h) => { pon(i, h); avance(i ? i - 1 : n - 1); }}, p.inicio, p.fin),
                 val && v.hasta_num ? (function* () { yield* hasta(a); yield* val!(v.hasta_num!.v, s(Math.max(12, zf - a)), easeOutCubic); })() : (function* () {})());
    } else {
      yield* hasta(v.f_accion); yield* avance(Math.max(0, (v.activo ?? 1) - 1), s(8), easeInOutCubic); pon(v.activo ?? 0, v.hechos ?? []);
    }
  }};
}

// tarjeta: un registro del caso, como una ficha de cristal claro; con un solo dato, el estado en grande
function tarjeta(v: Visual, z: Zona): Pieza {
  const items = (v.items ?? []).slice(0, 4), n = Math.max(1, items.length), uno = n === 1;
  const fila = uno ? 138 : Math.min(76, (z.h - 74) / n), cab = v.titulo ? 62 : 20, h = cab + fila * n + 12;
  let fs = uno ? 66 : Math.min(38, fila * 0.52); const w = uno ? Math.min(z.w, 700) : z.w;
  while (fs > 24 && items.some((it) => medir(it.valor, fs) + (uno ? 0 : medir(cap(it.etiqueta), fs * 0.9)) + 130 > w)) fs -= 2;
  const nodo = <Rect x={X0 + w / 2} y={z.y - z.h / 2 + h / 2} width={w} height={h} radius={26} fill={'#FFFFFFD9'} stroke={'#FFFFFF'} lineWidth={2}
                     shadowColor={'#10182833'} shadowBlur={44} shadowOffset={[0, 18]} /> as Rect;
  if (v.titulo) nodo.add(<Txt text={v.titulo} fontFamily={F_MONO} fontWeight={500} fontSize={25} fill={SUAVE} x={-w / 2 + 34} y={-h / 2 + 36} offset={[-1, 0]} />);
  const filas = items.map((it, i) => {
    const g = <Node y={-h / 2 + cab + fila * (i + 0.5)} /> as Node, a = medir(it.valor, fs);
    if (uno) {
      g.add(T(cap(it.etiqueta), 30, -w / 2 + 34, -40, {peso: 600, fill: SUAVE, esp: 0}));
      g.add(<Circle size={34} fill={color(it.color)} x={-w / 2 + 51} y={20} />); g.add(T(it.valor, fs, -w / 2 + 88, 17, {peso: 800}));
    } else {
      if (i) g.add(<Line points={[[-w / 2 + 34, -fila / 2], [w / 2 - 34, -fila / 2]]} stroke={PISTA} lineWidth={2} />);
      g.add(T(cap(it.etiqueta), fs * 0.9, -w / 2 + 34, 0, {peso: 500, fill: SUAVE, esp: 0})); g.add(T(it.valor, fs, w / 2 - 34, 0, {ancla: 1}));
      if (it.color !== 'neutro') g.add(<Circle size={20} fill={color(it.color)} x={w / 2 - 34 - a - 26} />);
    }
    g.opacity(0); nodo.add(g); return g;
  });
  nodo.opacity(0);
  return {nodo, anima: function* () {
    yield* entrada(nodo, 30);
    yield* all(...filas.map((g, i) => (function* () { yield* hasta(Math.min(v.f + 6, v.f_accion) + i * 5); yield* entrada(g, 12); })()));
  }};
}

function medidor(v: Visual, z: Zona): Pieza {
  const pct = Math.max(0, Math.min(100, v.valor_num?.v ?? 0)), r = Math.min(z.h * 0.8, z.w * 0.27), k = createSignal(0), g = r * 0.2;
  const nodo = <Node y={z.y + r * 0.45} /> as Node, cx = X0 + r + g / 2;
  nodo.add(<Circle x={cx} size={r * 2} startAngle={180} endAngle={360} stroke={PISTA} lineWidth={g} lineCap={'round'} />);
  nodo.add(<Circle x={cx} size={r * 2} startAngle={180} endAngle={() => 180 + Math.max(0.5, 180 * k() / 100)} stroke={color(v.color)} lineWidth={g} lineCap={'round'} />);
  nodo.add(<Txt text={() => texto(v.valor_num!, k())} fontFamily={F_SANS} fontWeight={800} fontSize={r * 0.46} letterSpacing={-r * 0.012} fill={TINTA} x={cx} y={-r * 0.2} />);
  const xl = cx + r + g / 2 + 40; partir(cap(v.etiqueta).split(' '), 42, X0 + z.w - xl).forEach((l, i, t) => nodo.add(T(l.join(' '), 42, xl, -r * 0.45 + (i - (t.length - 1) / 2) * 50, {peso: 700, esp: -0.01})));
  nodo.opacity(0);
  return {nodo, anima: function* () { yield* entrada(nodo, 20); yield* hasta(v.f_accion); yield* k(pct, s(Math.round(1.1 * FPS)), easeInOutCubic); }};
}

export function visual(v: Visual, z: Zona, p: Panel): Pieza {
  switch (v.tipo) {
    case 'contador': return contador(v, z, p);
    case 'cifras': return cifras(v, z);
    case 'barras': return barras(v, z);
    case 'linea': return linea(v, z);
    case 'unidades': return unidades(v, z);
    case 'pasos': return pasos(v, z, p);
    case 'tarjeta': return tarjeta(v, z);
    case 'medidor': return medidor(v, z);
    case 'cola': return cola(v, z, p);
    default: return vacio();
  }
}
