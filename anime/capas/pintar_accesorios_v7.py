"""Etapa 8 (v7): Láminas a 2× (`1728 × 2304`) de `cuerda_*`, `correas_*` y `suela_*` en las 4 vistas.

- `cuerda_*`: refuerza la sombra entre los 3 cabos torcidos (sin dibujar otro trenzado encima del geométrico),
  añade brillo en los lomos y traza en pycairo las hebras completas de las dos borlas de nudo a punta.
- `correas_*`: extrae de la malla posada los bucles 3D reales de borde de `Correas.L` y `Correas.R`, los mete 2,1 mm
  hacia dentro sobre el plano de cada tira y dibuja en pycairo un pespunte/reborde vectorial nítido (sin dientes de
  atributos por vértice), más sombra limpia en los cruces y brillo central suave.
- `suela_*`: traza una línea continua a lo largo del canto lateral de ambas suelas (`Suela.L` y `Suela.R`).

Uso:
    python3 capas/pintar_accesorios_v7.py --carpeta construido/laminas_v7 --campos construido/aux_pintado_v7/campos
"""
import argparse, math, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path:
    sys.path.insert(0, ANIME)

import cairo
import numpy as np
from PIL import Image
from pintado import laminas as L, entintado as N
from capas.mejorar_ropa_frente import cinta_pliegue_4x


def _leer_campo_2x(ruta):
    im = Image.open(ruta)
    a = np.asarray(im, np.float32)
    a /= 65535.0 if a.max() > 255.0 else 255.0
    al = a[..., 3:4]
    neutro = np.array([1.0, 0.5, 0.0], np.float32)
    rgb = np.where(al > 0.08, np.clip(a[..., :3] / np.maximum(al, 1e-4), 0.0, 1.0), neutro)
    return np.concatenate([rgb, al], -1)


def _extraer_costuras_correas_3d(blend_path, cache_npz):
    """Extrae de `Correas.L` y `Correas.R` polilíneas 3D suaves metidas 2,1 mm desde cada orilla hacia el interior de
    la tira, con su normal exterior, para dibujar pespuntes vectoriales limpios en pycairo.
    """
    t_ref = max(os.path.getmtime(blend_path), os.path.getmtime(__file__))
    if os.path.exists(cache_npz) and os.path.getmtime(cache_npz) >= t_ref:
        return dict(np.load(cache_npz, allow_pickle=False))

    bl = os.environ.get("BLENDER") or (os.path.expanduser("~/.local/opt/blender/blender") if os.path.exists(os.path.expanduser("~/.local/opt/blender/blender")) else "blender")
    cod = f"""
import sys, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import jesus as J, ropa
from pintado import laminas as L

r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, ropa.POSE)
bpy.context.view_layer.update()

curvas_c, curvas_n = [], []
for nom in ('Correas.L', 'Correas.R'):
    ob = bpy.data.objects[nom]
    P, F = L.puntos_exterior_posados(ob, 'cuerpo')
    Nn = ropa.normales(P, F)
    bvh = BVHTree.FromPolygons([Vector(p) for p in P], F)
    ab = ropa.aristas_borde(F)
    # Orientación de aristas de borde según el bucle de la cara exterior:
    dir_arista = {{}}
    set_ab = set(ab)
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b))
            if k in set_ab:
                dir_arista[a] = b
    vis = set()
    for a0 in list(dir_arista.keys()):
        if a0 in vis: continue
        loop = []
        cur = a0
        while cur is not None and cur not in vis:
            vis.add(cur); loop.append(cur)
            cur = dir_arista.get(cur)
        if len(loop) < 10: continue
        C = P[loop].copy()
        Nl = Nn[loop].copy()
        for _ in range(3):
            C[1:-1] = 0.25 * C[:-2] + 0.5 * C[1:-1] + 0.25 * C[2:]
            Nl[1:-1] = 0.25 * Nl[:-2] + 0.5 * Nl[1:-1] + 0.25 * Nl[2:]
        Nl /= np.maximum(np.linalg.norm(Nl, axis=1, keepdims=True), 1e-8)
        tang = np.gradient(C, axis=0)
        tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)
        # Hacia dentro de la cara exterior: N × tangente
        adentro = np.cross(Nl, tang)
        adentro /= np.maximum(np.linalg.norm(adentro, axis=1, keepdims=True), 1e-8)
        # Comprobar signo: el punto desplazado 2.0 mm debe caer cerca de la malla (< 1.2 mm)
        cand_mas = C + adentro * 0.0021
        cand_men = C - adentro * 0.0021
        d_mas = np.mean([bvh.find_nearest(Vector(p))[3] or 1.0 for p in cand_mas[::3]])
        d_men = np.mean([bvh.find_nearest(Vector(p))[3] or 1.0 for p in cand_men[::3]])
        cand = cand_mas if d_mas <= d_men else cand_men
        snap_c, snap_n = [], []
        for p in cand:
            q, nq, _, dist = bvh.find_nearest(Vector(p), 0.004)
            if q is not None and dist < 0.0018:
                snap_c.append(np.array(q)); snap_n.append(np.array(nq))
        if len(snap_c) >= 10:
            curvas_c.append(np.array(snap_c, np.float32))
            curvas_n.append(np.array(snap_n, np.float32))

out = dict(n=np.array(len(curvas_c), np.int32))
for i, (cc, nn_) in enumerate(zip(curvas_c, curvas_n)):
    out[f'c_{{i}}'] = cc
    out[f'n_{{i}}'] = nn_
np.savez_compressed({cache_npz!r}, **out)
"""
    os.makedirs(os.path.dirname(cache_npz), exist_ok=True)
    subprocess.run([bl, "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", cod],
                   check=True, stdout=subprocess.DEVNULL)
    return dict(np.load(cache_npz, allow_pickle=False))


def _dibujar_pespuntes_pycairo_2x(tramos_1x, w1, h1, esc=2):
    """Dibuja en pycairo a 2× una línea fina punteada de costura de cuero, limpia y sin dientes."""
    W, H = int(w1 * esc), int(h1 * esc)
    surf = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(0.68 * esc)
    ctx.set_dash([1.6 * esc, 1.15 * esc])
    ctx.set_source_rgba(0, 0, 0, 0.72)
    for seg in tramos_1x:
        if len(seg) < 3:
            continue
        ctx.move_to(float(seg[0, 0] * esc), float(seg[0, 1] * esc))
        for p in seg[1:]:
            ctx.line_to(float(p[0] * esc), float(p[1] * esc))
        ctx.stroke()
    stride = surf.get_stride()
    return np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(H, stride)[:, :W].astype(np.float32) / 255.0


# Hebras completas de las dos borlas del cíngulo en coordenadas 1× del modelo v5 (de la garganta del nudo hasta las puntas):
HEBRAS_BORLAS_FRENTE = [
    # Borla izquierda (x ≈ 329..349, nudo en y ≈ 614..623, flecos hasta y ≈ 657)
    ([(336.0, 621.0), (333.2, 637.0), (330.8, 654.5)], 0.90),
    ([(338.0, 621.5), (336.2, 638.5), (334.8, 656.5)], 0.95),
    ([(340.0, 621.8), (339.5, 639.0), (339.0, 657.0)], 0.95),
    ([(342.0, 621.5), (342.8, 638.5), (343.5, 656.0)], 0.90),
    ([(344.0, 621.0), (345.8, 637.0), (347.5, 653.5)], 0.85),
    # Borla derecha (x ≈ 353..376, nudo en y ≈ 633..642, flecos hasta y ≈ 678)
    ([(360.0, 640.0), (357.2, 657.0), (355.0, 675.0)], 0.90),
    ([(362.2, 640.5), (360.6, 658.5), (359.2, 677.0)], 0.95),
    ([(364.5, 640.8), (364.2, 659.0), (364.0, 678.0)], 0.95),
    ([(366.8, 640.5), (367.8, 658.5), (368.8, 677.0)], 0.92),
    ([(369.0, 640.0), (371.2, 657.0), (373.2, 674.5)], 0.85),
]

SOMBRAS_BORLAS_FRENTE = [
    # Garganta estrangulada justo bajo la cabeza de cada borla
    ([(332, 622), (340, 623), (347, 622)], 0.0, 4.8, 0.90, "huso"),
    ([(356, 641), (365, 642), (373, 641)], 0.0, 5.0, 0.90, "huso"),
]

HEBRAS_BORLAS_IZQUIERDA = [
    ([(593.5, 616.0), (592.0, 633.0), (591.0, 651.0)], 0.85),
    ([(596.5, 616.5), (596.8, 634.0), (597.2, 652.5)], 0.92),
    ([(599.5, 616.0), (600.8, 633.5), (602.0, 651.0)], 0.85),
    ([(603.5, 632.0), (602.8, 650.0), (602.2, 669.0)], 0.88),
    ([(606.8, 632.5), (607.2, 651.0), (607.8, 670.0)], 0.92),
    ([(610.0, 632.0), (611.2, 650.5), (612.5, 668.5)], 0.85),
]


def generar_accesorios_v7(carpeta_salida, carpeta_campos, blend_path):
    os.makedirs(carpeta_salida, exist_ok=True)
    W1, H1 = L.ANCHO_CUERPO, L.ALTO_CUERPO
    esc = 2
    W2, H2 = W1 * esc, H1 * esc

    cache_cor = os.path.join(os.path.dirname(carpeta_campos), "costuras_correas_v7.npz")
    DC = _extraer_costuras_correas_3d(blend_path, cache_cor)
    n_cor = int(DC["n"])

    for vista in L.VISTAS_CUERPO:
        # ---- 1. CUERDA (`cuerda_<vista>.png`) ----
        cc = _leer_campo_2x(os.path.join(carpeta_campos, f"cuerda_{vista}.png"))
        ao, curv, dom = cc[..., 0], cc[..., 1], cc[..., 3] > 0.5
        dom_1x = dom.reshape(H1, esc, W1, esc).mean(axis=(1, 3)) > 0.35
        int_2x = N.erosionar(dom, 1.0).astype(np.float32)

        g_cue = (np.clip((0.82 - ao) / 0.26, 0.0, 1.0) * 0.78 + np.clip((curv - 0.55) / 0.15, 0.0, 1.0) * 0.48) * (cc[..., 3] > 0.2).astype(np.float32)
        r_cue = np.zeros((H2, W2), np.float32)
        if vista == "frente":
            r_cue = N.dibujar_trazos_4x(HEBRAS_BORLAS_FRENTE, W1, H1, esc=esc, punta_px=3.5).astype(np.float32) * int_2x
            g_cue = np.maximum(g_cue, cinta_pliegue_4x(SOMBRAS_BORLAS_FRENTE, W1, H1, esc=esc) * (cc[..., 3] > 0.2))
        elif vista == "izquierda":
            r_cue = N.dibujar_trazos_4x(HEBRAS_BORLAS_IZQUIERDA, W1, H1, esc=esc, punta_px=3.5).astype(np.float32) * int_2x
        g_cue = np.clip(g_cue, 0.0, 1.0)
        b_cue = np.clip((0.44 - curv) / 0.14, 0.0, 1.0) * np.clip((ao - 0.87) / 0.10, 0.0, 1.0) * 0.82
        b_cue *= np.clip(1.0 - 1.2 * g_cue, 0.0, 1.0)

        a_cue = np.asarray(Image.fromarray((N.blur_np(N.dilatar(dom_1x, 4.0).astype(float), 0.7) * 255).astype(np.uint8)).resize((W2, H2), Image.BILINEAR), np.float32) / 255.0
        Image.fromarray(np.clip(np.round(np.stack([r_cue, g_cue, b_cue, a_cue], -1) * 255.0), 0, 255).astype(np.uint8), "RGBA").save(
            os.path.join(carpeta_salida, f"cuerda_{vista}.png")
        )

        # ---- 2. CORREAS (`correas_<vista>.png`): pespunte vectorial limpio en pycairo ----
        co = _leer_campo_2x(os.path.join(carpeta_campos, f"correas_{vista}.png"))
        ao, curv, borde_attr, dom = co[..., 0], co[..., 1], co[..., 2], co[..., 3] > 0.5
        dom_1x = dom.reshape(H1, esc, W1, esc).mean(axis=(1, 3)) > 0.35
        int_2x = N.erosionar(dom, 1.5).astype(np.float32)

        tramos_costura = []
        for idx in range(n_cor):
            C = DC[f"c_{idx}"]
            Nn = DC[f"n_{idx}"]
            dv = L.direccion_vista(C, vista)
            vis = (Nn * dv).sum(1) > 0.18
            xy = L.proyectar(C, vista)
            ini = None
            for k, ok in enumerate(vis):
                if ok and ini is None:
                    ini = k
                elif not ok and ini is not None:
                    if k - ini >= 4:
                        tramos_costura.append(xy[ini:k])
                    ini = None
            if ini is not None and len(C) - ini >= 4:
                tramos_costura.append(xy[ini:])

        r_cor = _dibujar_pespuntes_pycairo_2x(tramos_costura, W1, H1, esc=esc) * int_2x
        g_cor = np.clip((0.85 - ao) / 0.25, 0.0, 1.0) * 0.78 * (co[..., 3] > 0.2).astype(np.float32)
        b_cor = np.clip((0.10 - borde_attr) / 0.10, 0.0, 1.0) * np.clip((ao - 0.90) / 0.08, 0.0, 1.0) * 0.50
        b_cor *= np.clip(1.0 - 1.2 * g_cor, 0.0, 1.0)

        a_cor = np.asarray(Image.fromarray((N.blur_np(N.dilatar(dom_1x, 4.0).astype(float), 0.7) * 255).astype(np.uint8)).resize((W2, H2), Image.BILINEAR), np.float32) / 255.0
        Image.fromarray(np.clip(np.round(np.stack([r_cor, g_cor, b_cor, a_cor], -1) * 255.0), 0, 255).astype(np.uint8), "RGBA").save(
            os.path.join(carpeta_salida, f"correas_{vista}.png")
        )

        # ---- 3. SUELA (`suela_<vista>.png`) ----
        su = _leer_campo_2x(os.path.join(carpeta_campos, f"suela_{vista}.png"))
        ao, curv, z_norm, dom = su[..., 0], su[..., 1], su[..., 2], su[..., 3] > 0.5
        dom_1x = dom.reshape(H1, esc, W1, esc).mean(axis=(1, 3)) > 0.35
        int_2x = N.erosionar(dom, 1.0).astype(np.float32)

        en_canto = (z_norm > 0.12) & (z_norm < 0.80) & (su[..., 3] > 0.3)
        r_sue = np.clip(1.0 - np.abs(z_norm - 0.48) / 0.22, 0.0, 1.0) * en_canto.astype(np.float32) * 0.95 * int_2x
        g_sue = (np.clip((0.92 - ao) / 0.22, 0.0, 1.0) * 0.75 + np.clip((0.36 - z_norm) / 0.22, 0.0, 1.0) * 0.45) * (su[..., 3] > 0.2).astype(np.float32)
        g_sue = np.clip(g_sue, 0.0, 1.0)
        b_sue = np.clip((z_norm - 0.76) / 0.18, 0.0, 1.0) * np.clip((ao - 0.94) / 0.05, 0.0, 1.0) * 0.45
        b_sue *= np.clip(1.0 - 1.2 * g_sue, 0.0, 1.0)

        a_sue = np.asarray(Image.fromarray((N.blur_np(N.dilatar(dom_1x, 4.0).astype(float), 0.7) * 255).astype(np.uint8)).resize((W2, H2), Image.BILINEAR), np.float32) / 255.0
        Image.fromarray(np.clip(np.round(np.stack([r_sue, g_sue, b_sue, a_sue], -1) * 255.0), 0, 255).astype(np.uint8), "RGBA").save(
            os.path.join(carpeta_salida, f"suela_{vista}.png")
        )
        print(f"ACCESORIOS_V7 {vista:9s}: cuerda(R={(r_cue>0.2).sum():4d}) correas(R={(r_cor>0.2).sum():4d}) suela(R={(r_sue>0.2).sum():4d})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default=os.path.join(ANIME, "construido", "laminas_v7"))
    ap.add_argument("--campos", default=os.path.join(ANIME, "construido", "aux_pintado_v7", "campos"))
    ap.add_argument("--blend", default=os.path.join(ANIME, "Jesus_anime_v5.blend"))
    args = ap.parse_args()
    generar_accesorios_v7(os.path.abspath(args.carpeta), os.path.abspath(args.campos), os.path.abspath(args.blend))
