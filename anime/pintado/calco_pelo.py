"""Etapa 5: Láminas 4× de brillos, sombras y mechas del pelo en las vistas F, A, B y nuca.

- Calca F, A y B de `referencia/jesus_cara_tres_vistas.jpg` aislando estrictamente el pelo (sin cara, orejas, barba ni silueta).
- Entinta los trazos de mechas y la raya partida con Zhang-Suen + pycairo a 4× con puntas afinadas.
- Extrae sombras (< 52..72) y brillos en diente (> 102..122) como formas cerradas con borde limpio.
- Diseña `pelo_nuca.png` continuando el mismo ritmo de mechas, sombras entre mechones y corona de brillo.

Uso:
    python3 pintado/calco_pelo.py --carpeta construido/laminas_v4
"""
import argparse, math, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ANIME = os.path.dirname(AQUI)
if ANIME not in sys.path: sys.path.insert(0, ANIME)

import cairo
import numpy as np
from PIL import Image
from pintado import laminas as L, entintado as N


def renderizar_auxiliares_pelo(blend_path, carpeta_aux):
    """Renderiza a 1× desde F, A, B y nuca el mapa ID (Pelo vs Cara/Oreja/Barba) y la luz solar 3D del pelo."""
    os.makedirs(carpeta_aux, exist_ok=True)
    rutas = {v: (os.path.join(carpeta_aux, f"pelo_id_{v}.png"), os.path.join(carpeta_aux, f"pelo_luz_{v}.png")) for v in L.VISTAS_PELO}
    todas = [p for par in rutas.values() for p in par]
    if all(os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(blend_path) for p in todas):
        return rutas

    codigo = f"""
import os, sys
sys.path[:0] = [{ANIME!r}, {os.path.join(ANIME, 'medidas')!r}]
import bpy, jesus as J, tema_anime as T
from pintado import laminas as L

r = bpy.data.objects['Esqueleto de Jesús']
J.poner(r, 'Con el manto')
sc = bpy.context.scene
T.render(sc, 100, 100, 8)
sc.render.film_transparent = True

for o in bpy.data.objects:
    if o.type == 'MESH':
        for m in o.modifiers:
            if m.name == 'Línea': m.show_render = False

# 1. Luz solar 3D del objeto Pelo en cada vista (con los demás objetos ocultos a cámara para ver todo el pelo):
mat_pelo = bpy.data.materials['Pelo']
nn, ln = mat_pelo.node_tree.nodes, mat_pelo.node_tree.links
em = next(x for x in nn if x.type == 'EMISSION')
fig = next(x for x in nn if x.type == 'GROUP' and x.node_tree and x.node_tree.name.startswith('Anime: figura'))
if 'Luz extra' in fig.inputs and fig.inputs['Luz extra'].links:
    for lk in list(fig.inputs['Luz extra'].links): ln.remove(lk)
    fig.inputs['Luz extra'].default_value = 0.0
viejo = em.inputs[0].links[0].from_socket
ln.new(fig.outputs['Luz'], em.inputs[0])

ob_pelo = bpy.data.objects['Pelo']
todos_mesh = [o for o in bpy.data.objects if o.type == 'MESH']
for o in todos_mesh:
    if o.name != 'Sombra del pelo':
        o.visible_camera = (o == ob_pelo)

rutas = {rutas!r}
for v, (_, lp) in rutas.items():
    L.camara_vista(sc, v, 1.0, r)
    sc.render.filepath = lp
    bpy.ops.render.render(write_still=True)

ln.new(viejo, em.inputs[0])
for o in todos_mesh:
    if o.name != 'Sombra del pelo':
        o.visible_camera = True

# 2. Mapa ID completo con todos los objetos de la cabeza visibles (Pelo=rojo, Oreja=verde, Cabeza/Barba/Rasgos=azul, Ropa=amarillo):
sc.eevee.taa_render_samples = 1
sc.render.filter_size = 0.01
for o in todos_mesh:
    if o.name == 'Sombra del pelo': continue
    if o.name == 'Pelo': c = (1, 0, 0, 1)
    elif o.name.startswith('Oreja') or o.name.startswith('Línea de oreja'): c = (0, 1, 0, 1)
    elif o.name in ('Túnica', 'Manto', 'Cuerpo'): c = (1, 1, 0, 1)
    else: c = (0, 0, 1, 1)
    m = bpy.data.materials.new('IDP_' + o.name)
    m.node_tree.nodes.clear()
    e = m.node_tree.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = c
    ou = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(e.outputs[0], ou.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m)

for v, (idp, _) in rutas.items():
    L.camara_vista(sc, v, 1.0, r)
    sc.render.filepath = idp
    bpy.ops.render.render(write_still=True)
"""
    bl = os.environ.get("BLENDER") or (os.path.expanduser("~/.local/opt/blender/blender") if os.path.exists(os.path.expanduser("~/.local/opt/blender/blender")) else "blender")
    subprocess.run([bl, "-b", blend_path, "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", codigo], check=True)
    return rutas


def _disenar_pelo_nuca_4x(dom_1x, idm_1x, w1, h1, esc=4):
    """Diseña `pelo_nuca.png` a 4× con curvas S orgánicas y mechas de brillo individuales al mismo ritmo que F/A/B."""
    W, H = w1 * esc, h1 * esc
    ys, xs = np.where(dom_1x)
    if not len(ys):
        return [np.zeros((H, W), float) for _ in range(4)]
    y_top, y_bot = float(ys.min()), float(ys.max())
    xc = 270.0
    interior = N.erosionar(dom_1x, 5.5)

    def curva_mecha(dx0, dx1, y0_rel, y1_rel, onda_s):
        ts = np.linspace(0.0, 1.0, 36)
        y0 = y_top + y0_rel
        y1 = y_top + y1_rel * (y_bot - y_top)
        # Curva en S suave como los mechones de A y B: abre en la coronilla, recoge en la nuca y abre en las puntas
        px = xc + dx0 + (dx1 - dx0) * (ts ** 0.82) + onda_s * np.sin(1.85 * math.pi * ts)
        py = y0 + (y1 - y0) * ts
        pts = np.stack([px, py], 1)
        ok = interior[np.clip(py.astype(int), 0, h1 - 1), np.clip(px.astype(int), 0, w1 - 1)]
        if ok.sum() < 8:
            return None
        ii = np.where(ok)[0]
        return pts[ii[0]:ii[-1] + 1]

    # 1. Trazos de tinta: mechas principales largas + trazos cortos de coronilla y puntas (no radios rectos)
    especs_tinta = [
        (-16, -124, 24, 0.78, -9.0, 1.45),
        (-11, -96,  18, 0.86, -7.5, 1.35),
        (-7,  -68,  22, 0.90, -5.5, 1.45),
        (-4,  -40,  16, 0.93, -4.0, 1.25),
        (-1,  -14,  14, 0.91, -2.0, 1.35),
        (2,    15,  15, 0.92,  2.2, 1.35),
        (5,    42,  17, 0.93,  4.2, 1.25),
        (8,    70,  21, 0.90,  5.8, 1.45),
        (12,   98,  19, 0.86,  7.5, 1.35),
        (17,  125,  25, 0.78,  9.0, 1.45),
        # Trazos secundarios de media melena a puntas
        (-54, -84, 155, 0.94, -5.0, 1.20),
        (-24, -30, 175, 0.95, -3.0, 1.15),
        (25,   32, 172, 0.95,  3.0, 1.15),
        (55,   85, 152, 0.94,  5.0, 1.20),
    ]
    trazos_nuca = []
    for dx0, dx1, yr0, yr1, ond, gr in especs_tinta:
        c = curva_mecha(dx0, dx1, yr0, yr1, ond)
        if c is not None:
            trazos_nuca.append((c, np.full(len(c), gr)))
    tinta_4x = N.dibujar_trazos_4x(trazos_nuca, w1, h1, esc=esc, punta_px=11.0)

    # 2. Sombras orgánicas en cuña entre capas de mechones y bajo la nuca
    trazos_som = []
    for dx0, dx1, yr0, yr1, ond, an in [
        (-22, -112, 85,  0.84, -8.0, 14.0),
        (-12, -74,  110, 0.90, -6.0, 12.5),
        (-5,  -32,  130, 0.92, -3.5, 11.0),
        (4,    28,  125, 0.92,  3.5, 11.0),
        (13,   72,  108, 0.90,  6.0, 12.5),
        (23,  112,  86,  0.84,  8.0, 14.0),
    ]:
        c = curva_mecha(dx0, dx1, yr0, yr1, ond)
        if c is not None:
            trazos_som.append((c, np.full(len(c), an)))
    sombra_4x = N.dibujar_trazos_4x(trazos_som, w1, h1, esc=esc, punta_px=28.0) * 0.85

    # 3. Brillos como lenguas/husos alargados individuales siguiendo la inclinación de cada mecha (como en la vista A)
    husos_brillo = []
    for dx_m, largo_b, ancho_b, dy_off in [
        (-104, 34, 7.5, 18), (-88, 44, 9.0, 8), (-71, 30, 7.0, 14), (-54, 46, 9.5, 4),
        (-36,  34, 7.5, 9),  (-19, 38, 8.0, 3), (-3,  28, 6.5, 8),  (15,  40, 8.5, 3),
        (33,   33, 7.5, 10), (51,  45, 9.5, 4), (69,  31, 7.0, 13), (87,  43, 9.0, 8),
        (104,  33, 7.5, 18),
    ]:
        yc = y_top + 66.0 + 0.0020 * (dx_m ** 2) + dy_off
        incl = 0.34 * (dx_m / 110.0) * largo_b
        p_ini = np.array([xc + dx_m - 0.45 * incl, yc - 0.5 * largo_b])
        p_med = np.array([xc + dx_m, yc])
        p_fin = np.array([xc + dx_m + 0.55 * incl, yc + 0.5 * largo_b])
        ts = np.linspace(0.0, 1.0, 15)[:, None]
        seg = (1 - ts) ** 2 * p_ini + 2 * (1 - ts) * ts * p_med + ts ** 2 * p_fin
        husos_brillo.append((seg, ancho_b))
    brillo_4x = N.dibujar_trazos_4x(husos_brillo, w1, h1, esc=esc, punta_px=15.0)

    int_4x = np.asarray(Image.fromarray((N.erosionar(dom_1x, 3.5).astype(float) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), float) / 255.0
    sombra_4x *= int_4x
    brillo_4x *= int_4x * (1.0 - 0.85 * sombra_4x)
    cob_4x = np.asarray(Image.fromarray((N.blur_np(N.dilatar(dom_1x, 6.0).astype(float), 0.8) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), float) / 255.0
    return tinta_4x, sombra_4x, brillo_4x, cob_4x


def construir_laminas_pelo(carpeta_salida, blend_path=None, carpeta_diag=None):
    """Genera `pelo_F.png`, `pelo_A.png`, `pelo_B.png` y `pelo_nuca.png` a 4×."""
    os.makedirs(carpeta_salida, exist_ok=True)
    blend_path = blend_path or os.path.join(ANIME, "Jesus_anime_v4.blend")
    aux_dir = carpeta_diag or os.path.join(ANIME, "construido", "aux_pintado")
    rutas = renderizar_auxiliares_pelo(blend_path, aux_dir)

    hoja = np.asarray(Image.open(os.path.join(ANIME, "referencia", "jesus_cara_tres_vistas.jpg")).convert("RGB"), float)
    metricas = {}

    for v in L.VISTAS_PELO:
        x0, y0, w1, h1 = L.CORTES_CARA[v]
        idp, lp = rutas[v]
        idm = np.asarray(Image.open(idp).convert("RGBA"), float) / 255.0
        luz_rgba = np.asarray(Image.open(lp).convert("RGBA"), float) / 255.0
        luz_p = luz_rgba[..., 0]
        dom_completo = luz_rgba[..., 3] > 0.5

        if v == "nuca":
            r_ch, g_ch, b_ch, a_ch = _disenar_pelo_nuca_4x(dom_completo, idm, w1, h1, esc=L.ESC)
        else:
            ref = hoja[y0:y0 + h1, x0:x0 + w1]
            lum = ref @ np.array([0.299, 0.587, 0.114])

            pelo_id = (idm[..., 0] > 0.7) & (idm[..., 1] < 0.3) & (idm[..., 2] < 0.3) & (idm[..., 3] > 0.5)
            oreja_id = (idm[..., 1] > 0.7) & (idm[..., 0] < 0.3) & (idm[..., 3] > 0.5)
            cara_id = (idm[..., 2] > 0.7) & (idm[..., 0] < 0.3) & (idm[..., 3] > 0.5)
            ropa_id = (idm[..., 0] > 0.7) & (idm[..., 1] > 0.7) & (idm[..., 3] > 0.5)

            # En el dibujo de tres vistas: fondo es cielo azul (B > R + 6 y L > 180); piel clara tiene L > 136 y R - B > 32
            es_cielo = (ref[..., 2] > ref[..., 0] + 4.0) & (lum > 170.0)
            es_piel_clara = (lum > 142.0) & (ref[..., 0] - ref[..., 2] > 30.0)
            pelo_dib = (~es_cielo) & (~es_piel_clara) & N.dilatar(dom_completo, 6.0)

            # Excluir cara, orejas, barba y ropa (dilatados 5.5 px) y quitar silueta exterior contra cielo/cuello (erosión 4.0 px):
            obstaculos = N.dilatar(oreja_id | cara_id | ropa_id | es_piel_clara, 5.5)
            sil_ext = N.erosionar(N.cerrar_bin(pelo_dib | pelo_id, 2.5), 4.0)
            vis_pelo = N.abrir_bin(sil_ext & (~obstaculos) & (~N.dilatar(es_cielo, 4.0)), 1.2)

            lum_p = N.difundir_interior(lum, vis_pelo)

            # 1. Tinta de mechas internas y trazos cortos de la raya:
            md = N.blur_np(lum_p, 3.2)
            fn = N.blur_np(lum_p, 0.35)
            contraste = md - fn
            mask_tinta = np.clip((contraste - 7.5) / 8.5, 0.0, 1.0) * np.clip((63.0 - fn) / 20.0, 0.0, 1.0)
            mask_tinta *= N.erosionar(vis_pelo, 1.5).astype(float)

            trazos = N.extraer_trazos_tinta(mask_tinta, lum_p, esc_analisis=2, min_largo=6.5, max_hueco=3.0, min_grosor=0.9, max_grosor=2.3)
            r_ch = N.dibujar_trazos_4x(trazos, w1, h1, esc=L.ESC, punta_px=6.5)

            # 2. Sombra entre mechones y bajo la banda de brillo (descompuesta con luz_p para no duplicar sombra en el lado oscuro):
            lum_sin_t = N.blur_np(N.difundir_interior(lum_p, vis_pelo & (mask_tinta < 0.25), escalas=(5.0, 2.5, 1.0)), 1.3)
            lum_env = N.blur_np(lum_sin_t, 16.0)
            umbral_som = luz_p * 82.0 + (1.0 - luz_p) * 52.0
            peso_v = N.blur_np(vis_pelo.astype(float), 2.0)
            som_abs = np.clip((umbral_som - lum_sin_t) / 16.0, 0.0, 1.0)
            som_rel = np.clip(((lum_env - lum_sin_t) - 6.5) / 10.0, 0.0, 1.0) * luz_p
            campo_som = np.maximum(som_abs, som_rel) * peso_v
            g_ch = N.forma_limpia_4x(campo_som, lum_sin_t, esc=L.ESC, banda_dura=0.06)

            # 3. Brillos en diente (> 102..122 y L < 165):
            campo_bri = np.clip((fn - 103.0) / 17.0, 0.0, 1.0) * (lum < 165.0).astype(float) * N.erosionar(vis_pelo, 1.0).astype(float)
            b_ch = N.forma_limpia_4x(campo_bri, fn, esc=L.ESC, banda_dura=0.05, banda_suave=0.18)

            cob_1x = N.dilatar(dom_completo, 6.0).astype(float)
            a_ch = np.asarray(Image.fromarray((N.blur_np(cob_1x, 0.8) * 255).astype(np.uint8)).resize((w1 * L.ESC, h1 * L.ESC), Image.BILINEAR), float) / 255.0

            # Métrica de precisión de tinta frente al dibujo:
            t1 = (r_ch.reshape(h1, L.ESC, w1, L.ESC).mean(axis=(1, 3)) >= 0.25) & vis_pelo
            m_ref = mask_tinta >= 0.40
            d_a_dib = N.edt_2d(m_ref)[t1] if m_ref.any() and t1.any() else np.array([0.0])
            pct_2px = float((d_a_dib <= 2.0).mean() * 100.0)
            metricas[v] = dict(trazos=len(trazos), med_px=float(np.median(d_a_dib)), p90_px=float(np.percentile(d_a_dib, 90)), pct_2px=pct_2px)
            print(f"PINTADO pelo    {v:6s}: {len(trazos):2d} trazos | mediana {metricas[v]['med_px']:.2f} px | P90 {metricas[v]['p90_px']:.2f} px | ≤2px: {pct_2px:.1f}%")

        rgba = np.stack([r_ch, g_ch, b_ch, a_ch], -1)
        Image.fromarray(np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8), "RGBA").save(os.path.join(carpeta_salida, f"pelo_{v}.png"))

        if carpeta_diag:
            c = np.full((h1 * L.ESC, w1 * L.ESC, 3), 232.0)
            base = np.array([125.0, 85.0, 61.0])[None, None, :]
            base = base * (1.0 - b_ch[..., None]) + np.array([174.0, 124.0, 93.0])[None, None, :] * b_ch[..., None]
            base = base * (1.0 - g_ch[..., None]) + np.array([66.0, 40.0, 31.0])[None, None, :] * g_ch[..., None]
            base = base * (1.0 - r_ch[..., None]) + np.array([38.0, 15.0, 6.0])[None, None, :] * r_ch[..., None]
            c = c * (1.0 - a_ch[..., None]) + base * a_ch[..., None]
            Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).resize((w1 * 2, h1 * 2), Image.LANCZOS).save(
                os.path.join(carpeta_diag, f"vista_sola_pelo_{v}.png")
            )
    return metricas


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", default=os.path.join(ANIME, "construido", "laminas_v4"))
    ap.add_argument("--blend", default=os.path.join(ANIME, "Jesus_anime_v4.blend"))
    ap.add_argument("--diag", default=None)
    args = ap.parse_args()
    construir_laminas_pelo(os.path.abspath(args.carpeta), os.path.abspath(args.blend), os.path.abspath(args.diag) if args.diag else None)
