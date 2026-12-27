import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decorados import *
from pintar import *
A = sys.argv[sys.argv.index("--") + 1:]; est, sal = A[0], A[1]; yo = dict(genero="nina", piel="trigueña", peinado="coletas", ropa="vestido"); sec = list(D["secundarios"])
for i, n in enumerate(A[2].split(",") if len(A) > 2 else ESCENARIOS):
    sc = escena(est, 960, 720, 12, False); t0 = time.time(); Decorado(n, est).pose(.2); t1 = time.time(); encuadre(sc)
    PersonajeM(yo, ["feliz", "habla", "piensa", "ofrece"][i % 4], est).pose(Matrix.Translation((-34, -30, -14)), .2); PersonajeM(sec[i % 6], ["quieto", "feliz", "camina"][i % 3], est).pose(Matrix.Translation((52, -30, -14)), .5)
    bpy.context.view_layer.update(); sc.render.filepath = f"{sal}_{n}.png"; bpy.ops.render.render(write_still=True); print("OK", n, round(t1 - t0, 1), round(time.time() - t1, 1), sum(len(o.data.polygons) for o in sc.objects if o.type == "MESH"))
