#!/usr/bin/env python3
"""Genera con la CLI de Higgsfield las texturas pintadas de la biblioteca de materiales.

    python3 texturas_higgsfield.py                      # enseña el plan y el costo; no gasta
    python3 texturas_higgsfield.py --gastar 25          # genera lo que falte, con ese tope de créditos
    python3 texturas_higgsfield.py --gastar 3 --solo teja,mar --rehacer

Las imágenes quedan en texturas/crudas/ y el registro (trabajo, prompt y costo) en texturas/higgsfield.json.
"""
import argparse, json, os, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(os.path.dirname(AQUI), "reference")
CRUDAS = os.path.join(AQUI, "texturas", "crudas")
REGISTRO = os.path.join(AQUI, "texturas", "higgsfield.json")
MODELO, RES, COSTO = "nano_banana_3", "2k", 0.75
SIMULTANEOS = 8   # límite de trabajos a la vez del plan

REF = {"kerala": "ca15869e91a6d39abcce9b3c14ce1a15.jpg", "arboles": "f4a098740acb9c4e6cbbd74d2cf4081f.jpg",
       "libreria": "5a66e87dfe4aa2c6bdfb019701f48e6b.jpg", "molino": "a7a4c0f10d08526c8c65220d65bffe7e.jpg",
       "paseo": "4e24f52d171a71b32dc81e6d75f8fb11.jpg", "calle": "3e2c5e333adc4ca62c748caf159eb11b.jpg",
       "oleo": "dfd14013a25ae6d3b3058d2558f15a78.jpg"}

ESTILO = ("The attached images are ONLY a guide for painting style and colour palette: do not reproduce their scenes, "
          "buildings, text or composition. ")
TESELA = ("Output: one square seamless tileable game texture that fills the whole frame edge to edge, viewed perfectly "
          "straight on (orthographic, no perspective), even density everywhere, opposite edges match. Flat even ambient "
          "lighting: no sun direction, no cast shadows, no vignette, no gradient across the image. No text, no border, "
          "no frame, no objects other than the surface itself. Hand-painted anime background art, crisp, detailed. ")
ATLAS = ("Output: a clean sprite sheet on a PURE BLACK background, a regular grid of 4 columns by 4 rows, 16 separate "
         "sprites, each fully inside its own cell with generous black space around it, none touching or overlapping. "
         "No text, no grid lines, no labels, no shadows. ")

# nombre: (referencias, relación de aspecto, prompt)
TEXTURAS = {
    "trazos": (["oleo"], "1:1", ATLAS + "Each sprite is one single thick horizontal impasto oil brush stroke in WHITE paint, "
        "made with a flat bristle brush or a palette knife, seen from directly above: visible parallel bristle ridges running "
        "along the stroke, a loaded start, a ragged dry-brush end, slightly irregular edges. Grey shading only for the ridges. "
        "Every stroke is horizontal, about three times longer than tall, and all 16 are different."),
    "hojas": (["libreria", "arboles"], "1:1", ATLAS + "Each sprite is a small flat cluster of 3 to 7 pointed tree leaves painted "
        "in clean anime style, in PALE GREY-GREEN almost white tones: each leaf split along its midrib into a lighter half and "
        "a darker half, crisp edges. Leaves fan out from the centre in different directions. All 16 clusters are different."),
    "flores": (["libreria", "paseo"], "1:1", ATLAS + "Each sprite is one flower seen from the front painted in clean anime style: "
        "five-petal blossoms, daisies, cosmos and small round blooms with WHITE to very pale grey petals, soft petal shading "
        "and a warm yellow centre. No stems, no leaves. All 16 flowers are different."),
    "follaje": (["libreria", "arboles"], "1:1", TESELA + "Subject: dense sunlit tree canopy made of hundreds of small overlapping "
        "pointed leaves in clusters: bright lime-yellow leaves on top, fresh green in the middle, deep teal-green gaps behind."),
    "floracion": (["arboles"], "1:1", TESELA + "Subject: dense canopy of white tree blossoms: hundreds of small overlapping white "
        "petals and flower clusters, creamy white on top, pale lavender-grey in the gaps behind, a few tiny dark twigs."),
    "enredadera": (["libreria", "paseo"], "1:1", TESELA + "Subject: wall completely covered by climbing ivy, fresh lime and green "
        "leaves with many pink and magenta five-petal flowers scattered evenly, deep teal gaps between the leaves."),
    "hierba": (["oleo"], "1:1", TESELA + "Subject: lush grass hillside painted in thick impasto oil with short upward brush strokes: "
        "yellow-green, lime, emerald and touches of deep blue-green and pale cream blades."),
    "pradera": (["molino"], "1:1", TESELA + "Subject: wildflower meadow painted in loose gouache dabs: lime and yellow-green grass "
        "with patches of coral red, orange, golden yellow, pink, lilac, violet, turquoise and white blooms."),
    "corteza": (["arboles"], "1:1", TESELA + "Subject: tree bark with vertical plates and cracks, painted in warm ochre brown and "
        "caramel plates with dark plum-brown cracks, crisp cel-shaded shapes. Vertical direction."),
    "roca_musgo": (["kerala"], "1:1", TESELA + "Subject: old weathered stone partly covered with bright lime and olive moss patches, "
        "warm grey and violet-grey stone with small cracks."),
    "yeso": (["calle", "kerala"], "1:1", TESELA + "Subject: plain old lime plaster wall in NEUTRAL OFF-WHITE and light grey only: "
        "soft visible brush marks, faint cloudy stains, a few hairline cracks and small chips. Very low contrast, no colour."),
    "teja": (["calle", "libreria"], "1:1", TESELA + "Subject: mediterranean barrel clay roof tiles seen flat from the front, straight "
        "vertical columns of semicylindrical overlapping tiles, exactly 8 columns and 6 rows, terracotta orange, brick red "
        "and salmon tiles, each a slightly different tone, dark plum gaps."),
    "tablas": (["paseo"], "1:1", TESELA + "Subject: horizontal wooden boardwalk planks, exactly 8 straight planks of equal height "
        "running across the full width, in NEUTRAL LIGHT GREY-BEIGE wood tones, painted wood grain lines, a few knots and nail "
        "heads, thin dark gaps between planks."),
    "adoquin": (["calle"], "1:1", TESELA + "Subject: old street paving of irregular rectangular stone blocks in staggered rows, warm "
        "grey, sand, pale violet and bluish stones, painted worn edges, dark mossy joints."),
    "asfalto": (["kerala", "calle"], "1:1", TESELA + "Subject: sunlit asphalt road surface, fine painted speckles and small pebbles "
        "in violet-grey, blue-grey, warm pinkish beige and slate. Uniform, no lines, no cracks."),
    "arena": (["paseo"], "1:1", TESELA + "Subject: golden beach sand with soft wind ripples and fine painted grains, warm yellow, "
        "peach and cream tones, a few tiny shell specks. No objects."),
    "mar": (["paseo", "oleo"], "1:1", TESELA + "Subject: clear tropical sea surface seen from above, turquoise, aqua and cobalt blue "
        "patches with crisp white and pale mint net-like foam lines and small wave highlights."),
    "nube": (["paseo", "oleo"], "1:1", TESELA + "Subject: close view of billowing cumulus cloud puffs filling everything, rounded "
        "cauliflower lobes, warm white tops, pale blue and lavender shading between the lobes. No sky visible."),
    "cielo": (["calle", "paseo"], "21:9", "Wide panoramic summer sky, sky only, nothing else: saturated cobalt blue at the top fading "
        "smoothly to light cyan at the bottom, a row of big bright cumulus clouds of different sizes rising from the lower "
        "third with pale blue and lavender shading, a few thin wisps above. No land, no sea, no horizon, no birds, no text. "
        "Hand-painted anime background art, crisp, detailed."),
}


def cli(*a, t=900):
    # la CLI se cuelga con la entrada estándar abierta
    r = subprocess.run(["higgsfield", *a], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=t)
    if r.returncode: raise RuntimeError((r.stderr or r.stdout).strip()[:400])
    return r.stdout


def busca(o, claves):
    """Primer valor de texto con una de esas claves en un JSON de forma desconocida."""
    if isinstance(o, dict):
        for k in claves:
            if isinstance(o.get(k), str) and o[k]: return o[k]
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            r = busca(v, claves)
            if r: return r
    return None


def generar(nombre, ids):
    refs, asp, prompt = TEXTURAS[nombre]
    a = ["generate", "create", MODELO, "--prompt", ESTILO + prompt, "--aspect_ratio", asp, "--resolution", RES, "--output_format", "png"]
    for r in refs: a += ["--image-references", ids[r]]
    sal = cli(*a, "--wait", "--wait-timeout", "12m", "--json")
    d = json.loads(sal)
    url = busca(d, ("result_url", "raw_url", "url")) or (re.findall(r"https://\S+?\.(?:png|jpg|webp)", sal) or [None])[0]
    if not url: raise RuntimeError("sin URL: " + sal[:300])
    n, base = 1, os.path.join(CRUDAS, nombre)
    while os.path.exists(f"{base}.v{n}.png"): n += 1
    ruta = f"{base}.v{n}.png"
    pet = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pet, timeout=120) as f, open(ruta, "wb") as g: g.write(f.read())
    return {"archivo": os.path.relpath(ruta, AQUI), "trabajo": busca(d, ("id", "job_id")), "modelo": MODELO, "resolucion": RES,
            "creditos_estimados": COSTO, "referencias": refs, "prompt": ESTILO + prompt}


def main():
    p = argparse.ArgumentParser(); p.add_argument("--gastar", type=float, default=0); p.add_argument("--solo"); p.add_argument("--rehacer", action="store_true")
    op = p.parse_args()
    reg = json.load(open(REGISTRO)) if os.path.exists(REGISTRO) else {"referencias": {}, "texturas": {}}
    nombres = op.solo.split(",") if op.solo else list(TEXTURAS)
    faltan = [n for n in nombres if op.rehacer or n not in reg["texturas"]]
    total = len(faltan) * COSTO
    print(f"{len(faltan)} texturas x {COSTO} = {total} créditos: {', '.join(faltan)}")
    if not faltan or op.gastar <= 0: return
    if total > op.gastar: sys.exit(f"El lote cuesta {total} y el tope es {op.gastar}: no se genera nada.")
    os.makedirs(CRUDAS, exist_ok=True)
    pend = sorted({r for n in faltan for r in TEXTURAS[n][0]} - set(reg["referencias"]))
    def subir(r): return r, busca(json.loads(cli("upload", "create", os.path.join(REFS, REF[r]), "--json")), ("id", "upload_id", "media_id"))
    with ThreadPoolExecutor(4) as ex:
        for r, i in ex.map(subir, pend): reg["referencias"][r] = i; print("subida", r, i, flush=True)
    def uno(n):
        try: return n, generar(n, reg["referencias"])
        except Exception as e: return n, e
    fallos = []
    with ThreadPoolExecutor(SIMULTANEOS) as ex:
        for n, r in ex.map(uno, faltan):
            if isinstance(r, Exception): fallos.append(n); print("FALLO", n, r, flush=True); continue
            reg["texturas"].setdefault(n, []).append(r); print("ok", n, r["archivo"], flush=True)
            json.dump(reg, open(REGISTRO, "w"), ensure_ascii=False, indent=1)
    if fallos: sys.exit(f"Fallaron {len(fallos)}: {', '.join(fallos)}. Vuelve a lanzar el mismo comando: solo genera lo que falta.")


if __name__ == "__main__": main()
