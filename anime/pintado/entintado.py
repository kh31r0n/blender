"""Motor de entintado limpio y formas cerradas a 4× (NumPy + Pillow + pycairo, sin SciPy/OpenCV).

Incluye:
- Transformada exacta de distancia euclídea 2D en NumPy (Felzenszwalb-Huttenlocher).
- Difusión armónica hacia fuera de una máscara válida para evitar halos de siluetas u otras prendas.
- Esqueletización de Zhang-Suen vectorizada en NumPy.
- Extracción de polilíneas con grosor medido a cada paso, unión de cortes < 3 px, poda de trazos < 6 px,
  suavizado y dibujo en pycairo a 4× con puntas afinadas.
- Limpieza de sombras y brillos a 4× con bordes limpios donde el dibujo corta duro y degradado donde es suave.
"""
import math
import cairo
import numpy as np
from PIL import Image, ImageFilter


def blur_np(a, radio):
    """Desenfoque gaussiano rápido sobre un array float 2D o 3D usando Pillow."""
    if radio <= 0.05:
        return a.astype(float, copy=True)
    a_f = np.asarray(a, float)
    lo, hi = float(a_f.min()), float(a_f.max())
    if hi - lo < 1e-9:
        return a_f.copy()
    norm = np.clip((a_f - lo) / (hi - lo) * 255.0, 0.0, 255.0).astype(np.uint8)
    pil = Image.fromarray(norm).filter(ImageFilter.GaussianBlur(float(radio)))
    return np.asarray(pil, float) / 255.0 * (hi - lo) + lo


def dilatar(mask, r):
    """Dilatación morfológica circular aproximada de radio `r` píxeles usando MaxFilter/blur."""
    if r <= 0:
        return mask.astype(bool, copy=True)
    # Exacta por desplazamientos enteros dentro del disco de radio r (r suele ser 1..12 px).
    ri = int(math.ceil(r))
    H, W = mask.shape
    pad = np.pad(mask.astype(bool), ri, constant_values=False)
    out = np.zeros((H, W), bool)
    r2 = r * r + 1e-6
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            if dx * dx + dy * dy <= r2:
                out |= pad[ri + dy:ri + dy + H, ri + dx:ri + dx + W]
    return out


def erosionar(mask, r):
    """Erosión morfológica circular exacta de radio `r` píxeles."""
    if r <= 0:
        return mask.astype(bool, copy=True)
    ri = int(math.ceil(r))
    H, W = mask.shape
    pad = np.pad(mask.astype(bool), ri, constant_values=False)
    out = np.ones((H, W), bool)
    r2 = r * r + 1e-6
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            if dx * dx + dy * dy <= r2:
                out &= pad[ri + dy:ri + dy + H, ri + dx:ri + dx + W]
    return out


def cerrar_bin(mask, r=1.5):
    return erosionar(dilatar(mask, r), r)


def abrir_bin(mask, r=1.0):
    return dilatar(erosionar(mask, r), r)


# ---- Transformada exacta de distancia euclídea 2D (Felzenszwalb-Huttenlocher) -----------------------------------
def _edt_1d_filas(f):
    """f: (M, N) distancias al cuadrado (0 en semillas, <=1e8 fuera). Devuelve min_q (f(q) + (p - q)^2) por fila."""
    M, N = f.shape
    f = np.minimum(f, 1e8)
    v = np.zeros((M, N), np.int32)
    z = np.full((M, N + 2), 1e15, np.float64)
    z[:, 0] = -1e15
    k = np.zeros(M, np.int32)
    rows = np.arange(M)
    for q in range(1, N):
        fq = f[:, q] + q * q
        while True:
            vk = v[rows, k]
            s = (fq - (f[rows, vk] + vk * vk)) / (2.0 * (q - vk))
            retro = s <= z[rows, k]
            if not retro.any():
                break
            k[retro] -= 1
        vk = v[rows, k]
        s = (fq - (f[rows, vk] + vk * vk)) / (2.0 * (q - vk))
        k += 1
        v[rows, k] = q
        z[rows, k] = s
        z[rows, k + 1] = 1e15

    out = np.empty((M, N), np.float64)
    kk = np.zeros(M, np.int32)
    for q in range(N):
        while True:
            avan = (kk < k) & (z[rows, kk + 1] < q)
            if not avan.any():
                break
            kk[avan] += 1
        vk = v[rows, kk]
        out[:, q] = (q - vk) ** 2 + f[rows, vk]
    return out


def edt_2d(semillas):
    """Distancia euclídea exacta en píxeles desde cada punto al píxel True más cercano de `semillas`."""
    sem = np.asarray(semillas, bool)
    if not sem.any():
        return np.full(sem.shape, 1e4, float)
    f = np.where(sem, 0.0, 1e8)
    d1 = _edt_1d_filas(f)
    d2 = _edt_1d_filas(d1.T).T
    return np.sqrt(np.maximum(d2, 0.0))


def difundir_interior(img, mask_valida, escalas=(16.0, 8.0, 4.0, 2.0, 1.0)):
    """Rellena suavemente fuera de `mask_valida` con los tonos vecinos del interior (pirámide normalizada)."""
    arr = np.asarray(img, float)
    m = np.asarray(mask_valida, bool).astype(float)
    es_3d = arr.ndim == 3
    if es_3d:
        m_exp = m[..., None]
    else:
        m_exp = m
    cur = arr * m_exp
    peso = m.copy()
    # Inicializar fuera usando el desenfoque más amplio normalizado, y refinar hacia el borde.
    out = arr.copy()
    for r in escalas:
        if es_3d:
            num = np.stack([blur_np(cur[..., c], r) for c in range(arr.shape[2])], -1)
            den = np.maximum(blur_np(peso, r)[..., None], 1e-5)
        else:
            num = blur_np(cur, r)
            den = np.maximum(blur_np(peso, r), 1e-5)
        est = num / den
        out = np.where(m_exp > 0.5, arr, est)
        cur = out
        peso = np.ones_like(m)
    return out


# ---- Esqueleto de Zhang-Suen en NumPy ---------------------------------------------------------------------------
def zhang_suen(mask):
    """Adelgazamiento binario de Zhang-Suen en NumPy puro sobre el recorte activo de `mask`."""
    m_full = np.asarray(mask, bool)
    ys, xs = np.where(m_full)
    if not len(ys):
        return np.zeros_like(m_full)
    y0, y1 = max(0, int(ys.min()) - 2), min(m_full.shape[0], int(ys.max()) + 3)
    x0, x1 = max(0, int(xs.min()) - 2), min(m_full.shape[1], int(xs.max()) + 3)
    I = np.pad(m_full[y0:y1, x0:x1].astype(np.uint8), 1, constant_values=0)

    while True:
        cambio = False
        for paso in (0, 1):
            P2 = I[:-2, 1:-1]
            P3 = I[:-2, 2:]
            P4 = I[1:-1, 2:]
            P5 = I[2:, 2:]
            P6 = I[2:, 1:-1]
            P7 = I[2:, :-2]
            P8 = I[1:-1, :-2]
            P9 = I[:-2, :-2]
            C = I[1:-1, 1:-1]

            B = P2 + P3 + P4 + P5 + P6 + P7 + P8 + P9
            A = ((P2 == 0) & (P3 == 1)).astype(np.uint8) + \
                ((P3 == 0) & (P4 == 1)).astype(np.uint8) + \
                ((P4 == 0) & (P5 == 1)).astype(np.uint8) + \
                ((P5 == 0) & (P6 == 1)).astype(np.uint8) + \
                ((P6 == 0) & (P7 == 1)).astype(np.uint8) + \
                ((P7 == 0) & (P8 == 1)).astype(np.uint8) + \
                ((P8 == 0) & (P9 == 1)).astype(np.uint8) + \
                ((P9 == 0) & (P2 == 1)).astype(np.uint8)

            if paso == 0:
                m1 = P2 * P4 * P6 == 0
                m2 = P4 * P6 * P8 == 0
            else:
                m1 = P2 * P4 * P8 == 0
                m2 = P2 * P6 * P8 == 0

            borrar = (C == 1) & (B >= 2) & (B <= 6) & (A == 1) & m1 & m2
            if borrar.any():
                I[1:-1, 1:-1][borrar] = 0
                cambio = True
        if not cambio:
            break

    out = np.zeros_like(m_full)
    out[y0:y1, x0:x1] = I[1:-1, 1:-1].astype(bool)
    return out


# ---- Trazado de polilíneas, unión de huecos < 3 px y poda < 6 px ------------------------------------------------
_VEC8 = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))


def _largo_poli(pts):
    if len(pts) < 2:
        return 0.0
    return float(np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1])).sum())


def _trazar_grafo(skel):
    """Convierte un esqueleto booleano en lista de polilíneas [(y, x), ...] entre extremos/cruces."""
    ys, xs = np.where(skel)
    nodos = set(zip(ys.tolist(), xs.tolist()))
    if not nodos:
        return []
    vec = {}
    for y, x in nodos:
        nb = [(y + dy, x + dx) for dy, dx in _VEC8 if (y + dy, x + dx) in nodos]
        # Eliminar diagonales redundantes en escalones de 90° (evita triángulos de 3 píxeles en esquinas).
        limpio = []
        for ny, nx in nb:
            dy, dx = ny - y, nx - x
            if abs(dy) == 1 and abs(dx) == 1:
                if (y + dy, x) in nodos or (y, x + dx) in nodos:
                    continue
            limpio.append((ny, nx))
        vec[(y, x)] = limpio

    visitadas = set()   # aristas no dirigidas ((y1,x1), (y2,x2)) ordenadas
    polilineas = []

    especiales = [p for p, nb in vec.items() if len(nb) != 2]
    for p0 in especiales:
        for p1 in vec[p0]:
            ar = (p0, p1) if p0 < p1 else (p1, p0)
            if ar in visitadas:
                continue
            visitadas.add(ar)
            camino = [p0, p1]
            prev, act = p0, p1
            while len(vec[act]) == 2:
                sig = vec[act][0] if vec[act][1] == prev else vec[act][1]
                ar2 = (act, sig) if act < sig else (sig, act)
                if ar2 in visitadas:
                    break
                visitadas.add(ar2)
                camino.append(sig)
                prev, act = act, sig
            polilineas.append(camino)

    # Lazos cerrados sin nodos especiales
    for p0 in nodos:
        for p1 in vec[p0]:
            ar = (p0, p1) if p0 < p1 else (p1, p0)
            if ar in visitadas:
                continue
            visitadas.add(ar)
            camino = [p0, p1]
            prev, act = p0, p1
            while True:
                cands = [q for q in vec[act] if q != prev]
                if not cands:
                    break
                sig = cands[0]
                ar2 = (act, sig) if act < sig else (sig, act)
                if ar2 in visitadas:
                    if sig == p0:
                        camino.append(sig)
                    break
                visitadas.add(ar2)
                camino.append(sig)
                prev, act = act, sig
            polilineas.append(camino)
    return polilineas


def _tangente_extremo(pts, extremo):
    """Vector unitario saliente en el extremo 0 o -1 de la polilínea `pts` (N, 2)."""
    k = min(len(pts) - 1, 5)
    if extremo == 0:
        v = pts[0] - pts[k]
    else:
        v = pts[-1] - pts[-1 - k]
    n = math.hypot(v[0], v[1])
    return v / max(n, 1e-9)


def _unir_trazos_cercanos(trazos, max_hueco=3.0, cos_min=0.15):
    """Une iterativamente trazos cuyos extremos libres distan < `max_hueco` px (1×) y mantienen dirección compatible."""
    trazos = [ (pts.copy(), w.copy()) for pts, w in trazos if len(pts) >= 2 ]
    while len(trazos) >= 2:
        mejor = None
        for i in range(len(trazos)):
            pi, wi = trazos[i]
            for ei in (0, -1):
                ai = pi[ei]
                ti = _tangente_extremo(pi, ei)   # apunta hacia fuera del trazo i
                for j in range(i + 1, len(trazos)):
                    pj, wj = trazos[j]
                    for ej in (0, -1):
                        aj = pj[ej]
                        d = math.hypot(aj[0] - ai[0], aj[1] - ai[1])
                        if d > max_hueco:
                            continue
                        tj = _tangente_extremo(pj, ej)
                        if d > 0.35:
                            u = (aj - ai) / d
                            # ti debe apuntar hacia aj (ti·u > cos_min) y tj hacia ai (tj·(-u) > cos_min)
                            if (ti @ u) < cos_min or (tj @ (-u)) < cos_min:
                                continue
                        else:
                            # En un cruce compartido (d ≈ 0), unir solo las dos ramas más alineadas (> ~135°).
                            if (ti @ (-tj)) < 0.65:
                                continue
                        score = d - 0.8 * float(ti @ (-tj))
                        if mejor is None or score < mejor[0]:
                            mejor = (score, i, ei, j, ej)
        if mejor is None:
            break
        _, i, ei, j, ej = mejor
        pi, wi = trazos[i]
        pj, wj = trazos[j]
        if ei == 0:
            pi, wi = pi[::-1], wi[::-1]
        if ej == -1:
            pj, wj = pj[::-1], wj[::-1]
        if math.hypot(*(pj[0] - pi[-1])) < 0.25:
            nuevo_p = np.concatenate([pi, pj[1:]], 0)
            nuevo_w = np.concatenate([wi, wj[1:]], 0)
        else:
            nuevo_p = np.concatenate([pi, pj], 0)
            nuevo_w = np.concatenate([wi, wj], 0)
        trazos[i] = (nuevo_p, nuevo_w)
        trazos.pop(j)
    return trazos


def suavizar_curva(pts, w, pasadas=3):
    """Suaviza coordenadas y grosores conservando los extremos."""
    p = pts.astype(float, copy=True)
    g = w.astype(float, copy=True)
    if len(p) >= 3:
        for _ in range(pasadas):
            p[1:-1] = 0.25 * p[:-2] + 0.50 * p[1:-1] + 0.25 * p[2:]
            g[1:-1] = 0.25 * g[:-2] + 0.50 * g[1:-1] + 0.25 * g[2:]
        g[0] = 0.5 * (g[0] + g[1])
        g[-1] = 0.5 * (g[-1] + g[-2])
    return p, g


def extraer_trazos_tinta(mask_tinta_1x, img_lum_1x=None, esc_analisis=2, min_largo=6.0, max_hueco=3.0, min_grosor=0.9, max_grosor=3.4):
    """Extrae de una máscara flotante [0..1] en 1× los trazos limpios `[(pts_xy_1x, grosor_1x), ...]`.

    1. Sobremuestrea la máscara a `esc_analisis` (2×) para separar pliegues cercanos con precisión subpíxel.
    2. Calcula la EDT exacta hasta el borde de la tinta para medir el grosor real a cada paso.
    3. Aplica Zhang-Suen en NumPy, poda espolones cortos en cruces, une cortes < 3 px y elimina trazos < 6 px.
    """
    h1, w1 = mask_tinta_1x.shape
    ha, wa = h1 * esc_analisis, w1 * esc_analisis
    pil_m = Image.fromarray(np.clip(mask_tinta_1x * 255.0, 0, 255).astype(np.uint8)).resize((wa, ha), Image.BILINEAR)
    bin_a = np.asarray(pil_m) >= 115
    bin_a = cerrar_bin(bin_a, 1.0)
    if not bin_a.any():
        return []

    dist_borde = edt_2d(~bin_a)   # distancia en píxeles de escala `esc_analisis` al borde fuera de la tinta
    skel = zhang_suen(bin_a)
    ramas_raw = _trazar_grafo(skel)

    # Contar grado de los extremos para podar pequeños espolones (< 3 px en 1×) pegados a un cruce.
    conteo_ext = {}
    for cam in ramas_raw:
        for p in (cam[0], cam[-1]):
            conteo_ext[p] = conteo_ext.get(p, 0) + 1

    trazos = []
    for cam in ramas_raw:
        arr_yx = np.array(cam, float)
        pts_xy = np.stack([(arr_yx[:, 1] + 0.5) / esc_analisis, (arr_yx[:, 0] + 0.5) / esc_analisis], 1)
        largo = _largo_poli(pts_xy)
        es_espolon = (
            largo < 3.2
            and ((conteo_ext.get(cam[0], 0) >= 3 and conteo_ext.get(cam[-1], 0) == 1)
                 or (conteo_ext.get(cam[-1], 0) >= 3 and conteo_ext.get(cam[0], 0) == 1))
        )
        if es_espolon or largo < 1.5:
            continue
        yi = np.clip(arr_yx[:, 0].astype(int), 0, ha - 1)
        xi = np.clip(arr_yx[:, 1].astype(int), 0, wa - 1)
        # Grosor medido = 2 * radio de distancia al borde de la máscara, acotado a rango de pliegue limpio.
        gros = np.clip((2.0 * dist_borde[yi, xi] - 0.35) / esc_analisis, min_grosor, max_grosor)
        trazos.append((pts_xy, gros))

    trazos = _unir_trazos_cercanos(trazos, max_hueco=max_hueco)
    limpios = []
    for pts, gros in trazos:
        if _largo_poli(pts) < min_largo:
            continue
        ps, gs = suavizar_curva(pts, gros, pasadas=3)
        limpios.append((ps, gs))
    return limpios


def dibujar_trazos_4x(trazos, w1, h1, esc=4, punta_px=6.5):
    """Dibuja `[(pts_xy_1x, grosor_1x), ...]` en pycairo a `esc`× con grosor variable y acabado en punta."""
    W, H = int(round(w1 * esc)), int(round(h1 * esc))
    surf = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    ctx.set_source_rgba(0, 0, 0, 0)
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.set_source_rgba(1, 1, 1, 1)

    for pts, gros in trazos:
        pts = np.asarray(pts, float)
        if np.ndim(gros) == 0:
            gros = np.full(len(pts), float(gros))
        else:
            gros = np.asarray(gros, float)
        if len(pts) < 2:
            continue

        # Remuestrear cada ~0.30 px (1×) para que la cinta afinada salga perfectamente curva a 4×.
        ds = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
        s = np.concatenate([[0.0], np.cumsum(ds)])
        L = float(s[-1])
        if L < 0.5:
            continue
        m = max(12, int(math.ceil(L / 0.30)))
        u = np.linspace(0.0, L, m)
        px = np.interp(u, s, pts[:, 0]) * esc
        py = np.interp(u, s, pts[:, 1]) * esc
        gw = np.interp(u, s, gros) * esc

        # Acabado en punta suave en ambos extremos.
        lp = min(punta_px, 0.38 * L)
        if lp > 1e-4:
            t0 = np.clip(u / lp, 0.0, 1.0)
            t1 = np.clip((L - u) / lp, 0.0, 1.0)
            afin = (np.sin(0.5 * math.pi * np.minimum(t0, t1)) ** 0.68)
            afin = np.maximum(afin, 0.06)
            gw = gw * afin

        P = np.stack([px, py], 1)
        d = np.gradient(P, axis=0)
        dn = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        t_vec = d / dn
        n_vec = np.stack([-t_vec[:, 1], t_vec[:, 0]], 1)
        izq = P + n_vec * (0.5 * gw[:, None])
        der = P - n_vec * (0.5 * gw[:, None])
        punta_ini = P[0] - t_vec[0] * max(0.35 * esc, 0.35 * gw[0])
        punta_fin = P[-1] + t_vec[-1] * max(0.35 * esc, 0.35 * gw[-1])

        ctx.new_path()
        ctx.move_to(float(punta_ini[0]), float(punta_ini[1]))
        for x, y in izq:
            ctx.line_to(float(x), float(y))
        ctx.line_to(float(punta_fin[0]), float(punta_fin[1]))
        for x, y in der[::-1]:
            ctx.line_to(float(x), float(y))
        ctx.close_path()
        ctx.fill()

    stride = surf.get_stride()
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(H, stride)[:, :W]
    return buf.astype(float) / 255.0


def forma_limpia_4x(campo_1x, lum_1x, esc=4, corte=0.5, banda_dura=0.07, banda_suave=0.34):
    """Convierte una máscara continua [0..1] (sombra o brillo) a 4× con borde cel limpio donde el dibujo corta duro
    y degradado suave solo donde el dibujo tiene degradado gradual.
    """
    h1, w1 = campo_1x.shape
    H, W = h1 * esc, w1 * esc
    if float(campo_1x.max()) < 0.05:
        return np.zeros((H, W), float)

    # Suavizar grano de lienzo en 1× para que las formas salgan cerradas y sin motas de textura.
    c_suave = blur_np(campo_1x, 1.15)
    c4 = np.asarray(
        Image.fromarray(np.clip(c_suave * 255.0, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC),
        float,
    ) / 255.0

    lum_base = blur_np(lum_1x, 1.8)
    gy, gx = np.gradient(lum_base)
    grad_ancho = blur_np(np.hypot(gx, gy), 2.4)
    dureza1 = np.clip((grad_ancho - 1.8) / 4.0, 0.0, 1.0)
    dureza4 = np.asarray(
        Image.fromarray(np.clip(dureza1 * 255.0, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
        float,
    ) / 255.0

    # SDF en el recorte activo a 2× con apertura/cierre para formas cerradas y limpias en <0.3 s.
    H2, W2 = h1 * 2, w1 * 2
    c2 = np.asarray(
        Image.fromarray(np.clip(c_suave * 255.0, 0, 255).astype(np.uint8)).resize((W2, H2), Image.BICUBIC),
        float,
    ) / 255.0
    bin2 = abrir_bin(cerrar_bin(c2 >= corte, 2.0), 1.5)
    if not bin2.any():
        return np.zeros((H, W), float)
    ys, xs = np.where(bin2)
    mrg = 24
    y0, y1 = max(0, int(ys.min()) - mrg), min(H2, int(ys.max()) + mrg + 1)
    x0, x1 = max(0, int(xs.min()) - mrg), min(W2, int(xs.max()) + mrg + 1)
    sub = bin2[y0:y1, x0:x1]
    sdf2 = np.full((H2, W2), -16.0, float)
    sdf2[y0:y1, x0:x1] = np.clip(edt_2d(~sub) - edt_2d(sub), -16.0, 16.0)

    sdf4 = (np.asarray(
        Image.fromarray(np.clip((sdf2 + 16.0) / 32.0 * 255.0, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC),
        float,
    ) / 255.0 * 32.0 - 16.0) * (esc / 2.0)
    cel4 = np.clip(0.5 + sdf4 / max(1.6 * esc * banda_dura * 4.0, 0.9), 0.0, 1.0)
    cel4 = cel4 * cel4 * (3.0 - 2.0 * cel4)

    grad4 = np.clip(0.5 + (c4 - corte) / max(2.0 * banda_suave, 1e-4), 0.0, 1.0)
    grad4 = grad4 * grad4 * (3.0 - 2.0 * grad4)
    return dureza4 * cel4 + (1.0 - dureza4) * grad4
