"""Mide el acabado pintado directamente sobre el render EEVEE frente al dibujo de referencia (`referencia/jesus_cuerpo.jpg`).

Compara el render 3D real contra el dibujo (nunca una lámina contra su propio calco):
- Distancia de la tinta del render a la tinta/hendidura del dibujo en `tunica`, `manto` y `puno` (mediana ≤ 2 px, P90 ≤ 5 px).
- Luminancia media por zona en `pecho`, `manga`, `falda`, `manto` y `puno` (±8 frente al dibujo).
- Existencia y efecto real en el render de los controles `tinta`, `sombra_pintada` y `brillo_pintado` del hueso `raiz`.
- Tiempo de render por imagen frente a un archivo base opcional (`--comparar-tiempo Jesus_anime_v5.blend`, aviso si > 1,5×).

Uso:
    blender -b --factory-startup -P medidas/medir_pintado.py -- Jesus_anime_v7.blend [--comparar-tiempo Jesus_anime_v5.blend] [--solo-informe]
"""
import math, os, sys, tempfile, time
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
sys.path[:0] = [ANIME, AQUI]

import bpy
import numpy as np
import jesus as J, ropa, tema_anime as T, comparar_cuerpo as CU

W1, H1 = 864, 1152
PESOS_LUM = np.array([0.299, 0.587, 0.114])


class N:
    """Utilidades morfológicas, filtro gaussiano separable y EDT 2D exacta en NumPy puro (sin PIL ni cairo)."""

    @staticmethod
    def blur_np(a, radio):
        a = np.asarray(a, float)
        if radio <= 0.05:
            return a.copy()
        r = max(1, int(math.ceil(radio * 3.0)))
        x = np.arange(-r, r + 1, dtype=float)
        k = np.exp(-0.5 * (x / float(radio)) ** 2)
        k /= k.sum()
        p0 = np.pad(a, ((0, 0), (r, r)), mode="edge")
        h = sum(k[i] * p0[:, i:i + a.shape[1]] for i in range(len(k)))
        p1 = np.pad(h, ((r, r), (0, 0)), mode="edge")
        return sum(k[i] * p1[i:i + a.shape[0], :] for i in range(len(k)))

    @staticmethod
    def dilatar(mask, r):
        if r <= 0:
            return np.asarray(mask, bool).copy()
        ri = int(math.ceil(r))
        H, W = mask.shape
        pad = np.pad(np.asarray(mask, bool), ri, constant_values=False)
        out = np.zeros((H, W), bool)
        r2 = r * r + 1e-6
        for dy in range(-ri, ri + 1):
            for dx in range(-ri, ri + 1):
                if dx * dx + dy * dy <= r2:
                    out |= pad[ri + dy:ri + dy + H, ri + dx:ri + dx + W]
        return out

    @staticmethod
    def erosionar(mask, r):
        if r <= 0:
            return np.asarray(mask, bool).copy()
        ri = int(math.ceil(r))
        H, W = mask.shape
        pad = np.pad(np.asarray(mask, bool), ri, constant_values=False)
        out = np.ones((H, W), bool)
        r2 = r * r + 1e-6
        for dy in range(-ri, ri + 1):
            for dx in range(-ri, ri + 1):
                if dx * dx + dy * dy <= r2:
                    out &= pad[ri + dy:ri + dy + H, ri + dx:ri + dx + W]
        return out

    @staticmethod
    def _edt_1d_filas(f):
        M, N_ = f.shape
        f = np.minimum(f, 1e8)
        v = np.zeros((M, N_), np.int32)
        z = np.full((M, N_ + 2), 1e15, np.float64)
        z[:, 0] = -1e15
        k = np.zeros(M, np.int32)
        rows = np.arange(M)
        for q in range(1, N_):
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
        out = np.empty((M, N_), np.float64)
        kk = np.zeros(M, np.int32)
        for q in range(N_):
            while True:
                avan = (kk < k) & (z[rows, kk + 1] < q)
                if not avan.any():
                    break
                kk[avan] += 1
            vk = v[rows, kk]
            out[:, q] = (q - vk) ** 2 + f[rows, vk]
        return out

    @classmethod
    def edt_2d(cls, semillas):
        sem = np.asarray(semillas, bool)
        if not sem.any():
            return np.full(sem.shape, 1e4, float)
        f = np.where(sem, 0.0, 1e8)
        d_col = cls._edt_1d_filas(f.T).T
        return np.sqrt(np.maximum(cls._edt_1d_filas(d_col), 0.0))


def _leer_imagen_blender(ruta):
    """Carga un PNG o JPG desde Blender y devuelve un array float sRGB (H, W, 4) en rango 0..255, de arriba abajo."""
    im = bpy.data.images.load(ruta, check_existing=False)
    w, h = im.size
    buf = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(buf)
    bpy.data.images.remove(im)
    return np.clip(buf.reshape(h, w, 4)[::-1].astype(float) * 255.0, 0.0, 255.0)


def _render_cuerpo_y_mascaras(ruta_blend, carpeta_tmp, muestras=32):
    """Abre `ruta_blend`, renderiza el frente 1× en «Con el manto» y un pase ID limpio por pieza/cara exterior."""
    bpy.ops.wm.open_mainfile(filepath=ruta_blend)
    r = bpy.data.objects["Esqueleto de Jesús"]
    J.poner(r, ropa.POSE)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    T.render(sc, W1, H1, muestras)
    sc.render.film_transparent = True
    CU.camara(0, 0, W1, H1, 1)

    p_ren = os.path.join(carpeta_tmp, "ren.png")
    sc.render.filepath = p_ren
    bpy.ops.render.render(write_still=True)
    ren = _leer_imagen_blender(p_ren)

    # Comprobar controles del hueso raiz antes de alterar materiales para el pase ID:
    rb = r.pose.bones["raiz"]
    controles = {}
    tiene_todos = all(k in rb for k in ("tinta", "sombra_pintada", "brillo_pintado"))
    if tiene_todos:
        T.render(sc, W1 // 2, H1 // 2, 4)
        CU.camara(0, 0, W1, H1, 0.5)
        vals_orig = {k: float(rb[k]) for k in ("tinta", "sombra_pintada", "brillo_pintado")}
        for k in ("tinta", "sombra_pintada", "brillo_pintado"):
            rb[k] = 1.0
        r.update_tag(); bpy.context.view_layer.update()
        p_c1 = os.path.join(carpeta_tmp, "c_uno.png")
        sc.render.filepath = p_c1
        bpy.ops.render.render(write_still=True)
        base_c = _leer_imagen_blender(p_c1)[..., :3]
        for k in ("tinta", "sombra_pintada", "brillo_pintado"):
            rb[k] = 0.0
            r.update_tag(); bpy.context.view_layer.update()
            p_c0 = os.path.join(carpeta_tmp, f"c_{k}.png")
            sc.render.filepath = p_c0
            bpy.ops.render.render(write_still=True)
            dif = np.abs(_leer_imagen_blender(p_c0)[..., :3] - base_c).max(axis=2)
            controles[k] = dict(valor=vals_orig[k], pixeles_cambian=int((dif > 1.5).sum()), max_dif=float(dif.max()))
            rb[k] = 1.0
        for k, v in vals_orig.items():
            rb[k] = v
        r.update_tag(); bpy.context.view_layer.update()

    # Pase ID a 1 muestra sin filtro, separando el revés del manto para no contar su contorno interior como pliegue:
    T.render(sc, W1, H1, 1)
    sc.render.film_transparent = True
    sc.render.filter_size = 0.01
    CU.camara(0, 0, W1, H1, 1)
    for n in ("Tinta de la túnica", "Tinta del manto", "Tinta del cuello"):
        if n in bpy.data.objects:
            bpy.data.objects[n].hide_render = True
    for o in bpy.data.objects:
        if o.type == "MESH":
            for m in o.modifiers:
                if m.name == "Línea":
                    m.show_render = False

    def mat_id(nom, col):
        m = bpy.data.materials.new(nom)
        m.node_tree.nodes.clear()
        e = m.node_tree.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = col
        ou = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(e.outputs[0], ou.inputs[0])
        return m

    m_tun = mat_id("ID_tun", (1.0, 0.0, 0.0, 1.0))
    m_man = mat_id("ID_man", (0.0, 1.0, 0.0, 1.0))
    m_rev = mat_id("ID_rev", (0.0, 0.0, 1.0, 1.0))
    m_pie = mat_id("ID_pie", (1.0, 1.0, 0.0, 1.0))
    m_otr = mat_id("ID_otr", (1.0, 0.0, 1.0, 1.0))

    for o in bpy.data.objects:
        if o.type != "MESH" or not o.visible_camera:
            continue
        if o.name == "Túnica":
            o.data.materials.clear(); o.data.materials.append(m_tun)
        elif o.name == "Manto":
            # Respetar slot 0 (Lana exterior) vs slot 1 (Revés de la lana)
            n_slots = max(len(o.data.materials), 2)
            o.data.materials.clear()
            o.data.materials.append(m_man)
            for _ in range(n_slots - 1):
                o.data.materials.append(m_rev)
        elif o.name == "Cuerpo":
            o.data.materials.clear(); o.data.materials.append(m_pie)
        else:
            o.data.materials.clear(); o.data.materials.append(m_otr)

    p_id = os.path.join(carpeta_tmp, "id.png")
    sc.render.filepath = p_id
    bpy.ops.render.render(write_still=True)
    # Leer el pase ID en lineal directo (0 ó 1 exactos):
    im_id = bpy.data.images.load(p_id, check_existing=False)
    buf = np.empty(W1 * H1 * 4, np.float32)
    im_id.pixels.foreach_get(buf)
    bpy.data.images.remove(im_id)
    idm = buf.reshape(H1, W1, 4)[::-1]
    return ren, idm, controles


def _medir_tiempo_render(ruta_blend, carpeta_tmp, repeticiones=3):
    """Mide el tiempo medio por render 1× (32 muestras) tras 1 pasada de calentamiento de shaders."""
    bpy.ops.wm.open_mainfile(filepath=ruta_blend)
    r = bpy.data.objects["Esqueleto de Jesús"]
    J.poner(r, ropa.POSE)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    T.render(sc, W1, H1, 32)
    sc.render.film_transparent = True
    CU.camara(0, 0, W1, H1, 1)
    sc.render.filepath = os.path.join(carpeta_tmp, "bench.png")
    bpy.ops.render.render(write_still=True)  # calentamiento
    t0 = time.perf_counter()
    for _ in range(repeticiones):
        bpy.ops.render.render(write_still=True)
    return (time.perf_counter() - t0) / repeticiones


def evaluar(ruta_blend, ruta_tiempo_base=None, solo_informe=False):
    mal = []
    def di(n, ok, d=""):
        etiqueta = "INFO" if solo_informe else ("BIEN" if ok else "MAL ")
        print(f"{etiqueta} {n} ({d})")
        if not ok and not solo_informe:
            mal.append(n)

    ref = _leer_imagen_blender(os.path.join(ANIME, "referencia", "jesus_cuerpo.jpg"))[..., :3]
    lum_ref = ref @ PESOS_LUM

    with tempfile.TemporaryDirectory() as tmp:
        ren, idm, controles = _render_cuerpo_y_mascaras(ruta_blend, tmp)
        alpha = ren[..., 3] > 220.0
        lum_ren = ren[..., :3] @ PESOS_LUM

        tun_id = (idm[..., 0] > 0.7) & (idm[..., 1] < 0.3) & (idm[..., 2] < 0.3) & (idm[..., 3] > 0.5) & alpha
        man_id = (idm[..., 1] > 0.7) & (idm[..., 0] < 0.3) & (idm[..., 2] < 0.3) & (idm[..., 3] > 0.5) & alpha
        rev_id = (idm[..., 2] > 0.7) & (idm[..., 0] < 0.3) & (idm[..., 1] < 0.3) & (idm[..., 3] > 0.5) & alpha
        pie_id = (idm[..., 0] > 0.7) & (idm[..., 1] > 0.7) & (idm[..., 2] < 0.3) & (idm[..., 3] > 0.5) & alpha
        otr_id = (idm[..., 0] > 0.7) & (idm[..., 2] > 0.7) & (idm[..., 1] < 0.3) & (idm[..., 3] > 0.5) & alpha

        # Dominios interiores limpios (erosionados de la silueta y de solapes con otras piezas para medir solo pliegues internos):
        # En la túnica también excluimos 14 px bajo el borde inferior del manto (sombra arrojada 3D dura del manto sobre la falda).
        bajo_manto = N.dilatar(man_id & (np.arange(H1)[:, None] > 540), 14.0)
        tun_int = N.erosionar(tun_id, 7.0) & (~N.dilatar(man_id | rev_id | pie_id | otr_id, 7.0)) & (~bajo_manto)
        tun_int[:315, :] = False  # excluir borde del escote (silueta contra cuello)
        man_int = N.erosionar(man_id, 7.0) & (~N.dilatar(tun_id | rev_id | pie_id | otr_id, 7.0))
        puno_box = np.zeros_like(alpha); puno_box[428:500, 416:518] = True
        puno_int = N.erosionar(pie_id & puno_box, 3.5) & (~N.dilatar(tun_id | man_id | otr_id, 3.5))

        # 1. Tinta del render frente a hendiduras/tinta del dibujo (detector local de surco oscuro sobre cada dominio):
        c_ref3 = N.blur_np(lum_ref, 3.2) - N.blur_np(lum_ref, 0.35)
        c_ref6 = N.blur_np(lum_ref, 6.0) - N.blur_np(lum_ref, 0.35)
        c_ref_m = np.maximum(c_ref3, 0.75 * c_ref6)

        c_ren3 = N.blur_np(lum_ren, 3.0) - lum_ren

        espec_tinta = (
            ("tunica", tun_int, (c_ref_m > 5.5) & (lum_ref < 195.0), (c_ren3 > 14.0) & (lum_ren < 165.0), 300),
            ("manto",  man_int, (c_ref_m > 5.5) & (lum_ref < 112.0), (c_ren3 > 12.0) & (lum_ren < 76.0),  400),
            ("puno",   puno_int, ((N.blur_np(lum_ref, 2.6) - lum_ref) > 4.5) & (lum_ref < 168.0),
                                 ((N.blur_np(lum_ren, 2.4) - lum_ren) > 15.0) & (lum_ren < 124.0), 40),
        )
        for nom, dom, m_dib, m_ren, min_px in espec_tinta:
            dt = dom & m_dib
            rt = dom & m_ren
            n_rt = int(rt.sum())
            if n_rt < min_px or not dt.any():
                di(f"tinta render vs dibujo: {nom}", False, f"trazos insuficientes en render: {n_rt} px (mín. {min_px})")
            else:
                dist = N.edt_2d(dt)[rt]
                med = float(np.median(dist))
                p90 = float(np.percentile(dist, 90))
                di(f"tinta render vs dibujo: {nom}", med <= 2.0 and p90 <= 5.0,
                   f"mediana {med:.2f} px (≤2), P90 {p90:.2f} px (≤5), n={n_rt} px")

        # 2. Luminancia media por zona frente al dibujo (±8):
        zonas = (
            ("pecho", (335, 315, 435, 445), tun_id),
            ("manga", (255, 315, 330, 545), tun_id),
            ("falda", (315, 680, 455, 960), tun_id),
            ("manto", (310, 255, 605, 740), man_id),
            ("puno",  (418, 430, 516, 498), pie_id),
        )
        for nom, (x0, y0, x1, y1), mk in zonas:
            z = np.zeros_like(alpha); z[y0:y1, x0:x1] = True; z &= N.erosionar(mk, 2.0)
            mr = float(lum_ref[z].mean())
            mn = float(lum_ren[z].mean())
            dif = mn - mr
            di(f"luminancia zona {nom}", abs(dif) <= 8.0, f"dibujo {mr:.1f}, render {mn:.1f}, dif {dif:+.2f} (±8)")

        # 3. Controles del hueso raiz:
        if not controles:
            di("controles en hueso raiz", False, "faltan propiedades tinta / sombra_pintada / brillo_pintado")
        else:
            for k in ("tinta", "sombra_pintada", "brillo_pintado"):
                info = controles[k]
                ok = (0.0 <= info["valor"] <= 1.0) and (info["valor"] > 0.0) and (info["pixeles_cambian"] > 50)
                di(f"control raiz.{k}", ok, f"valor={info['valor']:.2f}, cambian {info['pixeles_cambian']} px (máx Δ={info['max_dif']:.1f})")

        # 4. Tiempo de render frente a base (si se pide):
        if ruta_tiempo_base:
            t_base = _medir_tiempo_render(os.path.abspath(ruta_tiempo_base), tmp)
            t_nuevo = _medir_tiempo_render(os.path.abspath(ruta_blend), tmp)
            ratio = t_nuevo / max(t_base, 1e-6)
            aviso = " — AVISO: supera 1,5×" if ratio > 1.5 else ""
            print(f"TIEMPO render: base {t_base:.3f} s/img | actual {t_nuevo:.3f} s/img | razón {ratio:.2f}×{aviso}")

    print("RESULTADO pintado", "todo bien" if not mal else f"{len(mal)} fallos: {mal}")
    return len(mal) == 0


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not A:
        raise SystemExit("Uso: blender -b --factory-startup -P medidas/medir_pintado.py -- <archivo.blend> [--comparar-tiempo <base.blend>] [--solo-informe]")
    ruta = os.path.abspath(A[0])
    t_base = A[A.index("--comparar-tiempo") + 1] if "--comparar-tiempo" in A else None
    informe = "--solo-informe" in A
    ok = evaluar(ruta, t_base, solo_informe=informe)
    if not ok and not informe:
        sys.exit(1)
