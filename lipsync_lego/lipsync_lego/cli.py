# COMANDO DE LINEA:  blender -c lipsync <orden> ...
#   analizar      AUDIO [--texto T | --texto-archivo F] [--modelo DIR] [--fps 24] [--inicio 1] ... --salida X.json
#   lote          LOTE.json [--modelo DIR]
#   aplicar       --blend IN --salida OUT --objeto NOMBRE (--json X.json | --audio A [--texto T]) [--emocion E]
#                 [--emociones JSON] [--modo-cara completa|solo_boca] [--sin-parpadeo] [--mirada-auto] [--sin-cara]
#   preparar      --blend IN --salida OUT --objeto NOMBRE [--modo-cara completa|solo_boca] [--uv U V]
#   expresion     --blend IN --salida OUT --objeto NOMBRE [--expresion E] [--tramos JSON] [--inicio F0 --fin F1]
#                 [--ceja-izq C] [--ceja-der C] [--ojo-izq O] [--ojo-der O] [--boca B] [--extra X] [--mirada MX MY]
#                 [--apertura 0|1|2] [--modo-cara completa|solo_boca] [--sin-parpadeo] [--mirada-auto] [--sin-boca]
#   crear-kontari --salida OUT.blend --estilo ESTILO --quien ID_O_JSON [--pose quieto] [--expresion E] [--tramos JSON]
#                 [--inicio F0 --fin F1]
#   catalogo      -> JSON con las 31 expresiones, categorias, cejas, ojos, bocas, extras y visemas
#   modelo        [--descargar]
# 'aplicar', 'preparar', 'expresion' y 'crear-kontari' nunca sobrescriben: OUT tiene que ser un archivo nuevo.
import argparse, json, os, sys

def _parser():
    ap = argparse.ArgumentParser(prog="blender -c lipsync", description="LipSync & Catálogo de Expresiones")
    sub = ap.add_subparsers(dest="orden", required=True)
    def comunes(p):
        p.add_argument("--fps", type=float); p.add_argument("--inicio", type=int, default=1)
        p.add_argument("--en-uno", action="store_true"); p.add_argument("--paridad", default="impar", choices=["impar", "par"])
        p.add_argument("--anticipacion", type=float, default=40.0, help="ms"); p.add_argument("--minimo", type=int, default=2)
        p.add_argument("--modelo"); p.add_argument("--sin-cache", action="store_true")

    a = sub.add_parser("analizar"); a.add_argument("audio"); a.add_argument("--texto"); a.add_argument("--texto-archivo")
    a.add_argument("--salida", required=True); comunes(a)

    b = sub.add_parser("aplicar"); b.add_argument("--blend", required=True); b.add_argument("--salida", required=True)
    b.add_argument("--objeto", required=True); b.add_argument("--json"); b.add_argument("--audio"); b.add_argument("--texto")
    b.add_argument("--texto-archivo"); b.add_argument("--adaptador", default="AUTO"); b.add_argument("--emocion", default="neutral")
    b.add_argument("--emociones", help="JSON [[fotograma, expresion], ...]")
    b.add_argument("--modo-cara", default="completa", choices=["completa", "solo_boca"])
    b.add_argument("--sin-cara", action="store_true", help="Animar solo visemas de boca sin tocar ojos ni cejas")
    b.add_argument("--sin-parpadeo", action="store_true"); b.add_argument("--mirada-auto", action="store_true")
    b.add_argument("--fuera", default="AUTO"); b.add_argument("--ajustes", help="JSON con ajustes del adaptador"); comunes(b)

    c = sub.add_parser("preparar"); c.add_argument("--blend", required=True); c.add_argument("--salida", required=True)
    c.add_argument("--objeto", required=True); c.add_argument("--uv", type=float, nargs=2)
    c.add_argument("--modo-cara", default="completa", choices=["completa", "solo_boca"])

    d = sub.add_parser("modelo"); d.add_argument("--descargar", action="store_true")

    e = sub.add_parser("lote"); e.add_argument("lote"); e.add_argument("--modelo"); e.add_argument("--sin-cache", action="store_true")

    sub.add_parser("catalogo")

    x = sub.add_parser("expresion")
    x.add_argument("--blend", required=True); x.add_argument("--salida", required=True); x.add_argument("--objeto", required=True)
    x.add_argument("--adaptador", default="AUTO"); x.add_argument("--expresion", default="neutral")
    x.add_argument("--tramos", help="JSON [[fotograma, expresion_o_dict], ...]")
    x.add_argument("--inicio", type=int); x.add_argument("--fin", type=int); x.add_argument("--fotograma", type=int)
    x.add_argument("--fps", type=float); x.add_argument("--en-uno", action="store_true")
    x.add_argument("--paridad", default="impar", choices=["impar", "par"])
    x.add_argument("--sin-parpadeo", action="store_true"); x.add_argument("--mirada-auto", action="store_true")
    x.add_argument("--sin-boca", action="store_true")
    x.add_argument("--modo-cara", default="completa", choices=["completa", "solo_boca"])
    x.add_argument("--apertura", type=int, default=0, choices=[0, 1, 2])
    x.add_argument("--ceja-izq"); x.add_argument("--ceja-der")
    x.add_argument("--ojo-izq"); x.add_argument("--ojo-der")
    x.add_argument("--boca"); x.add_argument("--extra")
    x.add_argument("--mirada", type=float, nargs=2, metavar=("MX", "MY"))

    k = sub.add_parser("crear-kontari")
    k.add_argument("--salida", required=True); k.add_argument("--estilo", default="hojas")
    k.add_argument("--quien", required=True, help="ID de secundario/animal o JSON de protagonista")
    k.add_argument("--pose", default="quieto"); k.add_argument("--nombre")
    k.add_argument("--expresion", default="neutral"); k.add_argument("--tramos")
    k.add_argument("--inicio", type=int); k.add_argument("--fin", type=int)
    k.add_argument("--sin-parpadeo", action="store_true"); k.add_argument("--mirada-auto", action="store_true")
    return ap

def _texto(a):
    if getattr(a, "texto_archivo", None):
        with open(a.texto_archivo, encoding="utf-8") as f: return f.read()
    return getattr(a, "texto", None)

def _salida_nueva(a):
    out = os.path.abspath(a.salida)
    if os.path.exists(out): raise SystemExit(f"lipsync: {out} ya existe (no sobrescribo)")
    if getattr(a, "blend", None) and os.path.abspath(a.blend) == out:
        raise SystemExit("lipsync: la salida no puede ser el archivo de entrada")
    return out

def _overrides_cli(a):
    ov = {"apertura": getattr(a, "apertura", 0)}
    for k in ("ceja_izq", "ceja_der", "ojo_izq", "ojo_der", "boca", "extra"):
        v = getattr(a, k, None)
        if v: ov[k] = v
    if getattr(a, "mirada", None) is not None:
        ov["mirada_x"], ov["mirada_y"] = float(a.mirada[0]), float(a.mirada[1])
    return ov

def analizar_uno(SV, N, audio, texto, salida, modelo=None, usar_cache=True, fps=24.0, inicio=1, en_dos=True,
                 paridad="impar", anticipacion=0.04, minimo=2):
    d = SV.analizar(audio, texto, modelo, usar_cache=usar_cache)
    d["pista"] = N.pista(d, fps, inicio, en_dos, paridad, anticipacion, minimo)
    d["pista_parametros"] = dict(fps=fps, inicio=inicio, en_dos=en_dos, paridad=paridad, anticipacion=anticipacion, minimo=minimo)
    N.guardar(d, salida)
    return dict(salida=os.path.abspath(salida), fuente=d["fuente"], palabras=len(d["palabras"]), oov=d["oov"],
                cambios=len(N.VI.cambios(d["pista"])))

def ejecutar(argv):
    import bpy
    from . import servicio as SV, nucleo as N
    from .nucleo import catalogo as CAT
    try:
        a = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    try:
        if a.orden == "catalogo":
            datos_cat = dict(
                total_expresiones=len(CAT.EXPRESIONES),
                categorias=[dict(id=i, etiqueta=e, descripcion=d) for i, e, d in CAT.CATEGORIAS if i != "TODAS"],
                expresiones=CAT.EXPRESIONES,
                cejas=CAT.CEJAS, ojos=CAT.OJOS, bocas=CAT.BOCAS, extras=CAT.EXTRAS,
                visemas=CAT.VISEMAS, familias_visema=CAT.FAMILIAS_VISEMA,
            )
            print("LIPSYNC " + json.dumps(datos_cat, ensure_ascii=False))
            return 0
        if a.orden == "modelo":
            r = SV.descargar_modelo() if a.descargar else SV.ruta_modelo()
            print(json.dumps(dict(modelo=r, existe=os.path.isdir(r)))); return 0
        if a.orden == "analizar":
            r = analizar_uno(SV, N, a.audio, _texto(a), a.salida, a.modelo, not a.sin_cache, a.fps or 24.0, a.inicio,
                             not a.en_uno, a.paridad, a.anticipacion / 1000.0, a.minimo)
            print("LIPSYNC " + json.dumps(r, ensure_ascii=False)); return 0
        if a.orden == "lote":
            with open(a.lote, encoding="utf-8") as f: lote = json.load(f)
            fallos = 0
            for x in lote:
                try:
                    r = analizar_uno(SV, N, x["audio"], x.get("texto"), x["salida"], a.modelo, not a.sin_cache,
                                     float(x.get("fps", 24.0)), int(x.get("inicio", 1)), bool(x.get("en_dos", True)),
                                     x.get("paridad", "impar"), float(x.get("anticipacion", 0.04)), int(x.get("minimo", 2)))
                except Exception as e:
                    fallos += 1; r = dict(salida=x.get("salida"), error=f"{type(e).__name__}: {e}")
                print("LIPSYNC " + json.dumps(r, ensure_ascii=False), flush=True)
            return 1 if fallos == len(lote) and lote else 0

        out = _salida_nueva(a)
        if a.orden == "crear-kontari":
            quien = json.loads(a.quien) if a.quien.strip().startswith("{") else a.quien.strip()
            ob = SV.crear_personaje_kontari(quien, estilo=a.estilo, pose=a.pose, nombre=a.nombre, preparar_escena=True)
            tramos = json.loads(a.tramos) if a.tramos else None
            if tramos or (a.inicio is not None and a.fin is not None):
                f0 = a.inicio if a.inicio is not None else 1
                f1 = a.fin if a.fin is not None else max(f0 + 48, max((t[0] for t in (tramos or [])), default=f0) + 24)
                inf = SV.aplicar_actuacion(ob, f0, f1, tramos=tramos, defecto=a.expresion,
                                           parpadeo=not a.sin_parpadeo, mirada_auto=a.mirada_auto)
            else:
                inf = SV.poner_expresion(ob, expresion=a.expresion)
            inf["objeto"] = ob.name
            os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=out)
            print("LIPSYNC " + json.dumps(dict(salida=out, **{k: v for k, v in inf.items() if k != "preparado"}), ensure_ascii=False, default=str))
            return 0

        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
        ob = bpy.data.objects.get(a.objeto)
        if ob is None: raise SystemExit(f"lipsync: no existe el objeto {a.objeto}")
        carpeta_ls = os.path.join(os.path.dirname(out), "lipsync")

        if a.orden == "preparar":
            from . import adaptadores as AD
            aid = AD.detectar(ob); ad = AD.crear(aid, ob, {"carpeta": carpeta_ls, "modo_cara": a.modo_cara})
            inf = ad.preparar(centro_uv=tuple(a.uv), rehacer=True) if (a.uv and aid == "mecabricks") else ad.preparar()
        elif a.orden == "expresion":
            aj = {"carpeta": carpeta_ls, "modo_cara": a.modo_cara}
            ov = _overrides_cli(a)
            tramos = json.loads(a.tramos) if a.tramos else None
            if tramos is not None or (a.inicio is not None and a.fin is not None):
                f0 = a.inicio if a.inicio is not None else 1
                f1 = a.fin if a.fin is not None else max(f0 + 48, max((t[0] for t in (tramos or [])), default=f0) + 24)
                inf = SV.aplicar_actuacion(
                    ob, f0, f1, tramos=tramos, defecto=a.expresion, fps=a.fps, adaptador=a.adaptador,
                    en_dos=not a.en_uno, paridad=a.paridad, parpadeo=not a.sin_parpadeo,
                    mirada_auto=a.mirada_auto, tocar_boca=not a.sin_boca, overrides=ov, ajustes=aj,
                )
            else:
                inf = SV.poner_expresion(
                    ob, expresion=a.expresion, fotograma=a.fotograma, adaptador=a.adaptador,
                    overrides=ov, tocar_boca=not a.sin_boca, ajustes=aj,
                )
        else:
            d = N.cargar(a.json) if a.json else SV.analizar(a.audio, _texto(a), a.modelo, usar_cache=not a.sin_cache)
            sc = bpy.context.scene; fps = a.fps or sc.render.fps / sc.render.fps_base
            aj = json.loads(a.ajustes) if a.ajustes else {}
            if a.fuera != "AUTO": aj["fuera"] = a.fuera
            aj.setdefault("carpeta", carpeta_ls)
            aj.setdefault("modo_cara", a.modo_cara)
            aj.setdefault("animar_cara", not a.sin_cara)
            aj.setdefault("parpadeo", not a.sin_parpadeo)
            aj.setdefault("mirada_auto", a.mirada_auto)
            emos = json.loads(a.emociones) if a.emociones else None
            inf = SV.aplicar(ob, d, a.inicio, fps, a.adaptador, a.emocion, emos, not a.en_uno, a.paridad,
                             a.anticipacion / 1000.0, a.minimo, aj)
            SV.guardar_en_blend(d, f"LipSync · {ob.name}")

        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=out)
        print("LIPSYNC " + json.dumps(dict(salida=out, **{k: v for k, v in inf.items() if k != "preparado"}), ensure_ascii=False, default=str))
        return 0
    except SystemExit as e:
        print(e, file=sys.stderr); return 1
    except Exception:
        import traceback; traceback.print_exc(); return 1

_MANEJADOR = None

def register():
    import bpy
    global _MANEJADOR
    _MANEJADOR = bpy.utils.register_cli_command("lipsync", ejecutar)

def unregister():
    import bpy
    global _MANEJADOR
    if _MANEJADOR is not None: bpy.utils.unregister_cli_command(_MANEJADOR); _MANEJADOR = None
