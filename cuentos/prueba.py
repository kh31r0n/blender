import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pintar import *
A = sys.argv[sys.argv.index("--") + 1:]; est, sal = A[0], A[1]
yo = [dict(genero="nina", piel="trigueña", peinado="coletas", ropa="vestido"), dict(genero="nino", piel="oscura", peinado="rizado", ropa="overol"), dict(genero="nina", piel="morena", peinado="trenzas", ropa="abrigo"), dict(genero="nino", piel="clara", peinado="puntas", ropa="impermeable")]
sc = escena(est, 1800, 760); sc.render.film_transparent = False; sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0; q = yo + list(D["secundarios"]); ps = ["quieto", "feliz", "habla", "triste", "camina", "ofrece", "piensa", "feliz", "quieto", "duerme"]
camara(sc, 900, (405, 170)); t0 = time.time()
for f, fila in enumerate((ps, ps[::-1])):
    for i, w in enumerate(q): PersonajeM(w, fila[i], est).pose(Matrix.Translation((i * 90, 0, 170 - f * 170)), .1)

me = bpy.data.meshes.new('f'); me.from_pydata([(-200, 60, -400), (1200, 60, -400), (1200, 60, 900), (-200, 60, 900)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new('f', me); sc.collection.objects.link(fo); mm = bpy.data.materials.new('f'); mm.node_tree.nodes.clear(); G = Nodos(mm.node_tree); e = G.n('ShaderNodeEmission'); e.inputs[0].default_value = lin('#FBE6C4'); G.con(e.outputs[0], G.n('ShaderNodeOutputMaterial').inputs[0]); me.materials.append(mm); bpy.context.view_layer.update(); t1 = time.time(); sc.render.filepath = sal; bpy.ops.render.render(write_still=True); t2 = time.time(); bpy.ops.render.render(write_still=True); print("TIEMPOS", round(t1 - t0, 2), round(t2 - t1, 2), round(time.time() - t2, 2))
