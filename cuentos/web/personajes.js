/* Los personajes de los tres libros, solo con HTML y CSS: cada forma es un <i> recortado con clip-path: polygon().
 * Los contornos salen de cuentos.json, gigantes.json y mayores.json, los mismos archivos con los que Blender dibuja los del cuento. */
import { esqueleto, objetoArticulado, valor, r2 } from "./movimientos.js?v=1";

// Mismo peso suave que en la malla. Se gira primero el tobillo y después la rodilla.
function doblar(puntos, giros, i) {
  return puntos.map(([x, y]) => {
    const altura = y;
    for (const {
      pivote: [px, py],
      corte,
      ancho,
      r,
    } of giros) {
      const u = Math.min(1, Math.max(0, (corte + ancho - altura) / (2 * ancho)));
      if (!u) continue;
      const k = u * u * (3 - 2 * u);
      const a = (valor(r, i) * Math.PI) / 180;
      const c = Math.cos(a) - 1,
        s = Math.sin(a);
      const dx = x - px,
        dy = y - py;
      x += k * (c * dx - s * dy);
      y += k * (s * dx + c * dy);
    }
    return [x, y];
  });
}

function forma(q, D, roles, o, giros = [], fina = false, motor) {
  const t = D.colores[roles[q.c] || q.c];
  const activos = giros.filter((g) => g.r && q.p.some((p) => p[1] < g.corte + g.ancho));
  const n = !fina && activos.find((g) => Array.isArray(g.r))?.r.length;
  const cuadros = Array.from({ length: n || 1 }, (_, i) => (activos.length ? doblar(q.p, activos, i) : q.p));
  const puntos = cuadros.flat();
  const xs = puntos.map(([x]) => x);
  const ys = puntos.map(([, y]) => y);
  const x = Math.min(...xs),
    Y = Math.max(...ys);
  const w = Math.max(...xs) - x,
    h = Y - Math.min(...ys);
  if (fina && q.m != null && w < 0.9 && h < 0.9) return "";
  const pinta =
    q.m == null
      ? `--a:${t[0]};--b:${t[1]};--c:${t[2]};--d:${t[3]}`
      : `background:${t[q.m === "rubor" ? 2 : q.m === "tinta" ? 0 : q.m]}${q.m === "rubor" ? ";opacity:.32" : q.o ? `;opacity:${q.o}` : ""}`;
  const recorte = (i) =>
    "clip-path:polygon(" + cuadros[i].map(([a, b]) => r2(a - x) + "em " + r2(Y - b) + "em").join(",") + ")";
  const clip = n ? motor.animacion(n, recorte) : recorte(0);
  return `<i class="cu-f"${q.m == null ? " data-v" : ""} style="left:${r2(x - o[0])}em;bottom:${r2(Y - h - o[1])}em;width:${r2(w)}em;height:${r2(h)}em;${clip};${pinta}"></i>`;
}

/* quien = {genero, piel, peinado, ropa}, el nombre de un secundario o el de un amigo gigante, que cambia de cuerpo según la pose. fina = miniatura: se saltan los trazos que no se verían. */
export function personaje(D, quien, pose = "quieto", fina = false) {
  const amigo = typeof quien === "string" ? D.amigos?.[quien] : null;
  const P = (amigo || D).poses[pose];
  const sec = amigo
    ? { ...amigo, ...amigo.cuerpos[P.cuerpo], poses: null }
    : typeof quien === "string"
      ? D.secundarios[quien]
      : null;
  const pro = sec || D.protagonista[quien.genero];
  const H = pro.huesos;
  const { pistas } = D.movimientos[pro.set][pose];
  const motor = esqueleto({ huesos: H, padres: D.padres, pistas }, D.bucle, fina);
  const roles = sec
    ? { piel: sec.piel, pelo: sec.pelo }
    : { piel: D.pieles[quien.piel].color, pelo: pro.peinados[quien.peinado].colores[quien.piel] };
  const grupos = sec
    ? [sec.base || {}, sec.extra?.[pose] || {}, sec.piezas, sec.caras[P.cara]]
    : [
        pro.base,
        P.extra || {},
        pro.ropas[quien.ropa].piezas,
        pro.caras[P.cara],
        pro.peinados[quien.peinado].piezas,
      ];
  let html = "";
  for (const { n, h, h2, h3, corte, ancho } of pro.capas) {
    const formas = grupos.flatMap((g) => g[n] || []);
    if (!formas.length) continue;
    // Los detalles rígidos (dedos, cordones) siguen al hueso completo. Solo se
    // recalculan los polígonos que cruzan una articulación.
    const giros = [];
    if (h3) giros.push({ pivote: H[h3], corte: H[h3][1], ancho: H[h3][1] * 0.42, r: pistas[h3]?.r });
    if (h2) giros.push({ pivote: H[h2], corte, ancho, r: pistas[h2]?.r });
    const tramos = [];
    for (const q of formas) {
      let b = h;
      let pendientes = giros;
      if (h2 && q.p.every(([, y]) => y <= corte - ancho)) {
        b = h2;
        pendientes = giros.slice(0, -1);
        if (h3 && q.p.every(([, y]) => y <= H[h3][1] * 0.58)) {
          b = h3;
          pendientes = [];
        }
      }
      if (tramos.at(-1)?.h !== b) tramos.push({ h: b, formas: "" });
      tramos.at(-1).formas += forma(q, D, roles, H[b], pendientes, fina, motor);
    }
    for (const tramo of tramos) html += motor.capa(tramo.h, tramo.formas);
  }
  return motor.figura(
    html,
    sec ? sec.nombre : "Protagonista",
    amigo ? "cu-gg" : "",
    1,
    !pose.startsWith("monta"),
  );
}

/* Los objetos de 3 a 6 años son cajas con border-radius; los demás, contornos. */
function caja(d, D) {
  const t = D.colores[d.c];
  const radios = (v) => v.map((x) => x + "%").join(" ");
  const s = `left:${r2(d.x - d.w / 2)}em;bottom:${r2(d.y - d.h / 2)}em;width:${d.w}em;height:${d.h}em;border-radius:${radios(d.r.slice(0, 4))}/${radios(d.r.slice(4))};${d.g ? `rotate:${-d.g}deg;` : ""}`;
  if (typeof d.p === "number") return `<i class="cu-f" style="${s}background:${t[d.p]}"></i>`;
  return `<i class="cu-f" style="${s}--a:${t[0]};--b:${t[1]};--c:${t[2]};--d:${t[3]}" data-v></i>`;
}
export const objeto = (D, id) => objetoArticulado(D, id, (q) => ("w" in q ? caja(q, D) : forma(q, D, {}, [0, 0])));
