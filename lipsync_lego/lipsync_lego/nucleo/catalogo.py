# CATALOGO FACIAL UNIFICADO: 30 presets de expresion + rasgos independientes (cejas, ojos, bocas, visemas, extras y mirada).
# Los primeros 9 presets, 7 cejas, 6 ojos y 17 bocas conservan exactamente los nombres e indices originales.

VISEMAS = ["reposo", "MBP", "FV", "A", "E", "I", "O", "U", "L", "C"]

CEJAS = [
    "neutras",       # 0
    "alegres",       # 1
    "tristes",       # 2
    "enfadadas",     # 3
    "sorprendidas",  # 4
    "preocupadas",   # 5
    "escepticas",    # 6 (asimetrica clasica: izq baja, der levantada)
    "furia",         # 7
    "bajas_serias",  # 8
    "altas_suaves",  # 9
    "contraidas",    # 10
]

OJOS = [
    "normales",      # 0
    "cerrados",      # 1
    "felices",       # 2
    "grandes",       # 3
    "entornados",    # 4
    "medio",         # 5
    "cansados",      # 6
    "apretados",     # 7
    "brillantes",    # 8
    "pequenos",      # 9
    "guino",         # 10
    "furia",         # 11
]

BOCAS = [
    "neutral_cerrada",    # 0
    "neutral_media",      # 1
    "neutral_abierta",    # 2
    "sonrisa_cerrada",    # 3
    "sonrisa_media",      # 4
    "sonrisa_abierta",    # 5
    "triste_cerrada",     # 6
    "triste_media",       # 7
    "triste_abierta",     # 8
    "enfado_cerrada",     # 9
    "enfado_media",       # 10
    "enfado_abierta",     # 11
    "o_pequena",          # 12
    "o_media",            # 13
    "o_grande",           # 14
    "sonrisa_ladeada",    # 15
    "ondulada",           # 16
    "risa_abierta",       # 17
    "dientes_apretados",  # 18
    "puchero",            # 19
    "llanto_abierto",     # 20
    "mueca_asco",         # 21
    "recta_seria",        # 22
    "suspiro",            # 23
    "sonrisa_tierna",     # 24
    "sonrisa_izquierda",  # 25
    "lengua_fuera",       # 26
]

EXTRAS = [
    "ninguno",        # 0
    "rubor",          # 1
    "rubor_intenso",  # 2
    "lagrimas",       # 3
    "llanto",         # 4
    "sudor",          # 5
    "ojeras",         # 6
    "furia_marca",    # 7
]

FAMILIAS_VISEMA = [
    "neutral",      # 0
    "alegre",       # 1
    "triste",       # 2
    "enfadado",     # 3
    "sorprendido",  # 4
    "asustado",     # 5
    "emocionado",   # 6
    "susurro",      # 7
    "misterioso",   # 8
    "risa",         # 9
    "llanto",       # 10
    "furia",        # 11
    "cansado",      # 12
    "ternura",      # 13
    "asco",         # 14
    "serio",        # 15
]

CATEGORIAS = [
    ("TODAS", "Todas", "Las 30 expresiones del catálogo"),
    ("basicas", "Básicas", "Las 9 emociones principales de diálogo"),
    ("alegria", "Alegría y afecto", "Risa, guiños, ternura, orgullo y timidez"),
    ("tristeza_miedo", "Tristeza y miedo", "Llanto, súplica, pánico y dolor"),
    ("enfado_tension", "Enfado y tensión", "Furia, asco, seriedad y concentración"),
    ("duda_ironia", "Duda e ironía", "Duda, sarcasmo, confusión y curiosidad"),
    ("estado", "Estado físico", "Cansancio, sueño y alivio"),
]

def _e(etiqueta, categoria, cejas, ojos, bocas, familia_visema="neutral", ceja_der=None, ojo_der=None,
       extra="ninguno", mirada=(0.0, 0.0)):
    d = dict(etiqueta=etiqueta, categoria=categoria, cejas=cejas, ojos=ojos, bocas=list(bocas),
             familia_visema=familia_visema, extra=extra, mirada=[float(mirada[0]), float(mirada[1])])
    if ceja_der is not None: d["ceja_der"] = ceja_der
    if ojo_der is not None: d["ojo_der"] = ojo_der
    return d

# 30 presets (los 9 primeros mantienen el orden exacto de la v0.1)
EXPRESIONES = {
    # --- 1..9: Basicas originales ---
    "neutral":        _e("Neutral", "basicas", "neutras", "normales",
                         ["neutral_cerrada", "neutral_media", "neutral_abierta"], "neutral"),
    "alegre":         _e("Alegre", "basicas", "alegres", "normales",
                         ["sonrisa_cerrada", "sonrisa_media", "sonrisa_abierta"], "alegre"),
    "triste":         _e("Triste", "basicas", "tristes", "normales",
                         ["triste_cerrada", "triste_media", "triste_abierta"], "triste"),
    "enfadado":       _e("Enfadado", "basicas", "enfadadas", "normales",
                         ["enfado_cerrada", "enfado_media", "enfado_abierta"], "enfadado"),
    "sorprendido":    _e("Sorprendido", "basicas", "sorprendidas", "grandes",
                         ["o_pequena", "o_media", "o_grande"], "sorprendido"),
    "asustado":       _e("Asustado", "basicas", "preocupadas", "grandes",
                         ["triste_cerrada", "o_media", "o_grande"], "asustado"),
    "emocionado":     _e("Emocionado", "basicas", "alegres", "felices",
                         ["sonrisa_cerrada", "sonrisa_media", "sonrisa_abierta"], "emocionado", extra="rubor"),
    "susurro":        _e("Susurro", "basicas", "neutras", "entornados",
                         ["neutral_cerrada", "o_pequena", "neutral_media"], "susurro", mirada=(0.22, 0.0)),
    "misterioso":     _e("Misterioso", "basicas", "neutras", "entornados",
                         ["sonrisa_ladeada", "neutral_media", "neutral_abierta"], "misterioso", ceja_der="sorprendidas"),

    # --- 10..16: Alegria y afecto ---
    "risa":           _e("Risa", "alegria", "alegres", "apretados",
                         ["sonrisa_abierta", "risa_abierta", "risa_abierta"], "risa"),
    "guino":          _e("Guiño alegre", "alegria", "alegres", "guino",
                         ["sonrisa_cerrada", "sonrisa_media", "sonrisa_abierta"], "alegre",
                         ceja_der="sorprendidas", ojo_der="normales"),
    "guino_complice": _e("Guiño cómplice", "alegria", "sorprendidas", "normales",
                         ["sonrisa_ladeada", "sonrisa_media", "sonrisa_abierta"], "misterioso",
                         ceja_der="alegres", ojo_der="guino"),
    "ternura":        _e("Ternura", "alegria", "altas_suaves", "brillantes",
                         ["sonrisa_tierna", "sonrisa_media", "sonrisa_abierta"], "ternura", extra="rubor"),
    "timido":         _e("Tímido", "alegria", "preocupadas", "medio",
                         ["sonrisa_tierna", "neutral_media", "sonrisa_media"], "ternura",
                         extra="rubor_intenso", mirada=(-0.32, -0.22)),
    "orgulloso":      _e("Orgulloso", "alegria", "altas_suaves", "felices",
                         ["sonrisa_ladeada", "sonrisa_media", "sonrisa_abierta"], "alegre"),
    "picaro":         _e("Pícaro", "alegria", "bajas_serias", "entornados",
                         ["lengua_fuera", "sonrisa_media", "sonrisa_abierta"], "alegre",
                         ceja_der="alegres", mirada=(0.25, 0.0)),

    # --- 17..20: Tristeza y miedo ---
    "llanto":         _e("Llanto", "tristeza_miedo", "contraidas", "apretados",
                         ["puchero", "llanto_abierto", "llanto_abierto"], "llanto", extra="llanto"),
    "suplica":        _e("Súplica", "tristeza_miedo", "tristes", "brillantes",
                         ["puchero", "triste_media", "triste_abierta"], "triste",
                         extra="lagrimas", mirada=(0.0, 0.18)),
    "panico":         _e("Pánico", "tristeza_miedo", "sorprendidas", "pequenos",
                         ["ondulada", "o_grande", "llanto_abierto"], "asustado", extra="sudor"),
    "dolor":          _e("Dolor", "tristeza_miedo", "contraidas", "apretados",
                         ["dientes_apretados", "enfado_media", "llanto_abierto"], "llanto", extra="sudor"),

    # --- 21..24: Enfado y tension ---
    "furia":          _e("Furia", "enfado_tension", "furia", "furia",
                         ["dientes_apretados", "enfado_media", "enfado_abierta"], "furia", extra="furia_marca"),
    "asco":           _e("Asco", "enfado_tension", "contraidas", "entornados",
                         ["mueca_asco", "enfado_media", "triste_abierta"], "asco",
                         ceja_der="enfadadas", ojo_der="medio"),
    "serio":          _e("Serio", "enfado_tension", "bajas_serias", "normales",
                         ["recta_seria", "neutral_media", "neutral_abierta"], "serio"),
    "concentrado":    _e("Concentrado", "enfado_tension", "bajas_serias", "entornados",
                         ["recta_seria", "neutral_media", "enfado_media"], "serio"),

    # --- 25..28: Duda e ironia ---
    "duda":           _e("Duda", "duda_ironia", "bajas_serias", "entornados",
                         ["sonrisa_izquierda", "neutral_media", "neutral_abierta"], "misterioso",
                         ceja_der="sorprendidas", ojo_der="normales", mirada=(0.35, 0.12)),
    "sarcasmo":       _e("Sarcasmo", "duda_ironia", "neutras", "cansados",
                         ["sonrisa_ladeada", "neutral_media", "sonrisa_media"], "misterioso",
                         ceja_der="altas_suaves", mirada=(0.28, 0.08)),
    "confundido":     _e("Confundido", "duda_ironia", "enfadadas", "medio",
                         ["ondulada", "o_pequena", "o_media"], "asustado",
                         ceja_der="sorprendidas", ojo_der="grandes", mirada=(-0.22, 0.25)),
    "curioso":        _e("Curioso", "duda_ironia", "neutras", "grandes",
                         ["o_pequena", "o_media", "neutral_abierta"], "sorprendido",
                         ceja_der="sorprendidas", mirada=(0.18, 0.12)),

    # --- 29..30: Estado fisico ---
    "cansado":        _e("Cansado", "estado", "tristes", "cansados",
                         ["suspiro", "neutral_media", "o_media"], "cansado", extra="ojeras", mirada=(0.0, -0.18)),
    "dormido":        _e("Dormido", "estado", "altas_suaves", "cerrados",
                         ["suspiro", "o_pequena", "neutral_cerrada"], "cansado"),
    "aliviado":       _e("Aliviado", "estado", "altas_suaves", "cerrados",
                         ["sonrisa_tierna", "suspiro", "sonrisa_media"], "ternura", extra="sudor"),
}

NOMBRES_EXPRESION = list(EXPRESIONES.keys())
PARPADEO = "cerrados"

def resolver(expresion="neutral", apertura=0, parpadeo=False, ceja_izq=None, ceja_der=None,
             ojo_izq=None, ojo_der=None, boca=None, extra=None, mirada_x=None, mirada_y=None):
    """Devuelve el diccionario canonico de rasgos e indices para cualquier combinacion de preset + overrides."""
    base = EXPRESIONES.get(expresion) or EXPRESIONES["neutral"]
    ci = ceja_izq if ceja_izq in CEJAS else base["cejas"]
    cd_base = base.get("ceja_der", ci if ceja_izq in CEJAS else base["cejas"])
    cd = ceja_der if ceja_der in CEJAS else cd_base

    oi = ojo_izq if ojo_izq in OJOS else base["ojos"]
    od_base = base.get("ojo_der", oi if ojo_izq in OJOS else base["ojos"])
    od = ojo_der if ojo_der in OJOS else od_base
    if parpadeo:
        oi = PARPADEO; od = PARPADEO

    ap = max(0, min(2, int(apertura)))
    bc = boca if boca in BOCAS else base["bocas"][ap]
    ex = extra if extra in EXTRAS else base.get("extra", "ninguno")
    mx = float(base["mirada"][0] if mirada_x is None else mirada_x)
    my = float(base["mirada"][1] if mirada_y is None else mirada_y)
    fam = base.get("familia_visema", "neutral")
    if fam not in FAMILIAS_VISEMA: fam = "neutral"

    return dict(
        expresion=expresion if expresion in EXPRESIONES else "neutral",
        ceja_izq=ci, ceja_der=cd,
        ojo_izq=oi, ojo_der=od,
        boca=bc, extra=ex,
        familia_visema=fam,
        mirada_x=max(-1.0, min(1.0, mx)),
        mirada_y=max(-1.0, min(1.0, my)),
        idx_cejas=CEJAS.index(ci),
        idx_ceja_der=-1 if cd == ci else CEJAS.index(cd),
        idx_ojos=OJOS.index(oi),
        idx_ojo_der=-1 if od == oi else OJOS.index(od),
        idx_bocas=BOCAS.index(bc),
        idx_extra=EXTRAS.index(ex),
        idx_familia_visema=FAMILIAS_VISEMA.index(fam),
    )

def generar_parpadeos(f0, f1, fps=24.0, intervalo=(2.6, 4.4), duracion_frames=2, en_dos=True, paridad="impar", semilla=7):
    """Genera el conjunto de fotogramas donde los ojos parpadean de forma natural en [f0, f1]."""
    import random
    rnd = random.Random(semilla)
    quiere = 1 if paridad == "impar" else 0
    paso = 2 if en_dos else 1
    t = f0 / max(1.0, fps) + rnd.uniform(0.7, intervalo[1] * 0.7)
    fin_t = f1 / max(1.0, fps)
    activos = set()
    while t < fin_t - 0.15:
        f = int(round(t * fps))
        if en_dos and f % 2 != quiere: f += 1
        for k in range(0, max(1, duracion_frames), paso):
            if f0 <= f + k <= f1: activos.add(f + k)
        t += rnd.uniform(intervalo[0], intervalo[1])
    return sorted(activos)

def generar_mirada_viva(f0, f1, fps=24.0, base_x=0.0, base_y=0.0, amplitud=0.22, en_dos=True, paridad="impar", semilla=19):
    """Micro-sacadas naturales de mirada [(fotograma, mx, my)] alrededor de (base_x, base_y)."""
    import random
    rnd = random.Random(semilla)
    quiere = 1 if paridad == "impar" else 0
    f = f0 if (not en_dos or f0 % 2 == quiere) else f0 + 1
    puntos = [(f, round(base_x, 3), round(base_y, 3))]
    while f <= f1:
        salto = int(round(rnd.uniform(0.9, 2.4) * fps))
        f += max(2 if en_dos else 1, salto)
        if en_dos and f % 2 != quiere: f += 1
        if f > f1: break
        if rnd.random() < 0.35:
            mx, my = base_x, base_y
        else:
            mx = max(-1.0, min(1.0, base_x + rnd.uniform(-amplitud, amplitud)))
            my = max(-1.0, min(1.0, base_y + rnd.uniform(-amplitud * 0.6, amplitud * 0.6)))
        puntos.append((f, round(mx, 3), round(my, 3)))
    return puntos
