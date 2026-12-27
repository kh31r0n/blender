"""Dónde va cada cosa en una página de «Amigos gigantes» (480 × 240, suelo en y = 0).

Este archivo es el mismo en Blender y en Kontari: lo copia ``sincronizar.sh``. No lo edites allí.
"""

HERO = "protagonista"
GIANT = "gigante"  # en el guion; al colocarlo pasa a ser el animal que eligió la familia
RIDING = ("monta", "monta_hoja")
# Tamaño, altura del suelo del niño, sitio del gigante, sitio del niño y borde derecho del gigante.
SHOTS = {
    "medio": (0.80, -6, 138, 40, 226),
    "cerca": (1.25, -50, 160, 30, 330),
    "lejos": (0.50, -4, 40, -40, 220),
}
ALONE = {"medio": (1.25, -6, 112), "cerca": (1.75, -86, 112), "lejos": (0.62, -4, 30)}


def giant_pose(friend, pose, child):
    """Para montarlo tiene que estar de pie: quien se sienta o duerme no trae asiento."""
    if child in RIDING:
        return "camina"
    return pose if pose in friend["poses"] else "quieto"


def place(page, number, name, friend, small):
    """``page``: escenario, plano, personajes [{quien, pose}] y objeto. ``friend`` es el animal de
    gigantes.json (poses, mide y asiento) y ``small``, los nombres de los animales pequeños.

    Se calcula con el texto a la izquierda y la acción a la derecha; en las páginas pares, al revés.
    """
    cast = {p["quien"]: p["pose"] for p in page["personajes"]}
    child = cast.get(HERO, "quieto")
    giant = giant_pose(friend, cast[GIANT], child) if GIANT in cast else None
    if giant is None and child in RIDING:
        child = "hoja" if child == "monta_hoja" else "quieto"
    tiny = next((q for q in cast if q in small), None)
    thing = page.get("objeto") or ""
    shot = page.get("plano") if page.get("plano") in SHOTS else "medio"
    # De cerca no caben tres, ni quien va montado, tumbado o bajo su hoja.
    if shot == "cerca" and (tiny or child in (*RIDING, "hoja", "duerme") or giant == "duerme"):
        shot = "medio"
    if shot == "lejos" and child in ("hoja", "monta_hoja"):
        shot = "medio"
    side = "arriba" if shot == "lejos" else "izquierda" if number % 2 else "derecha"
    flip = -1 if side == "derecha" else 1
    actors = []

    def add(who, pose, x, y, k, mirror):
        actors.append(
            {
                "quien": who,
                "pose": pose,
                "x": round(x * flip, 1),
                "y": round(y, 1),
                "k": k,
                "espejo": mirror,
            }
        )

    if giant is None:
        k, ground, x = ALONE[shot]
        # Mira hacia el texto (o hacia su amigo pequeño), salvo si camina: siempre va hacia delante.
        add(HERO, child, x, ground, k, side == "izquierda" and child != "camina")
        spot = x - 62 * k
        if tiny:
            up = tiny == "mariposa"
            add(tiny, cast[tiny], spot, ground - 8 + (14 if up else 0), k, side == "derecha")
            spot = x - 30 * k
        front = (spot, ground - 16, k)
    else:
        k, ground, gx, x, edge = SHOTS[shot]
        profile = friend.get("perfil")
        if profile and shot == "cerca":  # es el doble de largo: un poco más lejos y más al borde
            k, gx, x = 1.12, 176, 18
        left, right, top = friend["mide"][giant]
        together = child in RIDING or (child == "camina" and giant == "camina")
        # Quien se dibuja de lado mira al niño, y si van juntos, los dos hacia delante.
        sideways = giant == "camina" or profile
        mirror = (side == "izquierda" and not together) if sideways else side == "derecha"
        if mirror != (flip < 0):  # en el espacio de cálculo, solo cuenta si queda al revés
            left, right = -right, -left
        gx = min(gx, edge - right * k)
        gy = max(-95, min(-40, 172 - top * k)) if shot == "cerca" else 0
        add(name, giant, gx, gy, k, mirror)
        if child in RIDING:
            seat = friend["asiento"]
            add(HERO, child, gx + seat[0] * k * flip, gy + seat[1] * k, k, False)
            x = gx + left * k - 6
        elif child == "duerme" and giant == "duerme":
            x = min(gx + friend.get("cama", -20), 158)
            add(HERO, child, x, -16, k, False)
            # Lo que sobresale por el lado del texto: la cabeza o, en las páginas pares, los pies.
            x -= (38 if side == "derecha" else 76) * k
        else:
            x = min(x, gx + left * k - (20 if profile else 14) * k)
            x = max(x, -70 if shot == "lejos" else 6)
            add(HERO, child, x, ground, k, side == "derecha" and not together)
        if tiny:
            flies = tiny == "mariposa" or (tiny == "pajarito" and cast[tiny] in ("feliz", "camina"))
            riding = child in RIDING
            if riding:
                at = (max(x, 4), -14)
            elif flies:
                at = (
                    max(x - 6, 16) if shot == "medio" else x - 6,
                    (72 if tiny == "mariposa" else 40) * k + (8 if shot == "medio" else 0),
                )
            elif child == "duerme" and giant == "duerme":
                at = (x - 18, -20)
            elif shot == "lejos":
                at = (x - 40, -10)
            else:
                at = (gx - 14, -22)
            add(tiny, cast[tiny], *at, k, side != "derecha" and not riding)
        front = (x + 42 * k, ground - 18, k)
        if child in RIDING:
            front = (max(x, 4) + (30 if tiny else 0), -24, k)
        if child == "duerme":
            front = (x - (56 if tiny else 14), -20, k)
    spot = None
    if thing:
        spot = {
            "id": thing,
            "x": round(front[0] * flip, 1),
            "y": round(max(front[1], -32), 1),
            "k": round(front[2] * 1.1, 3),
        }
    return {
        "escenario": page["escenario"],
        "plano": shot,
        "lado": side,
        "actores": actors,
        "objeto": spot,
    }
