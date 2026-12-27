/* Las pistas son las mismas que interpola Blender. Cada figura se lleva sus
 * reglas CSS al salir de la página; las capas que comparten hueso usan un reloj. */
let siguiente = 0;
export const valor = (v, i) => (Array.isArray(v) ? v[i % v.length] : v);
export const r2 = (v) => Math.round(v * 100) / 100;

export function esqueleto({ huesos, padres, pistas }, bucle, miniatura = false) {
  const reglas = [];
  const estilos = new Map();

  function animacion(n, cuadro) {
    const inicial = cuadro(0);
    if (!n || miniatura) return inicial;
    const nombre = "cu-m" + siguiente++;
    let claves = "";
    const muestras = Array.from({ length: n }, (_, i) => cuadro(i));
    muestras.push(inicial);
    for (let i = 0; i <= n; i++) {
      if (muestras[i] === muestras[i - 1] && muestras[i] === muestras[i + 1]) continue;
      claves += r2((i * 100) / n) + "%{" + muestras[i] + "}";
    }
    reglas.push("@keyframes " + nombre + "{" + claves + "}");
    return inicial + ";animation:" + nombre + " " + bucle + "s linear infinite";
  }

  function estilo(h) {
    const [x, y] = huesos[h];
    const [px, py] = huesos[padres[h]] || [0, 0];
    const pos = `left:${r2(x - px)}em;bottom:${r2(y - py)}em;`;
    const pista = pistas[h];
    if (!pista) return pos;
    const { x: dx = 0, y: dy = 0, r = 0, sy = 1 } = pista;
    const n = Object.values(pista).find(Array.isArray)?.length;
    return (
      pos +
      animacion(
        n,
        (i) =>
          `transform:translate(${valor(dx, i)}em,${-valor(dy, i)}em) rotate(${-valor(r, i)}deg) scaleY(${valor(sy, i)})`,
      )
    );
  }

  function capa(h, contenido) {
    for (let b = h; b; b = padres[b]) {
      if (!estilos.has(b)) estilos.set(b, estilo(b));
      contenido = `<b class="cu-h" style="${estilos.get(b)}">${contenido}</b>`;
    }
    return contenido;
  }

  function figura(html, nombre, clase = "", escala = 1, sombra = true) {
    const { x = 0, y = 0 } = pistas.raiz || {};
    const n = [x, y].find(Array.isArray)?.length;
    const apoyo =
      sombra && !miniatura
        ? animacion(
            n,
            (i) =>
              `transform:translateX(${valor(x, i)}em) scale(${Math.max(0.45, 1 - Math.max(0, valor(y, i)) / 38)})`,
          )
        : "";
    const css = reglas.length ? `<style>${reglas.join("")}</style>` : "";
    return `<span class="cu-pj ${clase}" role="img" aria-label="${nombre}" style="--e:${escala}">${css}<b class="cu-0">${apoyo ? `<i class="cu-sombra" style="${apoyo}"></i>` : ""}${html}</b></span>`;
  }
  return { capa, figura, animacion };
}

export function objetoArticulado(D, id, forma) {
  const { esqueleto: rig, formas, nombre } = D.objetos[id];
  const motor = esqueleto(rig, D.bucle);
  let primero = 0;
  const html = rig.capas
    .map(([h, n]) => {
      const grupo = formas.slice(primero, primero + n);
      primero += n;
      const [x, y] = rig.huesos[h];
      return motor.capa(h, `<b class="cu-h" style="left:${-x}em;bottom:${-y}em">${grupo.map(forma).join("")}</b>`);
    })
    .join("");
  return motor.figura(html, nombre, "cu-ob", 1, id !== "cometa");
}
