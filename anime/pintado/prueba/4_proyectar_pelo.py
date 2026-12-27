"""Prueba. Fija al pelo la lámina de las tres vistas, mezcladas según hacia dónde mira cada zona. Uso: blender -b CARPETA/ropa.blend --factory-startup -P 4_proyectar_pelo.py -- CARPETA  (escribe CARPETA/ropa_y_pelo.blend)"""
import os, sys; AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(os.path.dirname(AQUI)); SAL = os.path.abspath(sys.argv[-1]) + '/'
import sys,json; sys.path[:0]=[ANIME,ANIME+"/medidas"]
import bpy, numpy as np, cabeza as K, resolver_cara as R
from mathutils import Vector; from mathutils.bvhtree import BVHTree
S=SAL; J=json.load(open(ANIME+"/medidas/cara.json"))["camaras"]; o=bpy.data.objects["Pelo"]; me=o.data; n=len(me.vertices); v=np.empty(n*3); me.vertices.foreach_get("co",v); v=v.reshape(-1,3); q=np.stack([v[:,0]/K.U,(K.OJO_Z-v[:,2])/K.U,(K.OJO_Y-v[:,1])/K.U],1); lv=np.empty(len(me.loops),int); me.loops.foreach_get("vertex_index",lv)
c=np.array([0,10,-130.]); N=(q-c)*[1,.6,1]; N/=np.linalg.norm(N,axis=1,keepdims=True); b=BVHTree.FromPolygons([Vector(p) for p in q],[tuple(p.vertices) for p in me.polygons]); m=bpy.data.materials["Pelo"]; t=m.node_tree; nn,ln=t.nodes,t.links; em=next(x for x in nn if x.type=="EMISSION"); viejo=em.inputs[0].links[0].from_socket; pesos=[]
for vis in "FAB":
    if vis in J: s,yaw,pit,rol,tx,ty=J[vis]
    else: print("PRO sin cámara",vis,list(J)); continue
    M=R.giro(yaw,pit,rol); W=(q@M.T)*s+[tx,ty,0]; me.uv_layers.new(name="V"+vis).data.foreach_set("uv",np.stack([W[:,0]/1617,1-W[:,1]/608],1)[lv].astype(np.float32).ravel()); d=M.T@np.array([0,0,1.]); f=N@d; w=np.clip((f-.05)/.5,0,1)**2; pesos.append(w)
P=np.array(pesos); T=np.maximum(P.sum(0),1e-6); tot=np.clip(P.max(0)*3,0,1); P=P**3; P/=np.maximum(P.sum(0),1e-9)
def nodo(tipo,**k): x=nn.new(tipo); [setattr(x,a,b) for a,b in k.items()]; return x
suma=None; img=bpy.data.images.load(S+"calco_pelo.png"); img.colorspace_settings.name="Non-Color"
for vis,w in zip("FAB",P):
    me.attributes.new("p"+vis,"FLOAT","POINT").data.foreach_set("value",w.astype(np.float32)); uv=nodo("ShaderNodeUVMap",uv_map="V"+vis); tx=nodo("ShaderNodeTexImage",image=img); ln.new(uv.outputs[0],tx.inputs[0]); at=nodo("ShaderNodeAttribute",attribute_name="p"+vis); e=nodo("ShaderNodeVectorMath",operation="SCALE"); ln.new(tx.outputs[0],e.inputs[0]); ln.new(at.outputs["Fac"],e.inputs["Scale"])
    if suma is None: suma=e.outputs[0]
    else: a=nodo("ShaderNodeVectorMath",operation="ADD"); ln.new(suma,a.inputs[0]); ln.new(e.outputs[0],a.inputs[1]); suma=a.outputs[0]
me.attributes.new("peso_total","FLOAT","POINT").data.foreach_set("value",tot.astype(np.float32)); sp=nodo("ShaderNodeSeparateColor"); ln.new(suma,sp.inputs[0]); fig=next(x for x in nn if x.type=="GROUP" and x.node_tree.name.startswith("Anime: figura")); s=lambda n: fig.inputs[n].links[0].from_socket if fig.inputs[n].links else tuple(fig.inputs[n].default_value); luz=fig.outputs["Luz"]
def mez(f,a,b_):
    x=nodo("ShaderNodeMix",data_type="RGBA"); r=[i for i in x.inputs if i.type=="RGBA"]
    for sk,v in ((x.inputs[0],f),(r[0],a),(r[1],b_)):
        if hasattr(v,"is_output"): ln.new(v,sk)
        else: sk.default_value=v
    return next(z for z in x.outputs if z.type=="RGBA")
lin=lambda h:(*[((x/255+.055)/1.055)**2.4 for x in h],1); base=mez(luz,s("Medio"),s("Sol")); mm=nodo("ShaderNodeMath",operation="MULTIPLY"); ln.new(sp.outputs["Blue"],mm.inputs[0]); ln.new(luz,mm.inputs[1]); base=mez(mm.outputs[0],base,lin((170,121,91))); base=mez(sp.outputs["Green"],base,s("Sombra")); base=mez(sp.outputs["Red"],base,(.012,.004,.003,1)); at=nodo("ShaderNodeAttribute",attribute_name="peso_total"); ln.new(mez(at.outputs["Fac"],viejo,base),em.inputs[0])
print("PRO pelo listo"); bpy.ops.wm.save_as_mainfile(filepath=S+"ropa_y_pelo.blend",compress=True,copy=True)
