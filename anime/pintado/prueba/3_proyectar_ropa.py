"""Prueba. Fija las láminas a la túnica y el manto con la cámara del dibujo. Uso: blender -b ../../Jesus_anime_v2.blend --factory-startup -P 3_proyectar_ropa.py -- CARPETA  (escribe CARPETA/ropa.blend)"""
import os, sys; AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(os.path.dirname(AQUI)); SAL = os.path.abspath(sys.argv[-1]) + '/'
import bpy, numpy as np, sys, math
from mathutils import Vector
S=SAL; D=np.load(ANIME+"/construido/ropa.npz"); MM,EJE,SUELO,DC,ZC=.00166,433,1088,5.8,1.55
def ver(P): k=1+P[:,1]/DC; return np.stack([P[:,0]/k/MM+EJE, SUELO-(ZC+(P[:,2]-ZC)/k)/MM],1)
from mathutils.bvhtree import BVHTree
for ob,k,mat in (("Túnica","tunica","Lino"),("Manto","manto","Lana")):
    o=bpy.data.objects[ob]; me=o.data; V=D[k+"_v"].astype(float); assert len(V)==len(me.vertices)
    F=[tuple(int(i) for i in f if i>=0) for f in D[k+"_f"]]; q=ver(V); q=np.stack([q[:,0]/864,1-q[:,1]/1152],1); lv=np.empty(len(me.loops),int); me.loops.foreach_get("vertex_index",lv)
    me.uv_layers.new(name="Frente").data.foreach_set("uv",q[lv].astype(np.float32).ravel())
    # peso: normal hacia la cámara y visible (sin nada de la misma prenda delante)
    cam=np.array([0,-DC,ZC]); b=BVHTree.FromPolygons([Vector(v) for v in V],F); N=np.zeros_like(V); T=np.array([f[:3] for f in F]); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for f,m in zip(F,n):
        for i in f: N[i]+=m
    N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); d=cam-V; L=np.linalg.norm(d,axis=1,keepdims=True); d/=L; c=(N*d).sum(1); vis=np.array([b.ray_cast(Vector(v+u*.004),Vector(u),3.)[0] is None if x>0 else False for v,u,x in zip(V,d,c)]); w=np.clip((c-.15)/.25,0,1)*vis
    me.attributes.new("peso_frente","FLOAT","POINT").data.foreach_set("value",w.astype(np.float32)); print("PRO",ob,"visible %.0f %%"%(100*(w>.5).mean()))
    m=bpy.data.materials[mat]; t=m.node_tree; nn=t.nodes; ln=t.links; em=next(x for x in nn if x.type=="EMISSION"); viejo=em.inputs[0].links[0].from_socket
    im=nn.new("ShaderNodeTexImage"); im.image=bpy.data.images.load(S+f"calco_{k}.png"); im.image.colorspace_settings.name="Non-Color"; im.extension="EXTEND"; uv=nn.new("ShaderNodeUVMap"); uv.uv_map="Frente"; ln.new(uv.outputs[0],im.inputs[0]); sp=nn.new("ShaderNodeSeparateColor"); ln.new(im.outputs[0],sp.inputs[0]); at=nn.new("ShaderNodeAttribute"); at.attribute_name="peso_frente"
    # quita la sombra pintada anterior: el atributo «sombra» pasa a 0 donde manda la lámina
    fig=next(x for x in nn if x.type=="GROUP" and x.node_tree.name.startswith("Anime: figura")); col=lambda n: (fig.inputs[n].links[0].from_socket if fig.inputs[n].links else None, fig.inputs[n].default_value)
    def mezcla(f,a,b_):
        x=nn.new("ShaderNodeMix"); x.data_type="RGBA"; s=[i for i in x.inputs if i.type=="RGBA"]; 
        for sk,v in ((x.inputs[0],f),(s[0],a),(s[1],b_)):
            if hasattr(v,"is_output"): ln.new(v,sk)
            else: sk.default_value=v
        return next(z for z in x.outputs if z.type=="RGBA")
    def por(a,b_,op="MULTIPLY"):
        x=nn.new("ShaderNodeMath"); x.operation=op
        for i,v in enumerate((a,b_)):
            if hasattr(v,"is_output"): ln.new(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[0]
    s=lambda n: col(n)[0] or tuple(col(n)[1]); luz=fig.outputs["Luz"]; W=at.outputs["Fac"]
    base=mezcla(luz,s("Medio"),s("Sol")); base=mezcla(por(sp.outputs["Blue"],luz),base,s("Claro")); base=mezcla(sp.outputs["Green"],base,mezcla(luz,s("Sombra"),s("Medio"))); base=mezcla(por(sp.outputs["Red"],.92),base,(.012,.004,.003,1))
    ln.new(mezcla(W,viejo,base),em.inputs[0])
for n in ("Tinta del manto","Tinta de la túnica"): bpy.data.objects[n].hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=S+"ropa.blend",compress=True,copy=True)
