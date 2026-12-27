#!/usr/bin/env python3
"""Trabajador de render de los cuentos: pide un cuento a Kontari, lo renderiza con Blender y sube los archivos.

    ./trabajador.py --calidad gratis            # en este equipo: atiende la cola mientras esté encendido
    ./trabajador.py --calidad hd --vaciar       # en la nube: termina cuando la cola queda vacía

La dirección sale de --url o KONTARI_URL; la clave, de KONTARI_RENDER_KEY o ~/.config/kontari/render_key. Solo usa la biblioteca estándar.
"""
import argparse, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))


class Borrado(Exception):
    """La familia borró el cuento mientras se dibujaba."""


def pide(url, clave, metodo="POST", datos=None, tipo="application/json", intentos=4):
    for i in range(intentos):
        r = urllib.request.Request(url, data=datos if isinstance(datos, bytes) else json.dumps(datos or {}).encode(), method=metodo, headers={"X-Render-Key": clave, "Content-Type": tipo})
        try:
            with urllib.request.urlopen(r, timeout=90) as q: return json.loads(q.read() or b"{}")
        except urllib.error.HTTPError as e:
            if e.code == 404 and "/render/" in url: raise Borrado
            if e.code < 500 and e.code != 429: raise SystemExit(f"Kontari respondió {e.code} en {url.rsplit('/api', 1)[-1]}")
        except OSError as e: print("sin conexión:", type(e).__name__, flush=True)
        time.sleep(2 ** i * 2)
    return None


def uno(a, clave, t):
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        guion = os.path.join(tmp, "cuento.json"); json.dump(t["cuento"], open(guion, "w")); sal = os.path.join(tmp, "sal")
        r = subprocess.run([a.blender, "-b", "--factory-startup", "--python-exit-code", "3", "-P", os.path.join(AQUI, "cuento.py"), "--", guion, sal, "--calidad", t["calidad"]], capture_output=True, text=True, timeout=1500)
        n = len(t["cuento"]["paginas"])
        if r.returncode or not all(os.path.exists(f"{sal}/pagina-{i}.{e}") for i in range(1, n + 1) for e in ("mp4", "jpg")):
            print("FALLO", t["id"][:6], r.stdout[-600:], r.stderr[-600:], flush=True); return False   # la cola lo ofrece otra vez al vencer el plazo
        t1 = time.time()
        for i in range(1, n + 1):
            for e, m in (("mp4", "video/mp4"), ("jpg", "image/jpeg")):
                if pide(f"{a.url}/api/cuentos/render/{t['id']}/{t['calidad']}-{i}.{e}", clave, "PUT", open(f"{sal}/pagina-{i}.{e}", "rb").read(), m) is None: return False
        ok = pide(a.url + "/api/cuentos/render/listo", clave, datos={"id": t["id"], "calidad": t["calidad"]}) is not None
        print("LISTO" if ok else "FALLO", t["id"][:6], t["calidad"], "render", round(t1 - t0), "s, subida", round(time.time() - t1), "s", flush=True); return ok


def main():
    p = argparse.ArgumentParser(); p.add_argument("--url", default=os.getenv("KONTARI_URL", "https://kontari.co")); p.add_argument("--calidad", choices=("gratis", "hd"), default="gratis"); p.add_argument("--vaciar", action="store_true"); p.add_argument("--cada", type=float, default=15); p.add_argument("--blender", default=os.getenv("BLENDER", "blender")); a = p.parse_args()
    f = os.path.expanduser("~/.config/kontari/render_key"); clave = os.getenv("KONTARI_RENDER_KEY") or (open(f).read().strip() if os.path.exists(f) else sys.exit("Falta la clave: KONTARI_RENDER_KEY o " + f)); a.url = a.url.rstrip("/")
    print("Trabajador", a.calidad, "en", a.url, flush=True)
    malos = 0
    while True:
        t = pide(a.url + "/api/cuentos/render/tomar", clave, datos={"calidad": a.calidad})
        if t and t.get("id"):
            try:
                # En la nube nadie más recoge un cuento pagado que falló: se repite aquí mismo, y si vuelve a fallar el trabajo sale con error.
                if not uno(a, clave, t) and a.vaciar and not uno(a, clave, t): malos += 1
            except Borrado: print("BORRADO", t["id"][:6], flush=True)
            continue
        if a.vaciar: sys.exit(5 if malos else 0)
        time.sleep(a.cada)


if __name__ == "__main__": main()
