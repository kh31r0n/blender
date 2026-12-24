# COMPONENTES 3D detallados de los dioramas (catalogo en comic/componentes_cat.py). Cada modelo es una funcion
# m_<nombre>(q, W, D, H) que construye en metros dentro de la caja de la pieza: x a la derecha, el frente hacia -Y, la base
# en z=0. Todo va a UNA malla con un material por papel ('rol'), asi la pieza sigue siendo un objeto: se anima, se oculta y
# se resalta igual que una primitiva. La camara mira desde delante a la izquierda y desde arriba: el detalle va en el
# frente, en la cara izquierda y en la de arriba.
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
import tecnico as T
import superficies as SF

# rol -> (tipo de superficie, color). 'acento' se sustituye por el color de la pieza. Un tema cambia los suyos con TEMA["roles"]
ROLES = {
    "cuerpo": ("plastico", "blanco"), "cuerpo2": ("plastico", "gris_claro"), "acento": ("brillante", "acento"),
    "oscuro": ("goma", "gris_oscuro"), "metal": ("metal", "metal"), "cristal": ("cristal", "hielo"),
    "esmeril": ("esmerilado", "acento"), "pantalla": ("pantalla", "negro"), "luz": ("luz", "acento"),
    "luz2": ("luz", "secundario"), "luz_blanca": ("luz", "blanco"), "luz_ok": ("luz", "lima"), "luz_mal": ("luz", "rojo"),
}

def acento_de(p):
    """Color del componente: el de la pieza o, si es claro o neutro, el acento del tema."""
    from tema_arcilla import CLAROS_ARCILLA
    c = p["color"]
    return T.TEMA.get("acento", "turquesa") if c in CLAROS_ARCILLA or c in ("gris", "gris_oscuro", "negro", "hielo") else c

def material_rol(rol, acento):
    tipo, color = {**ROLES, **(T.TEMA.get("roles") or {})}[rol]
    color = {"acento": acento, "secundario": T.TEMA.get("secundario", "naranja")}.get(color, color)
    if tipo == "luz": return SF.luz(color, T.TEMA.get("fuerza_luz", 2.6))
    return SF.material(tipo, color, brillo=0.16) if rol == "cristal_v" else SF.material(tipo, color)      # cristal con luz propia tenue: se lee

class Plano:
    """Plano local para dibujar en una cara: O centro, U derecha, V arriba, N hacia fuera."""
    def __init__(self, O, U, V):
        self.O, self.U, self.V = Vector(O), Vector(U).normalized(), Vector(V).normalized(); self.N = self.U.cross(self.V).normalized()
    def p(self, x, y, z=0.0): return self.O + self.U * x + self.V * y + self.N * z
    def M(self, x=0.0, y=0.0, z=0.0):
        m = Matrix((self.U, self.V, self.N)).transposed().to_4x4(); m.translation = self.p(x, y, z); return m
    def mover(self, x, y, z=0.0): return Plano(self.p(x, y, z), self.U, self.V)

def frente(x=0.0, y=0.0, z=0.0): return Plano((x, y, z), (1, 0, 0), (0, 0, 1))
def izquierda(x=0.0, y=0.0, z=0.0): return Plano((x, y, z), (0, -1, 0), (0, 0, 1))
def arriba(x=0.0, y=0.0, z=0.0): return Plano((x, y, z), (1, 0, 0), (0, 1, 0))

class Maqueta:
    def __init__(self): self.bm = bmesh.new(); self.roles = []
    def _volcar(self, b, rol, M=None):
        if rol not in self.roles: self.roles.append(rol)
        if M is not None: b.transform(M)
        k = self.roles.index(rol)
        for f in b.faces: f.material_index = k; f.smooth = True
        me = bpy.data.meshes.new("_tmp"); b.to_mesh(me); b.free(); self.bm.from_mesh(me); bpy.data.meshes.remove(me)
    # ---- solidos
    def caja(self, c, dims, rol="cuerpo", r=0.008, seg=3, M=None):
        """Caja redondeada: c = centro de su base (x, y, z0)."""
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Diagonal((*dims, 1)))
        r = min(r, min(dims) * 0.49)
        if r > 1e-5: bmesh.ops.bevel(b, geom=list(b.edges), offset=r, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        self._volcar(b, rol, (M or Matrix()) @ Matrix.Translation((c[0], c[1], c[2] + dims[2] / 2)))
    def placa(self, pl, x, y, w, h, g, rol, r=0.004, z=0.0, rc=None):
        """Placa pegada a un plano: centro (x, y), tamano w x h, grosor g desde z; rc redondea sus cuatro esquinas."""
        rc = min(w, h) * 0.18 if rc is None else rc
        self.prisma(pl, _rect_red(x, y, w, h, rc), g, rol, min(r, g * 0.45), z)
    def prisma(self, pl, pts, g, rol, bisel=0.0015, z=0.0, huecos=()):
        """Poligono 2D del plano extruido hacia fuera, con el canto de delante redondeado."""
        b = bmesh.new(); vs = [b.verts.new((x, y, 0)) for x, y in pts]
        try: f = b.faces.new(vs)
        except ValueError: b.free(); return
        if f.normal.z < 0 or _area(pts) < 0: f.normal_flip()
        r = bmesh.ops.extrude_face_region(b, geom=[f]); top = [v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]
        bmesh.ops.translate(b, verts=top, vec=(0, 0, g)); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if bisel > 1e-5:
            ar = [e for e in b.edges if all(v.co.z > g * 0.5 for v in e.verts)]
            bmesh.ops.bevel(b, geom=ar, offset=min(bisel, g * 0.49), segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        self._volcar(b, rol, pl.M(0, 0, z))
    def torno(self, perfil, rol="cuerpo", c=(0, 0, 0), eje=(0, 0, 1), n=48):
        """Solido de revolucion: perfil [(radio, altura)] de abajo a arriba alrededor de 'eje'."""
        b = bmesh.new(); filas = []
        for r, z in perfil:
            filas.append([b.verts.new((0, 0, z))] if r < 1e-6 else
                         [b.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
        for A, B in zip(filas, filas[1:]):
            for i in range(n):
                j = (i + 1) % n; q = [A[i % len(A)], A[j % len(A)], B[j % len(B)], B[i % len(B)]]
                q = [v for k, v in enumerate(q) if v not in q[:k]]
                if len(q) > 2: b.faces.new(q)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        self._volcar(b, rol, Matrix.Translation(c) @ Vector(eje).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    def cil(self, c, r, h, rol="cuerpo", eje=(0, 0, 1), bisel=0.004, r2=None, n=48):
        """Cilindro (o cono, con r2) de cantos redondeados; c = centro de su base."""
        r2 = r if r2 is None else r2; b = min(bisel, h * 0.45, r * 0.45, max(r2, 1e-4) * 0.45)
        arc = lambda cx, cz, a0, a1: [(cx + b * math.cos(math.radians(a0 + (a1 - a0) * k / 4)), cz + b * math.sin(math.radians(a0 + (a1 - a0) * k / 4))) for k in range(5)]
        self.torno([(0, 0)] + arc(r - b, b, -90, 0) + arc(r2 - b, h - b, 0, 90) + [(0, h)], rol, c, eje, n)
    def aro(self, c, R, r, rol="metal", eje=(0, 0, 1), n=48, m=12):
        """Toro: radio R y grosor r, centrado en c."""
        b = bmesh.new()
        an = [[b.verts.new(((R + r * math.cos(v)) * math.cos(u), (R + r * math.cos(v)) * math.sin(u), r * math.sin(v)))
               for v in [2 * math.pi * k / m for k in range(m)]] for u in [2 * math.pi * k / n for k in range(n)]]
        for i in range(n):
            for k in range(m): b.faces.new((an[i][k], an[(i + 1) % n][k], an[(i + 1) % n][(k + 1) % m], an[i][(k + 1) % m]))
        self._volcar(b, rol, Matrix.Translation(c) @ Vector(eje).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    def esfera(self, c, r, rol="cuerpo", esc=(1, 1, 1), n=32):
        b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=n, v_segments=n // 2, radius=r)
        self._volcar(b, rol, Matrix.Translation(c) @ Matrix.Diagonal((*esc, 1)))
    def tubo(self, pts, r, rol="metal", n=10):
        """Barra redonda por una polilinea, con los extremos cerrados en media esfera."""
        pts = [Vector(p) for p in pts]; b = bmesh.new(); an = []; ref = Vector((0, 0, 1))
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = t.cross(ref if abs(t.dot(ref)) < 0.95 else Vector((1, 0, 0))).normalized(); v = t.cross(u)
            an.append([b.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r) for a in [2 * math.pi * k / n for k in range(n)]])
        for A, B in zip(an, an[1:]):
            for k in range(n): b.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
        b.faces.new(an[0]); b.faces.new(an[-1]); bmesh.ops.recalc_face_normals(b, faces=b.faces); self._volcar(b, rol)
        for p in (pts[0], pts[-1]): self.esfera(p, r * 0.999, rol, n=12)
    # ---- dibujo en relieve
    def trazo(self, pl, pts, a, rol, g=0.0012, z=0.0, cerrado=False):
        """Linea en relieve de ancho a, con las esquinas a inglete y los extremos redondos."""
        pts = [Vector((x, y)) for x, y in pts]
        pts = [p for i, p in enumerate(pts) if i == 0 or (p - pts[i - 1]).length > 1e-6]
        if cerrado and (pts[0] - pts[-1]).length < 1e-6: pts = pts[:-1]
        n = len(pts)
        if n < 2: return
        izq, der = [], []
        for i in range(n):
            d1 = pts[i] - pts[i - 1] if (i or cerrado) else pts[1] - pts[0]
            d2 = pts[(i + 1) % n] - pts[i] if (i < n - 1 or cerrado) else d1
            n1, n2 = Vector((-d1.y, d1.x)).normalized(), Vector((-d2.y, d2.x)).normalized(); m = n1 + n2
            m = m.normalized() if m.length > 1e-6 else n1; k = a / 2 / max(0.45, m.dot(n1)); izq.append(pts[i] + m * k); der.append(pts[i] - m * k)
        if cerrado:
            b = bmesh.new()
            for i in range(n):
                j = (i + 1) % n; b.faces.new([b.verts.new((*v, 0)) for v in (izq[i], izq[j], der[j], der[i])])
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); r = bmesh.ops.extrude_face_region(b, geom=list(b.faces))
            bmesh.ops.translate(b, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, g))
            bmesh.ops.recalc_face_normals(b, faces=b.faces); self._volcar(b, rol, pl.M(0, 0, z)); return
        def tapa(c, d):
            a0 = math.atan2(d.y, d.x) - math.pi / 2
            return [(c.x + a / 2 * math.cos(a0 + math.pi * k / 6), c.y + a / 2 * math.sin(a0 + math.pi * k / 6)) for k in range(1, 6)]
        borde = [tuple(v) for v in der] + tapa(pts[-1], pts[-1] - pts[-2]) + [tuple(v) for v in reversed(izq)] + tapa(pts[0], pts[0] - pts[1])
        self.prisma(pl, borde, g, rol, 0.0, z)
    def icono(self, pl, nombre, s, rol, g=0.0018, z=0.0, ancho=0.075):
        for pts, cerrado, relleno in T.ICONO_TRAZOS.get(nombre) or T.ICONO_TRAZOS["chip"]:
            q = [(x * s, y * s) for x, y in pts]
            if relleno and len(q) > 2: self.prisma(pl, _limpio(q), g, rol, 0.0, z)
            else: self.trazo(pl, q, s * ancho, rol, g, z, cerrado)
    def texto(self, pl, txt, alto, ancho_max, rol, g=0.0014, z=0.0):
        """Rotulo en relieve centrado en el plano (letra a letra desde los triangulos de la fuente de rotulos)."""
        tris, _ = T.poligonos_texto(txt)
        if not tris: return
        w = max(abs(x) for t in tris for x, _ in t) * 2; k = min(alto, ancho_max / max(w, 1e-6)); b = bmesh.new()
        for t in tris:
            try: b.faces.new([b.verts.new((x * k, y * k, 0)) for x, y in t])
            except ValueError: pass
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); r = bmesh.ops.extrude_face_region(b, geom=list(b.faces))
        bmesh.ops.translate(b, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, g))
        bmesh.ops.recalc_face_normals(b, faces=b.faces); self._volcar(b, rol, pl.M(0, 0, z))
    def pantalla(self, pl, w, h, ui="barras", marco="oscuro", g=0.008):
        """Pantalla encendida en un plano: marco fino, vidrio negro y graficos de luz en relieve."""
        s = min(w, h); self.placa(pl, 0, 0, w, h, g, marco, 0.002, rc=s * 0.09)
        self.placa(pl, 0, 0, w - s * 0.09, h - s * 0.09, 0.0012, "pantalla", 0.0004, z=g, rc=s * 0.06)
        dibujar_ui(self, pl.mover(0, 0, g + 0.0012), w * 0.80, h * 0.76, ui)
    def leds(self, pl, x, y, n, paso, r, roles=("luz",), dy=0.0):
        for i in range(n):
            q = pl.p(x + i * paso * (0 if dy else 1), y + i * dy, 0); rol = roles[i % len(roles)]
            self.cil(q, r * 1.5, r * 0.5, "oscuro", pl.N, r * 0.1, n=16); self.esfera(q + pl.N * r * 0.4, r, rol, n=12)
    def ranuras(self, pl, x, y, w, h, n, rol="oscuro"):
        """Rejilla de ventilacion: n lamas horizontales."""
        paso = h / n
        for i in range(n): self.placa(pl, x, y - h / 2 + paso * (i + 0.5), w, paso * 0.5, 0.0012, rol, 0.0, rc=paso * 0.24)
    def objeto(self, nombre, acento, M, col_):
        me = bpy.data.meshes.new(nombre); self.bm.transform(M); self.bm.to_mesh(me); self.bm.free()
        try: me.set_sharp_from_angle(angle=math.radians(42))
        except AttributeError: pass
        for r in self.roles: me.materials.append(material_rol(r, acento))
        ob = bpy.data.objects.new(nombre, me); col_.objects.link(ob)
        wn = ob.modifiers.new("Normales", 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 60      # caras planas, planas
        return ob

def _area(pts): return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) / 2
def _limpio(pts):
    out = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 1e-6]
    return out[:-1] if len(out) > 2 and math.dist(out[0], out[-1]) < 1e-6 else out
def _rect_red(x, y, w, h, r, n=5):
    r = max(1e-5, min(r, w * 0.499, h * 0.499)); out = []
    for cx, cy, a0 in ((x + w / 2 - r, y - h / 2 + r, -90), (x + w / 2 - r, y + h / 2 - r, 0), (x - w / 2 + r, y + h / 2 - r, 90), (x - w / 2 + r, y - h / 2 + r, 180)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return out
def _arco(cx, cy, r, a0, a1, n=28):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def dibujar_ui(q, pl, w, h, ui, tinta="luz_blanca"):
    """Grafico de una pantalla en w x h: pocos elementos, grandes y con jerarquia (se leen en un movil)."""
    a = min(w, h); g = 0.0010; barra = lambda x, y, bw, bh, rol: q.placa(pl, x, y, bw, bh, g, rol, 0.0, rc=min(bw, bh) * 0.35)
    if ui in ("barras", "linea", "lista", "codigo", "donut"):
        barra(-w * 0.27, h * 0.43, w * 0.46, h * 0.07, tinta); barra(w * 0.42, h * 0.43, w * 0.12, h * 0.07, "luz2")
    if ui == "barras":
        for i, v in enumerate((0.35, 0.52, 0.44, 0.70, 0.98)):
            bh = h * 0.72 * v; barra(-w * 0.40 + i * w * 0.20, -h * 0.46 + bh / 2, w * 0.12, bh, "luz2" if i == 4 else "luz")
    elif ui == "linea":
        pts = [(-0.46, -0.36), (-0.28, -0.12), (-0.10, -0.22), (0.10, 0.06), (0.28, 0.0), (0.44, 0.24)]
        q.trazo(pl, [(x * w, y * h) for x, y in pts], a * 0.055, "luz", g)
        q.cil(pl.p(0.44 * w, 0.24 * h), a * 0.06, g * 1.6, "luz2", pl.N, 0, n=16); barra(0, -h * 0.46, w * 0.96, h * 0.025, tinta)
    elif ui == "donut":
        q.trazo(pl, _arco(-w * 0.2, -h * 0.1, a * 0.29, 90, -170), a * 0.11, "luz", g); q.trazo(pl, _arco(-w * 0.2, -h * 0.1, a * 0.29, -190, -250), a * 0.11, "luz2", g)
        for i in range(3): barra(w * 0.32, h * (0.12 - 0.2 * i), w * (0.28 - 0.05 * i), h * 0.06, tinta)
    elif ui == "lista":
        for i, l in enumerate((0.62, 0.48, 0.56)):
            y = h * (0.18 - 0.27 * i); barra(-w * 0.40, y, a * 0.14, a * 0.14, "luz2" if i == 0 else "luz"); barra(-w * 0.27 + w * l / 2, y, w * l, h * 0.075, tinta)
    elif ui == "lista2":
        for i, l in enumerate((0.62, 0.45)): y = h * (0.24 - 0.5 * i); barra(-w * 0.42, y, a * 0.24, a * 0.24, "luz2" if i else "luz"); barra(-w * 0.27 + w * l / 2, y, w * l, a * 0.11, tinta)
    elif ui == "codigo":
        for i, (s, l, r) in enumerate(((0, 0.5, "luz"), (0.1, 0.62, tinta), (0.1, 0.4, "luz2"), (0.2, 0.48, tinta), (0, 0.3, "luz"))):
            barra(-w * 0.48 + w * s + w * l / 2, h * (0.24 - 0.165 * i), w * l, h * 0.07, r)
    elif ui == "chat":
        for i, (lado, l, r) in enumerate(((-1, 0.62, tinta), (1, 0.55, "luz"), (-1, 0.48, tinta), (1, 0.66, "luz2"))):
            barra(lado * w * (0.5 - l / 2), h * (0.38 - 0.25 * i), w * l, h * 0.17, r)
    elif ui == "alerta":
        q.trazo(pl, [(0, a * 0.40), (a * 0.42, -a * 0.32), (-a * 0.42, -a * 0.32)], a * 0.09, "luz_mal", g, cerrado=True)
        barra(0, a * 0.02, a * 0.08, a * 0.26, tinta); barra(0, -a * 0.2, a * 0.085, a * 0.085, tinta)
    elif ui == "ok":
        q.trazo(pl, _arco(0, 0, a * 0.40, 0, 360), a * 0.075, "luz_ok", g, cerrado=True); q.trazo(pl, [(-a * 0.19, 0), (-a * 0.05, -a * 0.15), (a * 0.21, a * 0.16)], a * 0.09, tinta, g)
    elif ui in T.ICONO_TRAZOS: q.icono(pl, ui, a * 0.95, "luz", g)

# ================================================================ modelos
def _zocalo(q, W, D, z=0.012, r=0.02): q.caja((0, 0, 0), (W * 0.90, D * 0.90, z * 1.6), "oscuro", 0.003); return z

def m_servidor(q, W, D, H):
    s = min(W, D); z = _zocalo(q, W, D); q.caja((0, 0, z), (W, D, H * 0.93 - z), "cuerpo", s * 0.09, 4)
    q.caja((0, 0, H * 0.925), (W * 0.93, D * 0.93, H * 0.075), "acento", s * 0.05, 3)
    f = frente(0, -D / 2, H * 0.49); fw, fh = W * 0.80, H * 0.74; n = 5 if H > 1.25 * W else 4; paso = fh / n
    q.placa(f, 0, 0, fw + s * 0.05, fh + s * 0.05, 0.004, "oscuro", 0.001, rc=s * 0.07)
    for i in range(n):
        y = fh / 2 - paso * (i + 0.5); act = i == 1
        q.placa(f, 0, y, fw * 0.95, paso * 0.80, 0.007, "acento" if act else "cuerpo2", 0.002, z=0.003, rc=paso * 0.14)
        for k in range(5): q.placa(f, -fw * 0.36 + k * fw * 0.085, y, fw * 0.035, paso * 0.42, 0.0012, "oscuro", 0.0, z=0.0095, rc=fw * 0.017)
        q.leds(f.mover(0, 0, 0.010), fw * 0.24, y, 2, fw * 0.12, paso * 0.10, ("luz_blanca" if act else "luz", "luz2" if i == 0 else "luz_blanca"))
    l = izquierda(-W / 2, 0, H * 0.49); q.ranuras(l, -D * 0.06, H * 0.12, D * 0.50, H * 0.30, 6); q.placa(l, D * 0.36, 0, D * 0.045, H * 0.66, 0.0016, "luz", 0.0, rc=D * 0.02)
    q.placa(l, -D * 0.06, -H * 0.22, D * 0.50, H * 0.16, 0.003, "cuerpo2", 0.001)
    q.cil((0, 0, H * 0.998), s * 0.30, 0.004, "oscuro"); q.aro((0, 0, H + 0.003), s * 0.30, s * 0.018)
    for k in range(6):
        a = math.pi * k / 3; q.tubo([(s * 0.07 * math.cos(a), s * 0.07 * math.sin(a), H + 0.004), (s * 0.27 * math.cos(a + 0.5), s * 0.27 * math.sin(a + 0.5), H + 0.004)], s * 0.013, "metal", 6)
    q.cil((0, 0, H + 0.001), s * 0.07, 0.006, "metal")

def m_base_datos(q, W, D, H):
    R = min(W, D) / 2; n = 3; g = H * 0.055; h = (H - g * (n - 1) - 0.01) / n; q.cil((0, 0, 0), R * 0.90, 0.014, "oscuro")
    for i in range(n):
        z = 0.010 + i * (h + g); q.cil((0, 0, z), R, h, "cuerpo", bisel=R * 0.11)
        q.aro((0, 0, z + h * 0.5), R * 0.995, h * 0.055, "acento" if i != 1 else "metal")
        if i < n - 1: q.cil((0, 0, z + h - 0.002), R * 0.90, g + 0.004, "luz", bisel=0)
        for k in range(3):
            a = math.radians(-112 + 12 * k); d = Vector((math.cos(a), math.sin(a), 0)); q.esfera(d * R * 0.985 + Vector((0, 0, z + h * 0.77)), R * 0.032, ("luz2", "luz", "luz_blanca")[(k + i) % 3], n=12)
    q.cil((0, 0, H - 0.003), R * 0.74, 0.007, "acento", bisel=0.002); q.aro((0, 0, H + 0.001), R * 0.76, R * 0.022); q.cil((0, 0, H + 0.003), R * 0.24, 0.006, "cuerpo")

def _red(q, c, s, nodo="luz", union="metal", semilla=3):
    """Nube de nodos unidos dentro de un cubo de lado s (centro c)."""
    rnd = random.Random(semilla); pts = [Vector((x, y, z)) * s * 0.36 for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] + [Vector()]
    pts = [Vector(c) + p + Vector([rnd.uniform(-0.09, 0.09) * s for _ in range(3)]) for p in pts]
    for i, p in enumerate(pts[:-1]):
        q.tubo([p, pts[-1]], s * 0.014, union, 6); j = i ^ (1 << (i % 3)); q.tubo([p, pts[j]], s * 0.010, union, 6)
        q.esfera(p, s * (0.055 if i % 3 else 0.075), "luz2" if i in (2, 5) else nodo, n=16)
    q.esfera(pts[-1], s * 0.12, "luz_blanca", n=20)

def m_vectores(q, W, D, H):
    s = min(W, D); b = H * 0.16; q.caja((0, 0, 0), (W, D, b), "cuerpo", s * 0.06, 4); q.placa(frente(0, -D / 2, b / 2), 0, 0, W * 0.6, b * 0.18, 0.0015, "luz", 0.0)
    a = min(s * 0.86, H - b); q.caja((0, 0, b + 0.001), (s * 0.90, s * 0.90, a), "cristal", s * 0.06, 4); _red(q, (0, 0, b + a / 2), a * 0.92)
    q.caja((0, 0, b), (s * 0.94, s * 0.94, 0.006), "acento", 0.002)

def m_cola(q, W, D, H):
    R = min(D, H) * 0.40; zc = H - R * 1.12; L = W * 0.5
    for x in (-L * 0.62, L * 0.62): q.caja((x, 0, 0), (W * 0.12, D * 0.80, zc - R * 0.45), "cuerpo", 0.006); q.aro((x, 0, zc), R * 1.04, R * 0.09, "cuerpo", (1, 0, 0))
    q.caja((0, 0, 0), (W * 0.96, D * 0.62, H * 0.08), "cuerpo2", 0.006)
    q.torno([(R, -L * 0.86), (R, L * 0.86), (R * 0.93, L * 0.86), (R * 0.93, -L * 0.86), (R, -L * 0.86)], "cristal", (0, 0, zc), (1, 0, 0))
    for x in (-1, 1): q.cil((x * L * 0.86, 0, zc), R * 1.10, L * 0.13, "acento", (x, 0, 0), R * 0.16); q.aro((x * L * 0.87, 0, zc), R * 1.08, R * 0.06, "metal", (1, 0, 0))
    n = max(3, int(L * 1.6 / (R * 1.35)))
    for i in range(n):
        x = -L * 0.72 + 1.44 * L * (i + 0.5) / n; r = R * 0.60
        q.cil((x - r * 0.75, 0, zc - R * 0.24), r, r * 1.5, "acento" if i % 3 else "luz2", (1, 0, 0), r * 0.42)

def m_modelo_ia(q, W, D, H):
    s = min(W, D); b = H * 0.20; q.caja((0, 0, 0), (W, D, b), "cuerpo", s * 0.07, 4)
    q.caja((0, 0, b - 0.002), (s * 0.80, s * 0.80, H * 0.07), "oscuro", s * 0.03)
    for lado in range(4):                                       # patillas del chip
        a = math.pi / 2 * lado; c, sn = math.cos(a), math.sin(a)
        for k in range(6):
            t = (k - 2.5) * s * 0.115; q.tubo([(c * s * r_ - sn * t, sn * s * r_ + c * t, z) for r_, z in ((0.385, b + H * 0.05), (0.435, b + H * 0.05), (0.465, b + 0.003))], s * 0.014, "metal", 6)
    z = b + H * 0.068; n = 4; h = (H - z) / n
    for i in range(n):
        a = s * (0.64 - 0.075 * i); q.caja((0, 0, z + i * h), (a, a, h * 0.42), "esmeril" if i % 2 == 0 else "cuerpo", s * 0.035); q.caja((0, 0, z + i * h + h * 0.40), (a * 0.62, a * 0.62, h * 0.62), "luz", s * 0.02)
    q.caja((0, 0, H - h * 0.08), (s * 0.30, s * 0.30, h * 0.16), "luz_blanca", s * 0.02); q.placa(frente(0, -D / 2, b * 0.5), 0, 0, W * 0.62, b * 0.16, 0.0015, "luz", 0.0)

def m_agente(q, W, D, H):
    s = min(W, D * 1.25); q.cil((0, 0, 0), s * 0.40, H * 0.05, "oscuro"); q.aro((0, 0, H * 0.052), s * 0.37, s * 0.014, "luz")
    q.torno([(0, 0), (s * 0.24, 0), (s * 0.30, H * 0.03), (s * 0.34, H * 0.12), (s * 0.31, H * 0.26), (s * 0.20, H * 0.335), (0, H * 0.35)], "cuerpo", (0, 0, H * 0.05))
    f = frente(0, -s * 0.332, H * 0.19); q.cil(f.O + Vector((0, 0.008, 0)), s * 0.085, 0.012, "metal", f.N); q.cil(f.O + Vector((0, -0.002, 0)), s * 0.062, 0.006, "luz", f.N, 0.002)
    for x in (-1, 1): q.esfera((x * s * 0.37, 0, H * 0.27), s * 0.085, "acento"); q.tubo([(x * s * 0.38, 0, H * 0.26), (x * s * 0.43, -s * 0.05, H * 0.17), (x * s * 0.36, -s * 0.24, H * 0.14)], s * 0.045, "cuerpo2"); q.esfera((x * s * 0.35, -s * 0.27, H * 0.14), s * 0.06, "oscuro")
    q.cil((0, 0, H * 0.375), s * 0.12, H * 0.07, "oscuro")
    hw, hd, hh, hz = s * 0.94, s * 0.74, H * 0.42, H * 0.43; q.caja((0, 0, hz), (hw, hd, hh), "cuerpo", hh * 0.34, 6)
    v = frente(0, -hd / 2, hz + hh * 0.50); q.placa(v, 0, 0, hw * 0.80, hh * 0.62, 0.010, "pantalla", 0.004, rc=hh * 0.24)
    for x in (-1, 1): q.placa(v, x * hw * 0.19, hh * 0.05, hw * 0.12, hh * 0.27, 0.002, "luz", 0.0, z=0.010, rc=hw * 0.06); q.cil((x * hw / 2, 0, hz + hh * 0.5), hh * 0.21, s * 0.045, "acento", (x, 0, 0), 0.004); q.aro((x * (hw / 2 + s * 0.045), 0, hz + hh * 0.5), hh * 0.13, s * 0.010, "metal", (1, 0, 0))
    q.trazo(v, _arco(0, -hh * 0.09, hw * 0.075, 200, 340, 10), hh * 0.035, "luz", 0.0015, 0.010)
    q.tubo([(0, 0, hz + hh * 0.98), (0, 0, H * 0.945)], s * 0.018); q.esfera((0, 0, H * 0.955), s * 0.052, "luz2", n=20)

def m_api(q, W, D, H):
    s = min(W, D); z = _zocalo(q, W, D); q.caja((0, 0, z), (W, D, H * 0.90 - z), "cuerpo", s * 0.11, 5); q.caja((0, 0, H * 0.89), (W * 0.90, D * 0.90, H * 0.11), "acento", s * 0.05)
    f = frente(0, -D / 2, H * 0.47); R = min(W, H) * 0.31; q.cil(f.p(0, 0, -0.004), R * 1.12, 0.014, "cuerpo2", f.N, 0.004); q.aro(f.p(0, 0, 0.010), R, R * 0.10, "metal", f.N)
    q.cil(f.p(0, 0, 0.004), R * 0.92, 0.008, "oscuro", f.N, 0); q.aro(f.p(0, 0, 0.0125), R * 0.74, R * 0.075, "luz", f.N)
    for k in range(3): a = math.radians(90 + 120 * k); q.cil(f.p(R * 0.30 * math.cos(a), R * 0.30 * math.sin(a), 0.010), R * 0.105, 0.014, "metal", f.N, 0.002, n=16)
    l = izquierda(-W / 2, 0, H * 0.47)
    for i in (-1, 1): q.placa(l, i * D * 0.19, H * 0.10, D * 0.26, H * 0.20, 0.004, "oscuro", 0.001); q.placa(l, i * D * 0.19, H * 0.10, D * 0.15, H * 0.05, 0.001, "luz_blanca" if i < 0 else "luz2", 0.0, z=0.004)
    q.ranuras(l, 0, -H * 0.17, D * 0.62, H * 0.18, 4); q.leds(f, W * 0.30, -H * 0.34, 3, W * 0.07, s * 0.020, ("luz", "luz", "luz2"))

def m_funcion(q, W, D, H, icono="lambda"):
    s = min(W, D); z = _zocalo(q, W, D); q.caja((0, 0, z), (W, D, H - z), "cuerpo", s * 0.13, 5)
    f = frente(0, -D / 2, H * 0.52); a = min(W, H) * 0.70; q.placa(f, 0, 0, a, a, 0.006, "acento", 0.002, rc=a * 0.2); q.icono(f, icono, a * 0.72, "cuerpo", 0.004, 0.006, 0.11)
    l = izquierda(-W / 2, 0, H * 0.52); q.ranuras(l, 0, 0, D * 0.55, H * 0.42, 6); t = arriba(0, 0, H); q.placa(t, 0, 0, W * 0.62, D * 0.62, 0.004, "cuerpo2", 0.0015); q.placa(t, 0, 0, W * 0.40, D * 0.06, 0.001, "luz", 0.0, z=0.004)

def m_nube(q, W, D, H):
    q.cil((0, 0, 0), min(W, D) * 0.34, H * 0.05, "cuerpo2"); q.tubo([(0, 0, H * 0.04), (0, 0, H * 0.5)], min(W, D) * 0.035)
    b = bmesh.new(); u = W / 1.4
    for x, y, z, r in ((-0.40, 0, 0.27, 0.25), (-0.08, 0.03, 0.42, 0.36), (0.31, 0, 0.32, 0.29), (0.02, -0.12, 0.24, 0.24), (0.50, 0.02, 0.21, 0.19), (-0.22, 0.12, 0.27, 0.25)):
        bmesh.ops.create_uvsphere(b, u_segments=28, v_segments=16, radius=r * u, matrix=Matrix.Translation((x * u, y * u * min(1, D / W * 1.6), z * u)) @ Matrix.Diagonal((1, min(1.0, D / W * 1.7), 1, 1)))
    for v in b.verts: v.co.z = max(v.co.z, 0.06 * u)
    me = bpy.data.meshes.new("_nube"); b.to_mesh(me); b.free(); o = bpy.data.objects.new("_nube", me); bpy.context.scene.collection.objects.link(o)     # esferas fundidas en una sola piel
    r = o.modifiers.new("r", 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = u * 0.022; s = o.modifiers.new("s", 'SMOOTH'); s.iterations = 9; s.factor = 0.5
    bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); b = bmesh.new(); b.from_mesh(ev)
    k = (H * 0.98 - H * 0.22) / max(v.co.z for v in b.verts); q._volcar(b, "cuerpo", Matrix.Translation((-0.04 * u, 0, H * 0.22)) @ Matrix.Diagonal((1, 1, min(k, 1.25), 1)))
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me); q.leds(frente(-W * 0.10, -D * 0.44, H * 0.40), 0, 0, 3, W * 0.09, W * 0.022, ("luz", "luz", "luz2"))

def _silueta_escudo(w, h, k=1.0):
    der = [(0, 0.50), (0.18, 0.44), (0.42, 0.40), (0.44, 0.10), (0.36, -0.16), (0.20, -0.36), (0, -0.50)]
    fino = [tuple(v) for v in _suave(der)]; return [(x * w * k, y * h * k) for x, y in fino] + [(-x * w * k, y * h * k) for x, y in reversed(fino[1:-1])]
def _suave(pts, n=6):
    P = [Vector(p) for p in pts]; out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for j in range(n): t = j / n; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]

def m_escudo(q, W, D, H, icono="check"):
    g = min(D * 0.34, W * 0.18); h = H * 0.90; f = frente(0, g / 2, H * 0.10 + h / 2); q.caja((0, 0, 0), (W * 0.62, D * 0.85, H * 0.13), "cuerpo2", 0.008); q.placa(frente(0, -D * 0.425, H * 0.065), 0, 0, W * 0.36, H * 0.022, 0.0015, "luz", 0.0)
    q.prisma(f, _silueta_escudo(W, h), g, "cuerpo", g * 0.28); q.prisma(f, _silueta_escudo(W, h, 0.86), 0.004, "metal", 0.001, g); q.prisma(f, _silueta_escudo(W, h, 0.80), 0.010, "acento", 0.004, g)
    if icono == "check": q.trazo(f, [(-W * 0.17, h * 0.03), (-W * 0.04, -h * 0.10), (W * 0.19, h * 0.15)], W * 0.095, "cuerpo", 0.006, g + 0.010)
    else: q.icono(f, icono, W * 0.46, "cuerpo", 0.006, g + 0.010, 0.10)

def m_cortafuegos(q, W, D, H):
    q.caja((0, 0, 0), (W, D, H * 0.10), "cuerpo2", 0.008); f0 = 5; hb = (H * 0.86) / f0; bw = W * 0.92 / 3
    for j in range(f0):
        x = -W * 0.46; largos = [bw] * 3 if j % 2 == 0 else [bw / 2, bw, bw, bw / 2]
        for i, l in enumerate(largos): q.caja((x + l / 2, D * 0.10, H * 0.10 + j * hb), (l * 0.94, D * 0.46, hb * 0.90), "acento" if (i * 2 + j) % 4 == 1 else "cuerpo", hb * 0.16); x += l
    q.caja((0, -D * 0.27, H * 0.10), (W * 0.94, D * 0.05, H * 0.84), "cristal", 0.003); q.caja((0, -D * 0.27, H * 0.935), (W * 0.96, D * 0.11, H * 0.045), "metal", 0.004); q.placa(frente(0, -D / 2, H * 0.05), 0, 0, W * 0.8, H * 0.022, 0.0015, "luz2", 0.0)

def m_boveda(q, W, D, H):
    s = min(W, H); [q.cil((x * W * 0.36, y * D * 0.36, 0), s * 0.07, H * 0.07, "oscuro", n=20) for x in (-1, 1) for y in (-1, 1)]; z = H * 0.05
    q.caja((0, 0, z), (W, D, H - z), "cuerpo", s * 0.10, 5); f = frente(-W * 0.05, -D / 2, z + (H - z) * 0.50); R = s * 0.35
    q.cil(f.p(0, 0, -0.002), R * 1.10, 0.010, "oscuro", f.N, 0.002); q.cil(f.p(0, 0, 0.004), R, 0.016, "metal", f.N, 0.005); q.cil(f.p(0, 0, 0.018), R * 0.74, 0.006, "acento", f.N, 0.002)
    for k in range(8): a = math.pi * k / 4; q.cil(f.p(R * 0.87 * math.cos(a), R * 0.87 * math.sin(a), 0.018), R * 0.055, 0.005, "oscuro", f.N, 0.001, n=12)
    q.aro(f.p(0, 0, 0.040), R * 0.44, R * 0.055, "metal", f.N); q.cil(f.p(0, 0, 0.022), R * 0.13, 0.024, "metal", f.N)
    for k in range(3): a = math.radians(90 + 120 * k); q.tubo([f.p(0, 0, 0.040), f.p(R * 0.44 * math.cos(a), R * 0.44 * math.sin(a), 0.040)], R * 0.042)
    for y in (-1, 1): q.tubo([f.p(-R * 1.12, y * R * 0.55, 0.006), f.p(-R * 1.12, y * R * 0.90, 0.006)], s * 0.028)
    q.leds(f, R * 1.18, R * 0.35, 3, 0, s * 0.022, ("luz_ok", "luz", "luz"), dy=-R * 0.30); q.ranuras(izquierda(-W / 2, 0, H * 0.55), 0, 0, D * 0.5, H * 0.26, 5); q.placa(arriba(0, 0, H), 0, 0, W * 0.66, D * 0.66, 0.004, "acento", 0.0015)

def m_portatil(q, W, D, H, ui="codigo"):
    b = 0.05 * W + 0.002; d = D * 0.72; q.caja((0, -D * 0.10, 0), (W, d, b), "metal", b * 0.36, 4); t = arriba(0, -D * 0.10, b); q.placa(t, 0, d * 0.13, W * 0.88, d * 0.52, 0.0012, "oscuro", 0.0, rc=0.004)
    for j in range(4):
        for i in range(11): q.placa(t, -W * 0.395 + i * W * 0.079, d * (0.325 - 0.13 * j), W * 0.062, d * 0.10, 0.0026, "cuerpo2" if (i, j) not in ((0, 0), (10, 2)) else "acento", 0.0006, z=0.0012, rc=0.002)
    q.placa(t, 0, -d * 0.31, W * 0.30, d * 0.22, 0.0010, "cuerpo2", 0.0, rc=0.004); y0 = -D * 0.10 + d * 0.48; ang = math.radians(14); pl = Plano((0, y0, b), (1, 0, 0), (0, math.sin(ang), math.cos(ang))); h = (H - b) / math.cos(ang)
    q.tubo([(-W * 0.4, y0, b), (W * 0.4, y0, b)], b * 0.42, "oscuro"); q.placa(pl, 0, h / 2, W, h, b * 0.6, "metal", 0.003, z=-b * 0.6, rc=W * 0.045); q.pantalla(pl.mover(0, h * 0.51), W * 0.955, h * 0.93, ui, g=0.002)

def m_movil(q, W, D, H, ui="chat"):
    q.caja((0, 0, 0), (W * 0.92, D, H * 0.09), "cuerpo2", 0.008); ang = math.radians(9); g = min(D * 0.26, W * 0.13); pl = Plano((0, -D * 0.10, H * 0.06), (1, 0, 0), (0, math.sin(ang), math.cos(ang))); h = H * 0.95; q.tubo([(0, D * 0.32, H * 0.05), (0, D * 0.14, H * 0.55)], W * 0.05)
    q.placa(pl, 0, h / 2, W, h, g, "metal", g * 0.3, z=-g / 2, rc=W * 0.16); q.placa(pl, 0, h / 2, W * 0.92, h * 0.955, 0.0015, "pantalla", 0.0005, z=g / 2, rc=W * 0.13)
    dibujar_ui(q, pl.mover(0, h * 0.49, g / 2 + 0.0015), W * 0.76, h * 0.66, ui); q.placa(pl, 0, h * 0.925, W * 0.24, h * 0.022, 0.001, "oscuro", 0.0, z=g / 2 + 0.0015)

def m_monitor(q, W, D, H, ui="barras"):
    q.caja((0, 0, 0), (W * 0.46, min(D, W * 0.4), H * 0.045), "metal", 0.005); q.tubo([(0, D * 0.10, H * 0.03), (0, D * 0.13, H * 0.45)], W * 0.035); h = min(H * 0.80, W * 0.80); g = max(0.012, W * 0.055)
    pl = Plano((0, D * 0.04, H - h / 2), (1, 0, 0), (0, 0.10, 1)); q.placa(pl, 0, 0, W, h, g, "cuerpo", g * 0.36, z=-g * 0.5, rc=W * 0.05); q.pantalla(pl.mover(0, 0, g * 0.5), W * 0.94, h * 0.91, ui, g=0.002); q.leds(pl.mover(0, 0, g * 0.5), W * 0.44, -h * 0.48, 1, 0, W * 0.008, ("luz_ok",))

def ventana(q, pl, w, h, ui="barras", claro=False, lateral=True):
    """Ventana de aplicacion centrada en el plano: marco con barra de titulo y tres puntos, menu lateral y dos tarjetas con su
    grafica. claro: cristal esmerilado con contenido oscuro y de color; si no, grafito con contenido luminoso."""
    s = min(w, h); g = s * 0.045; barra = s * 0.105; cuerpo, tinta, carta = ("cristal_v", "tinta", "carta_v") if claro else ("losa_v", "luz_blanca", "carta")
    q.placa(pl, 0, 0, w, h, g, cuerpo, g * 0.35, z=-g, rc=s * 0.05); q.placa(pl, 0, h / 2 - barra / 2 - s * 0.012, w - s * 0.024, barra, 0.0012, "barra_v", 0.0, rc=s * 0.035)
    for i, r in enumerate(("luz_mal", "luz_ambar", "luz_ok")): q.cil(pl.p(-w / 2 + s * (0.075 + 0.062 * i), h / 2 - barra / 2 - s * 0.012, 0.001), s * 0.019, 0.0012, r, pl.N, 0, n=16)
    x0 = -w / 2 + s * 0.05; ancho = w - s * 0.10; y1 = h / 2 - barra - s * 0.055; y0 = -h / 2 + s * 0.05
    if lateral:
        for i in range(5):
            y = y1 - s * (0.035 + 0.115 * i)
            if y < y0 + s * 0.03: break
            q.placa(pl, x0 + s * 0.035, y, s * 0.045, s * 0.045, 0.0012, "luz" if i == 0 else tinta, 0.0); q.placa(pl, x0 + s * 0.13, y, s * 0.10, s * 0.022, 0.0010, tinta, 0.0)
        x0 += s * 0.23; ancho -= s * 0.23
    alto = y1 - y0; hs = [alto] if alto < ancho * 0.75 else [alto * 0.60, alto * 0.34]; y = y1
    for i, hh in enumerate(hs):
        cen = pl.mover(x0 + ancho / 2, y - hh / 2, 0.0); q.placa(cen, 0, 0, ancho, hh, 0.0022, carta, 0.0006, rc=s * 0.035)
        dibujar_ui(q, cen.mover(0, 0, 0.0022), ancho * 0.82, hh * 0.76, ui if i == 0 else "lista2", tinta); y -= hh + alto * 0.06

def m_ventana(q, W, D, H, ui="barras"):
    """Ventana que flota sobre la losa, algo echada hacia atras, con una tarjeta de cristal delante a la derecha."""
    w = max(W, D) * 1.22; h = H * 0.90; pl = Plano((0, D * 0.12, H * 0.10 + h / 2), (1, 0, 0), (0, 0.07, 1)); ventana(q, pl, w, h, ui)
    a = w * 0.42; c = Plano((w * 0.36, -D * 0.26, H * 0.12 + a * 0.36), (1, 0, 0), (0, 0.04, 1)); ventana(q, c, a, a * 0.72, "ok", claro=True, lateral=False)
    q.placa(arriba(0, D * 0.12, 0), 0, 0, w * 0.62, 0.016, 0.004, "luz", 0.0, rc=0.007)

def m_conector(q, W, D, H):
    """Enchufe redondo que mira al frente, con anillo de metal y luz."""
    R = min(W, H) / 2; c = Vector((0, D / 2, H / 2)); q.cil(c, R, D * 0.55, "cuerpo", (0, -1, 0), R * 0.18); f = frente(0, -D * 0.05, H / 2)
    q.aro(f.p(0, 0, 0), R * 0.80, R * 0.13, "metal", f.N); q.cil(f.p(0, 0, -0.001), R * 0.70, D * 0.12, "acento", f.N, R * 0.08); q.aro(f.p(0, 0, D * 0.12), R * 0.46, R * 0.07, "luz_blanca", f.N, n=32, m=8); q.cil(f.p(0, 0, D * 0.10), R * 0.24, D * 0.22, "metal", f.N, R * 0.05, n=24)
ROLES.update({"cristal_v": ("esmerilado", "blanco"), "losa_v": ("plastico", "gris_oscuro"), "barra_v": ("plastico", "negro"), "carta": ("pantalla", "gris_oscuro"),
              "carta_v": ("plastico", "blanco"), "tinta": ("plastico", "gris"), "luz_ambar": ("luz", "amarillo"), "losa": ("plastico", "gris_oscuro"), "filo_losa": ("plastico", "gris")})

def _ficha(q, W, D, H, lineas, sello):
    q.caja((0, 0, 0), (W * 0.80, D, H * 0.10), "cuerpo2", 0.008); g = min(0.022, W * 0.11); h = H * 0.95; ang = math.radians(7); pl = Plano((0, 0, H * 0.06), (1, 0, 0), (0, math.sin(ang), math.cos(ang))).mover(0, h / 2); e = W * 0.24
    sil = [p for p in _rect_red(0, 0, W, h, W * 0.09) if not (p[0] > W / 2 - e and p[1] > h / 2 - e)]; i = max(range(len(sil)), key=lambda k: sil[k][0] * 2 + sil[k][1]); sil[i + 1:i + 1] = [(W / 2, h / 2 - e), (W / 2 - e, h / 2)]
    q.prisma(pl, _limpio(sil), g, "cuerpo", g * 0.2, -g / 2); q.prisma(pl, [(W / 2 - e, h / 2), (W / 2 - e, h / 2 - e), (W / 2, h / 2 - e)], g * 0.55, "acento", 0.001, -g / 2 + 0.001)
    q.placa(pl, -W * 0.12, h * 0.36, W * 0.52, h * 0.085, 0.003, "acento", 0.001, z=g / 2)
    for k in range(lineas): q.placa(pl, -W * (0.02 + 0.07 * (k % 2)), h * (0.19 - 0.125 * k), W * (0.74 - 0.14 * (k % 2)), h * 0.045, 0.002, "oscuro" if k == 0 else "cuerpo2", 0.0, z=g / 2)
    if sello: c = pl.p(W * 0.20, -h * 0.27, g / 2); q.cil(c, W * 0.215, 0.010, "luz_ok", pl.N, 0.003); q.trazo(pl.mover(W * 0.20, -h * 0.27, g / 2 + 0.010), [(-W * 0.10, 0), (-W * 0.03, -W * 0.075), (W * 0.105, W * 0.085)], W * 0.05, "cuerpo", 0.003)

def m_documento(q, W, D, H): _ficha(q, W, D, H, 5, False)
def m_ticket(q, W, D, H): _ficha(q, W, D, H, 2, True)

def m_correo(q, W, D, H):
    q.caja((0, 0, 0), (W * 0.62, D, H * 0.12), "cuerpo2", 0.008); g = min(D * 0.45, W * 0.15); h = min(H * 0.84, W * 0.70); f = frente(0, -g / 2, H - h / 2 - 0.004); q.caja((0, 0, H - h - 0.004), (W, g, h), "cuerpo", g * 0.30, 4); k = W * 0.045
    q.trazo(f, [(-W * 0.44, h * 0.40), (0, -h * 0.04), (W * 0.44, h * 0.40)], k, "acento", 0.005, 0.0); q.trazo(f, [(-W * 0.44, -h * 0.40), (-W * 0.13, h * 0.02)], k * 0.6, "cuerpo2", 0.003); q.trazo(f, [(W * 0.44, -h * 0.40), (W * 0.13, h * 0.02)], k * 0.6, "cuerpo2", 0.003)
    q.esfera((W * 0.46, -g * 0.35, H - 0.012), W * 0.085, "luz2", n=24)

def m_archivador(q, W, D, H):
    s = min(W, D); z = _zocalo(q, W, D); q.caja((0, 0, z), (W, D, H - z), "cuerpo", s * 0.07, 4); f = frente(0, -D / 2, z); n = 3; h = (H - z) * 0.92 / n
    for i in range(n):
        y = (H - z) * 0.04 + h * (i + 0.5); sale = 0.030 if i == 1 else 0.008; q.placa(f, 0, y, W * 0.86, h * 0.88, sale, "acento" if i == 1 else "cuerpo2", 0.003, rc=s * 0.05); p = f.mover(0, y, sale)
        q.tubo([p.p(-W * 0.17, -h * 0.16, 0.002), p.p(-W * 0.15, -h * 0.16, 0.013), p.p(W * 0.15, -h * 0.16, 0.013), p.p(W * 0.17, -h * 0.16, 0.002)], s * 0.018); q.placa(p, 0, h * 0.17, W * 0.34, h * 0.22, 0.002, "cuerpo", 0.0); q.placa(p, 0, h * 0.17, W * 0.22, h * 0.05, 0.001, "oscuro", 0.0, z=0.002)
    for k in range(4): q.caja((-W * 0.27 + k * W * 0.13, 0, H - 0.004), (W * 0.085, D * 0.55, H * 0.10 * (1.0 + 0.35 * (k % 2))), ("acento", "cuerpo2", "luz2", "cuerpo")[k] if k != 2 else "acento", 0.004)

def m_persona(q, W, D, H):
    s = min(W, D); q.cil((0, 0, 0), s * 0.46, H * 0.05, "cuerpo2"); q.aro((0, 0, H * 0.052), s * 0.41, s * 0.016, "luz"); z = H * 0.05
    q.torno([(0, 0), (s * 0.22, 0), (s * 0.24, H * 0.02), (s * 0.27, H * 0.22), (s * 0.35, H * 0.42), (s * 0.36, H * 0.50), (s * 0.31, H * 0.565), (s * 0.14, H * 0.61), (0, H * 0.615)], "acento", (0, 0, z)); q.cil((0, 0, H * 0.63), s * 0.09, H * 0.07, "cuerpo"); q.esfera((0, 0, H * 0.82), min(s * 0.27, H * 0.18), "cuerpo")

def m_aprobacion(q, W, D, H):
    s = min(W, D); z = _zocalo(q, W, D); b = H * 0.42; q.caja((0, 0, z), (W, D, b), "cuerpo", s * 0.10, 5); zt = z + b; q.cil((0, 0, zt - 0.002), s * 0.37, H * 0.07, "metal", bisel=0.004); q.aro((0, 0, zt + H * 0.07), s * 0.33, s * 0.022, "luz"); R = s * 0.29; h = H - zt - H * 0.05
    q.torno([(0, 0), (R, 0), (R, h * 0.42), (R * 0.95, h * 0.62), (R * 0.80, h * 0.80), (R * 0.45, h * 0.95), (0, h)], "acento", (0, 0, zt + H * 0.05)); f = frente(0, -D / 2, z + b * 0.5)
    q.placa(f, 0, 0, W * 0.62, b * 0.46, 0.004, "pantalla", 0.001); q.trazo(f, [(-W * 0.20, 0), (-W * 0.16, -b * 0.09), (-W * 0.09, b * 0.10)], b * 0.07, "luz_ok", 0.001, 0.004); q.placa(f, W * 0.08, 0, W * 0.24, b * 0.09, 0.001, "luz_blanca", 0.0, z=0.004)

def _engranaje(R, n, k=0.20):
    pts = []
    for i in range(n):
        for da, r in ((0.0, R * (1 - k)), (0.22, R * (1 - k)), (0.32, R), (0.68, R), (0.78, R * (1 - k))): a = 2 * math.pi * (i + da) / n; pts.append((r * math.cos(a), r * math.sin(a)))
    return pts
def m_proceso(q, W, D, H):
    s = min(W, H); z = _zocalo(q, W, D); q.caja((0, 0, z), (W, D, H * 0.93 - z), "cuerpo", min(W, D) * 0.10, 5); f = frente(0, -D / 2, H * 0.48); q.placa(f, 0, 0, W * 0.82, H * 0.72, 0.004, "oscuro", 0.001, rc=s * 0.09)
    for x, y, R, n, rol in ((-W * 0.12, -H * 0.06, s * 0.25, 10, "acento"), (W * 0.20, H * 0.16, s * 0.165, 7, "metal")): p = f.mover(x, y, 0.004); q.prisma(p, _engranaje(R, n), 0.014, rol, 0.003); q.cil(p.p(0, 0, 0.012), R * 0.46, 0.006, "cuerpo2", f.N, 0.002); q.cil(p.p(0, 0, 0.016), R * 0.18, 0.008, "metal", f.N, 0.002)
    q.caja((0, 0, H * 0.92), (W * 0.90, D * 0.90, H * 0.08), "acento", 0.010); q.ranuras(izquierda(-W / 2, 0, H * 0.52), 0, 0, D * 0.55, H * 0.40, 6); q.leds(f, -W * 0.30, H * 0.26, 3, W * 0.075, s * 0.022, ("luz_ok", "luz", "luz2"))

def m_buscador(q, W, D, H):
    for i in range(3): q.caja((W * 0.02 * (i - 1), D * 0.02 * (1 - i), i * H * 0.065), (W * 0.92, D * 0.86, H * 0.055), ("cuerpo2", "cuerpo", "cuerpo")[i], 0.005)
    t = arriba(0, 0, H * 0.186)
    for k in range(4): q.placa(t, -W * 0.10, D * (0.27 - 0.17 * k), W * (0.60 - 0.12 * (k % 2)), D * 0.055, 0.0012, "acento" if k == 0 else "oscuro", 0.0)
    R = min(W, H) * 0.31; c = Vector((W * 0.05, 0, H - R * 1.12)); eje = Vector((-0.38, -0.92, 0.12)).normalized(); q.aro(c, R, R * 0.13, "acento", eje); q.aro(c + eje * R * 0.10, R * 0.93, R * 0.03, "metal", eje); q.torno([(0, -R * 0.10), (R * 0.55, -R * 0.075), (R * 0.93, 0), (R * 0.55, R * 0.075), (0, R * 0.10)], "cristal", c, eje)
    u = eje.cross(Vector((0, 0, 1))).normalized(); v = eje.cross(u).normalized() * -1; v = v if v.z > 0 else -v; d = (-v * 0.86 - u * 0.5).normalized(); q.tubo([c + d * R * 1.10, c + d * R * 1.40], R * 0.10); q.tubo([c + d * R * 1.38, c + d * min(R * 2.35, (c.z - H * 0.21) / max(0.2, -d.z))], R * 0.17, "oscuro")

def m_coste(q, W, D, H):
    s = min(W, D); R = s * 0.245; h = R * 0.26
    for (x, y), n in (((-0.24, 0.16), 6), ((0.25, 0.20), 4), ((0.02, -0.24), 3)):
        n = max(2, round(n * H / (6 * h))) if n == 6 else max(2, round(n * H / (6 * h)))
        for i in range(n): q.cil((x * W + math.sin(i * 2.3) * R * 0.04, y * D + math.cos(i * 1.7) * R * 0.04, i * h), R, h * 0.93, "acento" if i % 3 == 2 else "metal", bisel=h * 0.22)
        t = arriba(x * W, y * D, n * h - h * 0.07); q.aro(t.p(0, 0, 0.0005), R * 0.80, R * 0.035, "metal"); q.texto(t, "$", R * 0.90, R, "oscuro", 0.002)

def m_alerta(q, W, D, H):
    s = min(W, D); b = H * 0.26; q.cil((0, 0, 0), s * 0.47, b * 0.45, "oscuro"); q.cil((0, 0, b * 0.35), s * 0.44, b * 0.65, "cuerpo", bisel=s * 0.04); q.aro((0, 0, b), s * 0.365, s * 0.026, "metal"); R = s * 0.34; h = H - b
    q.torno([(R, 0), (R, h * 0.45), (R * 0.93, h * 0.68), (R * 0.72, h * 0.87), (R * 0.38, h * 0.97), (0, h)], "domo", (0, 0, b)); q.cil((0, 0, b), R * 0.55, h * 0.10, "metal"); q.torno([(0, 0), (R * 0.36, 0), (R * 0.40, h * 0.30), (R * 0.26, h * 0.52), (0, h * 0.60)], "luz_mal", (0, 0, b + h * 0.10), n=24)
    for k in range(4): a = math.radians(-120 + 20 * k); q.esfera((math.cos(a) * s * 0.437, math.sin(a) * s * 0.437, b * 0.68), s * 0.024, "luz_mal" if k % 2 else "luz_blanca", n=12)
ROLES["domo"] = ("cristal", "rojo")

def m_reloj(q, W, D, H):
    R = min(W, H * 0.92) / 2; g = min(D * 0.5, R * 0.5); c = Vector((0, 0, H - R)); q.caja((0, 0, 0), (W * 0.6, D, H * 0.09), "cuerpo2", 0.008); f = frente(0, -g / 2, H - R); q.cil(c + Vector((0, g / 2, 0)), R, g, "cuerpo", (0, -1, 0), g * 0.25); q.aro(f.p(0, 0, 0), R * 0.86, R * 0.055, "acento", f.N); q.cil(f.p(0, 0, -0.002), R * 0.80, 0.004, "pantalla", f.N, 0)
    for k in range(12): a = math.pi * k / 6; q.trazo(f, [(R * r * math.cos(a), R * r * math.sin(a)) for r in (0.62, 0.71)], R * (0.055 if k % 3 == 0 else 0.03), "luz_blanca", 0.001, 0.002)
    q.trazo(f, [(0, 0), (0, R * 0.50)], R * 0.065, "luz_blanca", 0.002, 0.003); q.trazo(f, [(0, 0), (R * 0.34, R * 0.10)], R * 0.075, "luz", 0.002, 0.003); q.cil(f.p(0, 0, 0.003), R * 0.07, 0.005, "luz2", f.N, 0.001, n=20)

def insignia(nombre, simbolo, color, r, dere, arr, col_):
    """Ficha redonda de radio r, centrada en el origen y de cara a la camara, con el simbolo en relieve (efectos de estado)."""
    q = Maqueta(); pl = Plano((0, 0, 0), dere, arr); g = r * 0.30; q.cil(pl.p(0, 0, -g), r, g, "cuerpo", pl.N, g * 0.38, n=56); q.cil(pl.p(0, 0, -g * 0.2), r * 0.84, g * 0.38, "acento", pl.N, g * 0.12, n=56)
    z = g * 0.18; a = r * 0.17; L = "cuerpo"
    if simbolo == "check": q.trazo(pl, [(-r * 0.38, r * 0.0), (-r * 0.10, -r * 0.28), (r * 0.40, r * 0.30)], a, L, r * 0.10, z)
    elif simbolo == "equis": [q.trazo(pl, [(-r * 0.29, -r * 0.29 * s), (r * 0.29, r * 0.29 * s)], a, L, r * 0.10, z + (0.0002 if s > 0 else 0)) for s in (1, -1)]
    elif simbolo == "alerta": q.trazo(pl, [(0, r * 0.42), (0, -r * 0.08)], a, L, r * 0.10, z); q.cil(pl.p(0, -r * 0.38, z), a * 0.62, r * 0.10, L, pl.N, 0, n=20)
    elif simbolo == "rayo": q.prisma(pl, [(x * r * 1.15, y * r * 1.15) for x, y in ((0.10, 0.50), (-0.30, -0.06), (-0.03, -0.06), (-0.10, -0.50), (0.30, 0.08), (0.03, 0.08))], r * 0.12, L, r * 0.02, z)
    elif simbolo == "reloj": q.trazo(pl, [(0, r * 0.44), (0, 0), (r * 0.28, -r * 0.14)], a * 0.85, L, r * 0.10, z)
    return q.objeto(nombre, color, Matrix(), col_)

def cartel(nombre, P0, pie, s, dere, arr, vista, color, col_, icono=None, texto=None):
    """Letrero del componente, de cara a la camara: placa blanca fina con el canto de metal, el simbolo en relieve del
    acento y un poste cilindrico. Sustituye al marco negro grueso de los adornos."""
    q = Maqueta(); pl = Plano(P0, dere, arr); w = s
    if texto: w = max(s, min(s * 1.75, T.ancho_texto(texto) * s * 0.40 + s * 0.42)); h = s * 0.62
    else: h = s * 0.92
    q.tubo([pie, P0 - Vector((0, 0, h * 0.40))], s * 0.032); q.cil(pie, s * 0.085, s * 0.030, "metal", bisel=0.001, n=24); g = s * 0.075
    q.placa(pl, 0, 0, w, h, g, "metal", g * 0.3, z=-g, rc=h * 0.26); fondo, tinta = T.TEMA.get("letrero") or ("cuerpo", "acento"); q.placa(pl, 0, 0, w * 0.955, h * 0.93, g * 0.35, fondo, g * 0.12, z=-g * 0.1, rc=h * 0.23)
    if texto: q.texto(pl, texto, h * 0.44, w * 0.80, tinta, s * 0.022, g * 0.25)
    else: q.icono(pl, icono or "chip", h * 0.72, tinta, s * 0.022, g * 0.25, 0.095)
    return q.objeto(nombre, color, Matrix(), col_)

# ================================================================ punto de entrada
def construir(p, modelo, nombre, col_, adornos=()):
    """Objeto del componente 'modelo' con el sitio, la caja y el color de la pieza p. Los adornos de la pieza dan el tipo de
    grafico de su pantalla y el simbolo de su placa; el resto del detalle lo trae el modelo."""
    import componentes_cat as CC
    W, D, H = CC.medidas(p); q = Maqueta(); ico = next((a.get("icono") for a in adornos if a.get("icono") and a["icono"] != "ninguno" and a["tipo"] in ("pantalla", "icono")), None)
    kw = {}
    if modelo in ("portatil", "movil", "monitor", "ventana"):
        kw["ui"] = {"check": "ok", "traza": "lista", "grafica": "linea", "documento": "lista"}.get(ico, ico) or {"portatil": "codigo", "movil": "chat"}.get(modelo) or ("lista", "barras", "linea", "donut")[sum(map(ord, p["id"])) % 4]
    elif modelo in ("funcion", "escudo") and ico: kw["icono"] = ico
    globals()["m_" + modelo](q, W, D, H, **kw)
    M = T.matriz_pieza(p)
    if modelo == "conector" and (p.get("rot_x") or p.get("rot_y")): M = Matrix.Translation((p["x"], p["y"], p["z"] - H / 2))     # siempre de frente
    return q.objeto(nombre, acento_de(p), M, col_)
