"""El pueblo de Kontari (3 a 6 años): los 160 niños y los seis secundarios de los primeros cuentos, con las proporciones de «Amigos gigantes».

    python3 pueblo.py          # escribe cuentos.json

El niño es el de gigantes.py (mide 100, unas 2,8 cabezas) con la ropa del pueblo. Los adultos, el perro y la pajarita salen de
mayores_mas.py, llevados a la talla de este libro. Mismo formato que mayores.json (ver trazo.py); los objetos siguen siendo cajas (definicion.py).
"""
import json, os
import definicion, gigantes as G, mayores as M, mayores_mas as S
from trazo import *
from mayores import Talla

AQUI = os.path.dirname(os.path.abspath(__file__))


def pinta(piezas, mapa): return {n: [{**q, "c": mapa.get(q["c"], q["c"])} for q in v] for n, v in piezas.items()}
def _ropa(genero, clave, nombre, **mapa): return nombre, pinta(G.ROPAS[genero][clave][1], {k.replace("_", " "): v for k, v in mapa.items()})


# ---------- Ropa del pueblo ----------
ROPAS = {
    "nino": {
        "camiseta": _ropa("nino", "camiseta", "Camiseta y bermuda", Naranja_rana="Azul cielo", Selva_turquesa="Flor de hibisco", Rojo_colonial="Azul cobalto"),
        "overol": _ropa("nino", "overol", "Overol", Rojo_colonial="Barro"),
        "sueter": _ropa("nino", "sueter", "Suéter y pantalón", Selva_jade="Verde mar", Selva_honda="Verde puerta", Flor_de_guayacán="Coral"),
        "impermeable": _ropa("nino", "impermeable", "Impermeable y botas", Flor_de_guayacán="Coral", Mostaza="Flor de hibisco", Selva_turquesa="Verde puerta", Selva_honda="Carbón", Teja_pizarra="Azul cobalto")},
    "nina": {
        "vestido": _ropa("nina", "vestido", "Vestido", Coral="Rosa buganvilla", Granate="Violeta", Barro="Violeta"),
        "jardinera": _ropa("nina", "jardinera", "Jardinera", Azul_cobalto="Turquesa", Flor_de_guayacán="Flor blanca", Flor_blanca="Flor crema"),
        "sueter": _ropa("nina", "sueter", "Suéter y falda", Selva_turquesa="Mostaza", Selva_honda="Barro", Mostaza="Granate"),
        "abrigo": _ropa("nina", "abrigo", "Abrigo", Rojo_colonial="Lila", Granate="Violeta", Flor_de_guayacán="Añil", Mostaza="Carbón")}}
ROPAS["nina"]["abrigo"][1]["torso"] = [{**q, "c": "Flor crema"} if q["c"] == "Añil" else q for q in ROPAS["nina"]["abrigo"][1]["torso"]]   # los botones claros

# ---------- Cabello: el de gigantes.py, con gorra en vez de sombrero ----------
def _de_mayor(qs): return grupo(qs, kx=1 / .70, ky=1 / .77, ox=1.65, oy=65.4, dx=.78 / .70, dy=-29.6 / .77)   # de la cabeza de 7 a 10 a esta (al revés que mayores._cara)
PEINADOS = {g: dict(d) for g, d in G.PEINADOS.items()}
PEINADOS["nino"]["gorra"] = ("Con gorra", M.PEINADOS["nino"]["gorra"][1], {n: _de_mayor(v) for n, v in M.PEINADOS["nino"]["gorra"][2].items()})

# ---------- Poses ----------
QUE = ("quieto", "feliz", "triste", "camina", "habla", "ofrece", "piensa")
POSES = {k: G.POSES[k] for k in QUE}
POSES["duerme"] = ("Duerme", "dormida", {"raiz": {"y": -29}, "cuerpo": {"r": 5, "sya": .014}, "cabeza": {"r": -13, "ra": 1.4, "y": -1.2}, "brazoI": {"r": 4}, "codoI": {"r": 44}, "brazoD": {"r": 6}, "codoD": {"r": 40}, "piernaI": {"r": 76}, "rodillaI": {"r": 8}, "piernaD": {"r": 86}, "rodillaD": {"r": 4}, "coleta": {"r": 5}})   # sentado en el suelo, con la cabeza caída
DE_PIE = {"cuerpo": {"sya": .014}, "cabeza": {"r": -12, "ra": 1.6, "y": -1}, "brazoI": {"r": 4}, "codoI": {"r": 30}, "brazoD": {"r": 8}, "codoD": {"r": 26}, "coleta": {"r": 4}}   # los adultos, cabeceando de pie


# ---------- Secundarios ----------
def nino(nombre, quien, voz, piel, pelo, genero, ropa, peinado, sobre=(), k=1.0):
    """Un niño secundario: el mismo cuerpo que el protagonista, a otra escala."""
    esc = lambda d: {n: grupo(v, kx=k, ky=k) for n, v in d.items()}; chica = genero == "nina"; H = {h: (round(x * k, 2), round(y * k, 2)) for h, (x, y) in G._huesos().items()}
    pelo_ = junta(peinado, {"frente": list(sobre)})
    return dict(nombre=nombre, quien=quien, voz=voz, piel=piel, pelo=pelo, huesos=H, capas=[{**c, **({"corte": round(c["corte"] * k, 1), "ancho": round(c["ancho"] * k, 1)} if "corte" in c else {})} for c in G.capas()],
                base=esc(G._crece(G.base())), extra={x: esc(G.manos(x)) for x in POSES}, piezas=esc(junta(ropa, G._crece(pelo_))), caras={e: esc(G._crece(G.cara(e, chica))) for e in G.EXPRESIONES}, poses={"duerme": {**POSES["duerme"][2], "raiz": {"y": round(-29 * k, 1)}}})


def _aro(x, y, rx, ry, c, w=.8): return S.aro(x, y, rx, ry, c, w)
GAFAS = [_aro(-.6, 78.2, 4.5, 4.7, "Azul cobalto"), _aro(11.1, 78.3, 3.9, 4.6, "Azul cobalto"), T([(3.8, 79.0), (5.4, 79.7), (7.1, 79.1)], "Azul cobalto", .8, 1, 1, 1), T([(-5.0, 79.0), (-10.6, 79.8)], "Azul cobalto", .7, 1, 1, 1)]
_nico = pinta(G.ROPAS["nino"]["camiseta"][1], {"Naranja rana": "Flor coral", "Selva turquesa": "Azul cobalto", "Rojo colonial": "Flor de guayacán", "Añil": "Verde oliva"})
_coletas = G.PEINADOS["nina"]["coletas"][2]
_luna = pinta(G.ROPAS["nina"]["vestido"][1], {"Coral": "Verde menta", "Granate": "Coral", "Barro": "Mostaza"})
def _mono(x, y, r): return [O(x, y, r, r * .94, "pelo"), T([(x - r * .5, y + r * .3), (x, y + r * .62), (x + r * .55, y + r * .3)], "pelo", .7, 0), T([(x - r * .55, y - r * .2), (x - r * .1, y - r * .5), (x + r * .4, y - r * .4)], "pelo", .6, 0)]
_dos = {"pelo_atras": [*_mono(14.4, 99.6, 5.4), G.nuca(66)], "pelo": [q for q in _coletas["pelo"] if q["c"] == "piel" or q.get("m") == "rubor" or q["c"] == "pelo" and max(y for _, y in q["p"]) > 80] + [*_mono(-11.4, 99.0, 6.2), O(-9.0, 95.6, 3.0, 1.7, "Flor de buganvilla", None, 34)]}
ABUELA, PANADERO = Talla(1.44, .72, .80, (1.58, 1.42), 2.2, 1.18), Talla(1.72, .84, .98, (1.66, 1.50), 2.6, 1.42)


def _adulto(k, t, ojo_, chica, arrugas, delante, falda=False):
    d = S.SECUNDARIOS[k]; r = S.persona(d["nombre"], d["quien"], d["voz"], d["piel"], d["pelo"], getattr(S, k), t, chica, arrugas, delante, ojo_, POSES, 19 if falda else 0); r["caras"] = {**r["caras"], "dormida": M.talla(M.cara("tierna", chica, ojo_), t)}
    quietas = {"piernaI": {"r": -3}, "rodillaI": {}, "piernaD": {"r": 3}, "rodillaD": {}}
    r["poses"] = {"duerme": DE_PIE, **({"feliz": {**POSES["feliz"][2], **quietas}} if falda else {})}; return r


def _animal(k, esc, dormido):
    d = S.SECUNDARIOS[k]; z = lambda p: {n: grupo(v, kx=esc, ky=esc) for n, v in p.items()}
    return {**{x: d[x] for x in ("nombre", "quien", "voz", "piel", "pelo")}, "huesos": {h: (round(x * esc, 2), round(y * esc, 2)) for h, (x, y) in d["huesos"].items()}, "capas": [{**c, **({"corte": round(c["corte"] * esc, 1), "ancho": round(c["ancho"] * esc, 1)} if "corte" in c else {})} for c in d["capas"]],
            "piezas": z(d["piezas"]), "caras": {**{e: z(q) for e, q in d["caras"].items() if e != "firme"}, "dormida": z(d["caras"]["tierna"])}, "poses": {**{p: d["poses"][p] for p in QUE}, "duerme": dormido}}


SECUNDARIOS = {
    "abuela": _adulto("abuela", ABUELA, (.88, .80), True, S._pata, S.gafas("Barro viejo"), True),
    "panadero": _adulto("panadero", PANADERO, (.84, .76), False, S._pata[:2], S.bigote),
    "amigo": nino("Nico", "el mejor amigo", "amigo", "Caoba~", "Carbón-", "nino", _nico, G.PEINADOS["nino"]["rizado"][2], GAFAS),
    "hermanita": nino("Luna", "la hermanita", "hermanita", "Flor melocotón~", "Caoba", "nina", _luna, _dos, k=.80),
    "perro": _animal("perro", .98, {"raiz": {"y": -13.5}, "cuerpo": {"sya": .016}, "cabeza": {"r": -16, "ra": 1.2, "x": 1, "y": -3}, "cola": {"r": 70, "ra": 2}, "coleta": {"r": 8}, "brazoI": {"r": 74}, "codoI": {"r": 8}, "brazoD": {"r": 80}, "codoD": {"r": 6}, "piernaI": {"r": 62}, "rodillaI": {"r": 14}, "piernaD": {"r": 66}, "rodillaD": {"r": 12}}),
    "pajarita": _animal("pajarita", 1.12, {"raiz": {"y": -3}, "cuerpo": {"sya": .03}, "cabeza": {"r": -20, "ra": 1.4, "y": -1}, "brazoI": {"r": 16}, "brazoD": {"r": 16}, "cola": {"ra": 1}})}
SECUNDARIOS["perro"]["quien"] = "un perrito"
CELDAS = {"protagonistas": [112, 136, 12, 4], "secundarios": [150, 172, 12, 4], "objetos": [72, 60, 8, 6]}   # ancho, alto, lo que queda bajo los pies y píxeles por unidad


def main():
    P = {n: d["tonos"] for n, d in json.load(open(os.path.join(AQUI, "paleta.json"))).items()}; usados = {"tinta", "Añil", "Carbón"}
    def anota(d):
        for v in d.values():
            for q in v: usados.add(q["c"])
        return {k: v for k, v in d.items() if v}
    pro = {g: {"huesos": G._huesos(), "capas": G.capas(), "base": anota(G._crece(G.base())), "caras": {e: anota(G._crece(G.cara(e, g == "nina"))) for e in G.EXPRESIONES}, "ropas": {k: {"nombre": n, "piezas": anota(p)} for k, (n, p) in ROPAS[g].items()},
               "peinados": {k: {"nombre": n, "colores": dict(zip(G.PIELES, c)), "piezas": anota(G._crece(p))} for k, (n, c, p) in PEINADOS[g].items()}} for g in ("nino", "nina")}
    sec = {k: {**d, **({"base": anota(d["base"]), "extra": {x: anota(q) for x, q in d["extra"].items()}} if "base" in d else {}), "piezas": anota(d["piezas"]), "caras": {e: anota(q) for e, q in d["caras"].items() if e != "firme"}} for k, d in SECUNDARIOS.items()}
    D = {"bucle": 2.0, "padres": G.PADRES, "pieles": {k: {"nombre": n, "color": c} for k, (n, c) in G.PIELES.items()}, "protagonista": pro, "secundarios": sec,
         "objetos": {k: {"nombre": n, "formas": anota({"x": q})["x"]} for k, (n, q) in definicion.OBJETOS.items()}, "poses": {k: {"nombre": n, "cara": e, "huesos": h, "extra": anota(G.manos(k))} for k, (n, e, h) in POSES.items()}, "celdas": CELDAS}
    import cuentos_movimientos
    cuentos_movimientos.preparar(D)
    for g in PEINADOS.values():
        for _, c, _ in g.values(): usados |= set(c)
    usados |= {c for _, c in G.PIELES.values()} | {d[k] for d in SECUNDARIOS.values() for k in ("piel", "pelo")}
    D["colores"] = {c: M.tonos(c, P) for c in sorted(usados - {"piel", "pelo"})}; ruta = os.path.join(AQUI, "cuentos.json"); json.dump(D, open(ruta, "w"), ensure_ascii=False, separators=(",", ":"))
    n = len(G.PIELES) * sum(len(PEINADOS[g]) * len(ROPAS[g]) for g in PEINADOS); assert n == 160; print("protagonistas", n, "| secundarios", len(sec), "| objetos", len(D["objetos"]), "| poses", len(POSES), "| colores", len(D["colores"]), "| KB", os.path.getsize(ruta) // 1024)


if __name__ == "__main__": main()
