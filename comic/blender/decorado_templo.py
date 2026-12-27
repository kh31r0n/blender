# DECORADO: ATRIO DEL TEMPLO (estilo remake) con piezas LDraw reales e instancias de Geometry Nodes (decorados_biblicos).
# Planta (en BU; 1 stud = 0,8): Jesus en el origen mirando a +Y, los fariseos delante (y ~ 6) y la multitud alrededor.
#   +Y (detras de los fariseos): escalinata y fachada del santuario con columnas y puertas doradas.
#   -Y (detras de Jesus):        muro alto de sillares con pilastras y ventanas oscuras.
#   +-X:                         porticos (columnata con viga) delante de un muro.
# Suelo de losas (tiles) claras. La figura pisa en z = SUELO_Z.
# Prueba: blender -b --factory-startup -P decorado_templo.py -- --prueba --salida DIR
import bpy, math, random, os, sys, json, time
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path: sys.path.insert(0, AQUI)
import minifig as MF
import decorados_biblicos as DB

R = math.radians
LDU = MF.LDU; STUD = DB.STUD; PLACA = DB.PLACA; LADRILLO = DB.LADRILLO
SUELO_Z = PLACA                                     # cara de arriba de las losas
LADRILLOS_1 = {1: "3005", 2: "3004", 3: "3622", 4: "3010", 6: "3009", 8: "3008"}
PIEDRA = (19,) * 9 + (28,)                         # sillares: tan con un 10 % de tan oscuro
LOSAS = (19,) * 8 + (28, 28, 71)
ORO = 297

def _medida_x(pid):
    sx, sy = DB.medidas(pid); return sx, sy

def hilera(inst, eje, fijo, a0, n, z_top, rnd, colores=PIEDRA, desfase=0, huecos=(), color=None):
    """Una hilera de ladrillos 1xN a lo largo de 'eje' ('x' o 'y') desde el stud a0, n studs, con la cara de arriba en
    z_top. 'fijo' es la coordenada (BU) del centro del muro en el otro eje. 'huecos': studs (relativos) vacios."""
    i = 0; huecos = set(huecos)
    largos = [8, 6, 4, 3, 2, 1]
    primero = True
    while i < n:
        if i in huecos: i += 1; continue
        libre = 0
        while i + libre < n and (i + libre) not in huecos: libre += 1
        if primero and desfase: cand = [min(desfase, libre)]
        else: cand = [l for l in largos if l <= libre]
        l = cand[0] if not (len(cand) > 1 and rnd.random() < 0.25) else cand[1]
        primero = False
        pid = LADRILLOS_1[l if l in LADRILLOS_1 else 1]; sx, sy = DB.medidas(pid)
        c = (a0 + i + l / 2.0) * STUD
        rz = 0.0 if ((eje == "x") == (sx >= sy)) else R(90)
        pos = (c, fijo, z_top) if eje == "x" else (fijo, c, z_top)
        inst.poner(pid, color if color is not None else rnd.choice(colores), pos, rz=rz)
        i += l

def muro(inst, eje, fijo, a0, n, z0, filas, rnd, colores=PIEDRA, huecos=None, color=None):
    """Muro de 1 stud de grueso a matajunta. huecos: dict fila -> set de studs vacios."""
    for f in range(filas):
        hilera(inst, eje, fijo, a0, n, z0 + (f + 1) * LADRILLO, rnd, colores, desfase=(2 if f % 2 else 0),
               huecos=(huecos or {}).get(f, ()), color=color)

def columna(inst, x, y, z0, alto, color=19, capitel=True):
    """Columna de ladrillos redondos 2x2 (3941) con basa y capitel de placa 2x2."""
    inst.poner("3022", color, (x, y, z0 + PLACA))
    for k in range(alto): inst.poner("3941", color, (x, y, z0 + PLACA + (k + 1) * LADRILLO))
    if capitel:
        inst.poner("3022", color, (x, y, z0 + PLACA + alto * LADRILLO + PLACA))
        inst.poner("3031", color, (x, y, z0 + PLACA + alto * LADRILLO + 2 * PLACA))
    return z0 + PLACA + alto * LADRILLO + (2 * PLACA if capitel else 0)

def losas(inst, x0, y0, nx, ny, z_top, rnd):
    """Suelo de tiles 2x4 y 2x2 en celdas de 2 studs, colores de piedra."""
    celdas = {(i, j) for i in range(nx // 2) for j in range(ny // 2)}
    for (i, j, w, h) in DB.rectangulos(celdas, [(1, 1), (1, 2)], rnd):
        pid = "3068b" if (w, h) == (1, 1) else "87079"; sx, sy = DB.medidas(pid)
        rz = 0.0 if (sx >= sy) == (w >= h) else R(90)
        inst.poner(pid, rnd.choice(LOSAS), (x0 + (i + w / 2) * 2 * STUD, y0 + (j + h / 2) * 2 * STUD, z_top), rz=rz)

def escalinata(inst, x0, nx, y0, escalones, fondo, rnd, z0=0.0):
    """Escalones de 1 ladrillo de alto y 'fondo' studs, subiendo hacia +Y desde y0 (stud): tabica de ladrillos y huella
    de tiles. Devuelve (y del ultimo escalon en BU, z de arriba)."""
    for k in range(escalones):
        yk = y0 + k * fondo; zk = z0 + (k + 1) * LADRILLO
        hilera(inst, "x", (yk + 0.5) * STUD, x0, nx, zk, rnd, colores=(19, 19, 28))
        celdas = {(i, j) for i in range(nx // 2) for j in range(max(1, (fondo - 1) // 2))}
        for (i, j, w, h) in DB.rectangulos(celdas, [(1, 1), (1, 2)], rnd):
            pid = "3068b" if (w, h) == (1, 1) else "87079"; sx, sy = DB.medidas(pid)
            rz = 0.0 if (sx >= sy) == (w >= h) else R(90)
            inst.poner(pid, rnd.choice((19, 19, 28)), ((x0 + (i + w / 2) * 2) * STUD, (yk + 1 + (j + h / 2) * 2) * STUD, zk + PLACA), rz=rz)
    return (y0 + escalones * fondo) * STUD, z0 + escalones * LADRILLO + PLACA

def escenario_atrio(semilla=5, ancho=104, sur=-34, norte=62):
    """Construye el atrio. Devuelve dict(coleccion, sitios, limites, obstaculos)."""
    rnd = random.Random(semilla); inst = DB.Instancias("Decorado atrio")
    x0 = -ancho // 2
    losas(inst, x0 * STUD, sur * STUD, ancho, norte - sur, SUELO_Z, rnd)
    # --- muro sur (detras de Jesus): 34 hileras, pilastras cada 8 studs y ventanas altas oscuras
    filas_sur = 34; huecos = {}
    ventanas = [i for i in range(4, ancho - 4, 8)]
    for f in range(18, 26):
        huecos[f] = {v + d for v in ventanas for d in (0, 1)}
    ys = (sur - 0.5) * STUD
    muro(inst, "x", ys, x0, ancho, SUELO_Z - PLACA, filas_sur, rnd, huecos=huecos)
    muro(inst, "x", ys - STUD, x0, ancho, SUELO_Z - PLACA, filas_sur, rnd, color=0)          # fondo oscuro de las ventanas
    for v in ventanas:                                                                        # dintel de las ventanas
        for d in (0, 1): inst.poner("3005", 28, ((x0 + v + d + 0.5) * STUD, ys, SUELO_Z - PLACA + 27 * LADRILLO))
    for k in range(ancho // 8 + 1):                                                           # pilastras 2x2
        px = (x0 + k * 8) * STUD; py = ys + 1.5 * STUD
        for f in range(filas_sur): inst.poner("3003", 19, (px, py, SUELO_Z - PLACA + (f + 1) * LADRILLO))
    # cornisa
    hilera(inst, "x", ys + STUD, x0, ancho, SUELO_Z - PLACA + filas_sur * LADRILLO + PLACA, rnd, color=28)
    # --- porticos este y oeste: columnata (cada 6 studs) + viga + muro detras
    filas_lado = 26
    for lado in (-1, 1):
        xm = lado * (ancho / 2 - 0.5) * STUD
        huecos_l = {f: set(range(norte - sur)) for f in ()}
        muro(inst, "y", xm, sur, norte - sur, SUELO_Z - PLACA, filas_lado, rnd)
        xc = lado * (ancho / 2 - 7) * STUD
        ztop = SUELO_Z
        for k in range(sur + 3, norte - 2, 6):
            ztop = columna(inst, xc, (k + 0.5) * STUD, SUELO_Z - PLACA, 14)
        for fila in range(2):                                                  # viga sobre las columnas
            hilera(inst, "y", xc, sur, norte - sur, ztop + (fila + 1) * LADRILLO, rnd, color=19)
        for f in range(3):                                                     # techo del portico: placas
            hilera(inst, "y", xc + lado * (f + 1) * STUD, sur, norte - sur, ztop + 2 * LADRILLO, rnd, colores=(28,))
    # --- norte: escalinata y fachada del santuario
    nx_fach = 56; xf = -nx_fach // 2
    y_esc, z_esc = escalinata(inst, xf, nx_fach, norte - 22, 6, 3, rnd, z0=SUELO_Z - PLACA)
    yf = y_esc + 0.5 * STUD
    filas_fach = 40
    puerta = set(range(nx_fach // 2 - 5, nx_fach // 2 + 5))
    huecos_f = {f: puerta for f in range(0, 22)}
    muro(inst, "x", yf + STUD, xf, nx_fach, z_esc - PLACA, filas_fach, rnd, colores=(15,) * 5 + (19,), huecos=huecos_f)
    for f in range(22):                                                        # puertas doradas (al fondo del vano)
        hilera(inst, "x", yf + 2 * STUD, xf + nx_fach // 2 - 5, 10, z_esc - PLACA + (f + 1) * LADRILLO, rnd, colores=(ORO,), color=ORO)
    for k in range(-3, 4):                                                     # columnas de la fachada
        if k == 0: continue
        columna(inst, (k * 7 + (0.5 if k > 0 else -0.5)) * STUD, yf - 1.0 * STUD, z_esc - PLACA, 30, color=15)
    hilera(inst, "x", yf - STUD, xf, nx_fach, z_esc - PLACA + 31 * LADRILLO + 3 * PLACA, rnd, colores=(15,), color=15)
    # muros bajos que cierran el norte a los lados de la fachada
    for lado in (-1, 1):
        a = x0 if lado < 0 else nx_fach // 2
        n = (ancho // 2 - nx_fach // 2)
        muro(inst, "x", (norte - 22 - 0.5) * STUD, a, n, SUELO_Z - PLACA, 22, rnd)
    n = inst.crear()
    limites = dict(x0=x0 * STUD, x1=(x0 + ancho) * STUD, y0=sur * STUD, y1=norte * STUD)
    return dict(coleccion=inst.col, piezas=n, limites=limites, suelo=SUELO_Z,
                fachada_y=(norte - 22) * STUD, muro_sur_y=ys, portico_x=(ancho / 2 - 7) * STUD)

# ------------------------------------------------------------------ prueba
def prueba(salida):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    t = time.time(); d = escenario_atrio()
    luz = DB.Luz(sc); v = luz.valores("dia", -35.0); nt = luz.w.node_tree
    nt.nodes["Cielo"].sun_elevation = v["elev"]; nt.nodes["Cielo"].sun_rotation = v["rot"]
    nt.nodes["Fondo cielo"].inputs[1].default_value = v["cielo"]; nt.nodes["Noche"].inputs[0].default_value = 0.0
    luz.sol.data.energy = v["energia"]; luz.sol.data.color = v["color"]; luz.sol.rotation_euler = (v["rx"], 0, v["rz"])
    class C:
        def put(self, idb, ruta, i, f, v):
            obj = idb; partes = ruta.split(".")
            try:
                if ruta.startswith('nodes['):
                    nombre = ruta.split('"')[1]; resto = ruta.split('"]', 1)[1].lstrip(".")
                    obj = idb.nodes[nombre]
                    for p in resto.split(".")[:-1]:
                        if p.startswith("inputs["): obj = obj.inputs[int(p[7:-1])]
                        else: obj = getattr(obj, p)
                    attr = resto.split(".")[-1]
                    setattr(obj, attr, v) if attr != "default_value" else setattr(obj, "default_value", v)
                else:
                    a = getattr(idb, ruta)
                    if hasattr(a, "__len__") and not isinstance(a, str): a[i] = v
                    else: setattr(idb, ruta, v)
            except Exception as e: print("luz", ruta, e)
    import gp_base as GB
    sc.render.engine = 'CYCLES'; GB.gpu_cycles(sc); sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 576
    cd = bpy.data.cameras.new("cam"); cd.lens = 28; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    os.makedirs(salida, exist_ok=True)
    for nombre, pos, obj in (("desde_jesus", (0, -3, 3.2), (0, 30, 9)), ("desde_fariseos", (0, 9, 3.2), (0, -30, 9)),
                             ("general", (-30, -24, 26), (0, 8, 0)), ("lateral", (22, 2, 4), (-30, 0, 6))):
        cam.location = pos; cam.rotation_euler = (Vector(obj) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(salida, f"atrio_{nombre}.png"); bpy.ops.render.render(write_still=True)
    print("PRUEBA", json.dumps(dict(piezas=d["piezas"], s=round(time.time() - t, 1), limites=d["limites"])))

if __name__ == "__main__" and "--prueba" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    prueba(a[a.index("--salida") + 1])
