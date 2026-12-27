"""Las miniaturas de la web: una por estilo y una por cuento ya escrito.

    blender -b --factory-startup -P miniaturas.py -- <biblioteca> <carpeta de imágenes de la web> [menores|mayores|gigantes]
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuento import *
from sitio import coloca
import sitio_gigantes as SG

CO, AO = 72, 60   # celda de un objeto, con sitio para su sombra; igual en `lamina` de cuentos.js; su origen queda 8 por encima del borde de abajo


def guarda(sc, ruta, cal=84):
    r = sc.render; r.image_settings.file_format = "WEBP"; r.image_settings.color_mode = "RGBA" if r.film_transparent else "RGB"; r.image_settings.quality = cal; r.filepath = ruta; os.makedirs(os.path.dirname(ruta), exist_ok=True); bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)


bib, web = sys.argv[sys.argv.index("--") + 1:][:2]; cuales = sys.argv[-1] if sys.argv[-1] in ("menores", "mayores", "gigantes") else ""


def menores():
    yo = dict(genero="nina", piel="trigueña", peinado="coletas", ropa="vestido"); el = dict(genero="nino", piel="morena", peinado="rizado", ropa="overol"); A = lambda q, p, x, e=False: dict(quien=q, pose=p, x=x, y=-10, espejo=e)
    def mini(ruta, prota, est, esc, act, ob=None):
        sc, pon = pagina(dict(escenario=esc, actores=act, objeto=ob and dict(id=ob[0], x=ob[1], y=ob[2])), prota, est, "gratis"); pon(.12); sc.render.resolution_x, sc.render.resolution_y = 640, 480; guarda(sc, ruta, 80)
    from cuentos_laminas import miniatura
    miniatura(web, guarda)
    for est in ESTILOS:
        if est != "cuaderno": mini(f"{web}/estilo-{est}.webp", yo, est, "jardin", [A("protagonista", "feliz", -46), A("perro", "feliz", 46, True)])
    for i, (n, *q) in enumerate((("ultimo-pan", "panaderia", [A("protagonista", "habla", -46), A("panadero", "feliz", 46, True)], ("pan", 0, -22)), ("florero-azul", "cocina", [A("protagonista", "piensa", -46), A("perro", "piensa", 46, True)], ("pedazos", 0, -22)), ("cometa-de-nico", "colina", [A("protagonista", "feliz", -46), A("amigo", "feliz", 46, True)], ("cometa", 34, 104)), ("pia-no-vuela", "bosque", [A("protagonista", "ofrece", -46), A("pajarita", "triste", 46, True)]), ("la-semilla", "jardin", [A("protagonista", "feliz", -46), A("hermanita", "feliz", 46, True)], ("planta", 0, -22)), ("gracias-canasta", "cuarto", [A("protagonista", "piensa", -46), A("abuela", "ofrece", 46, True)]))):
        mini(f"{web}/listo-{n}.webp", (yo, el)[i % 2], ("anime", "papel", "acuarela")[i % 3], *q)
    # la imagen al compartir el enlace: 1200 × 630, recortada de una página
    sc, pon = pagina(dict(escenario="jardin", actores=[A("protagonista", "feliz", -46), A("perro", "feliz", 46, True)], objeto=dict(id="libro", x=0, y=-22)), yo, "anime", "gratis"); pon(.12); r = sc.render; r.resolution_x, r.resolution_y = 1200, 900
    r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, 8 / 900, 638 / 900; r.image_settings.file_format = "JPEG"; r.image_settings.color_mode = "RGB"; r.image_settings.quality = 88; r.filepath = f"{web}/og.jpg"; bpy.ops.render.render(write_still=True)


def mayores():
    """Las de 7 a 10 años: una doble página por estilo y por cuento."""
    yo = dict(genero="nina", piel="trigueña", peinado="coletas", ropa="jardinera"); el = dict(genero="nino", piel="morena", peinado="rizado", ropa="sueter"); P = "protagonista"
    def mini(ruta, prota, est, *q):
        sc, pon = pagina2(coloca(*q), prota, est, "gratis"); pon(.12); sc.render.resolution_x, sc.render.resolution_y = 800, 400; guarda(sc, ruta, 82)
    for est in MAYORES: mini(f"{web}/estilo-{est}.webp", yo, est, "bosque", [(P, "piensa"), ("amigo", "habla")], "mapa", "medio", "izquierda")
    for i, (n, *q) in enumerate((("la-medalla", "colina", [(P, "habla"), ("amigo", "enojo")], "medalla", "medio", "izquierda"), ("la-noche-sin-luz", "cuarto", [(P, "quieto"), ("hermanita", "habla")], "farol", "medio", "derecha"), ("la-carta-sin-abrir", "bosque", [(P, "ofrece"), ("amigo", "calma")], "carta", "medio", "derecha"),
                                 ("el-barco-de-luna", "rio", [(P, "feliz"), ("hermanita", "feliz")], "barco", "medio", "izquierda"), ("la-puerta-del-jardin", "jardin", [(P, "piensa"), ("perro", "feliz")], "llave", "medio", "izquierda"), ("la-panaderia-cerrada", "panaderia", [(P, "quieto"), ("panadero", "triste")], "pan", "medio", "derecha"))):
        mini(f"{web}/listo-{n}.webp", (yo, el)[i % 2], ("gouache", "tinta")[i % 2], *q)


def gigantes():
    """«Amigos gigantes»: objetos, la portada del libro y una doble página por cuento, cada una con un animal distinto."""
    est = GIGANTES[0]; P, G = SG.HERO, SG.GIANT
    yo = dict(genero="nina", piel="trigueña", peinado="coletas", ropa="abrigo"); el = dict(genero="nino", piel="oscura", peinado="rizado", ropa="camiseta")
    def mini(ruta, prota, animal, numero, esc, plano, gente, ob=""):
        q = SG.place(dict(escenario=esc, plano=plano, personajes=[dict(quien=a, pose=b) for a, b in gente.items()], objeto=ob), numero, animal, DG["amigos"][animal], DG["secundarios"]); sc, pon = pagina2(q, prota, est, "gratis"); pon(.12); sc.render.resolution_x, sc.render.resolution_y = 800, 400; guarda(sc, ruta, 82)
    mini(f"{web}/estilo-{est}.webp", yo, "oso", 1, "selva", "medio", {P: "monta", G: "camina"})
    # la franja de la portada de Kontari: el doble de grande y con hueco para el texto a la izquierda
    q = SG.place(dict(escenario="selva", plano="medio", personajes=[dict(quien=a, pose="feliz") for a in (P, G, "mariposa")], objeto=""), 1, "oso", DG["amigos"]["oso"], DG["secundarios"]); sc, pon = pagina2(q, yo, est, "hd"); pon(.12); sc.render.resolution_x, sc.render.resolution_y = 2000, 1000; guarda(sc, f"{web}/portada.webp", 80)
    for i, (n, *q) in enumerate((("la-hoja-grande", "rana", 1, "estanque", "medio", {P: "monta_hoja", G: "camina", "raton": "feliz"}), ("un-llanto-en-la-selva", "oso", 1, "claro", "cerca", {P: "habla", G: "triste"}), ("despacio-despacito", "caracol", 1, "selva", "medio", {P: "monta", G: "camina", "mariposa": "feliz"}),
                                 ("un-gigante-con-miedo", "zorro", 1, "noche", "medio", {P: "ofrece", G: "curioso"}, "farol"), ("la-flor-doblada", "gato", 1, "claro", "medio", {P: "feliz", G: "feliz", "pajarito": "feliz"}, "flor"), ("buenas-noches-gigante", "oso", 1, "trigal", "medio", {P: "duerme", G: "duerme"}))):
        mini(f"{web}/listo-{n}.webp", (yo, el)[i % 2], *q)


for f in (menores, mayores, gigantes):
    if cuales in ("", f.__name__): f()
print("MINIATURAS OK")
