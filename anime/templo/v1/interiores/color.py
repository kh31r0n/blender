"""Piedra, metales, tela, agua y llamas para EEVEE."""
import bpy
from pigmentos import M
import tema_anime as T
from pintura import t,mix,mat,escala,sombra,toque,G,banda
from templo import ordenar

def transparencia(m,g,c,f):
    m.surface_render_method="BLENDED"
    e=g.n("ShaderNodeEmission")
    g.con(c,e.inputs[0])
    s=g.n("ShaderNodeMixShader")
    for x,v in enumerate([f,g.n("ShaderNodeBsdfTransparent").outputs[0],e.outputs[0]]):
        g.con(v,s.inputs[x])
    g.con(s.outputs[0],g.n("ShaderNodeOutputMaterial").inputs[0])

def pintar():
    M.update({m.name[9:]:m for m in bpy.data.materials if m.name.startswith("Templo · ")})
    cal="Crema casa"
    mar="Crema cálida"
    # Las lámparas y los vanos iluminan la misma paleta y los mismos personajes.
    g=G("Interiores · Tinta y luz reflejada")
    oscuro=g.entra("Penumbra","C")
    claro=g.entra("Luz","C")
    oro=g.entra("Pulido",val=0)
    madera=g.entra("Veta",val=1)
    pos=g.n("ShaderNodeNewGeometry")
    p=pos.outputs["Position"]
    normal=pos.outputs["Normal"]
    x,y,z=g.xyz(p)
    nx,ny,nz=g.xyz(normal)
    uv=g.vec(g.suma(x,g.por(y,.87)),g.por(g.suma(z,g.por(y,.38)),madera))
    mancha=toque(g,uv,1.26,1.31)
    fino=g.ruido(g.gira(uv,.14),24)
    desvio=g.suma(g.por(g.resta(mancha,.5),.41),g.por(g.resta(fino,.5),.28))
    d=g.n("ShaderNodeBsdfDiffuse")
    d.inputs[0].default_value=(1,1,1,1)
    l=g.n("ShaderNodeShaderToRGB")
    g.con(d.outputs[0],l.inputs[0])
    rojo,verde,azul=g.rgb(l.outputs[0])
    luz=g.suma(g.por(rojo,.7),g.por(azul,.3))
    luz=g.m("MAXIMUM",g.suma(luz,g.por(desvio,.13)),0)
    brillo=g.m("POWER",luz,.70)
    c=g.mezcla(g.rampa(brillo,.028,.92,.016,.95),oscuro,claro)
    c=escala(g,c,g.suma(g.rampa(brillo,0,1.5,.62,1.16),g.por(nz,.145)))
    calidez=g.rampa(g.resta(rojo,azul),.06,.52,0,.68)
    c=g.mezcla(calidez,c,g.vm("MULTIPLY",c,(1.43,.80,.51)))
    c=g.mezcla(g.rampa(g.resta(azul,rojo),.05,.45,0,.72),c,g.vm("MULTIPLY",c,(.69,1.,1.33)))
    c=g.mezcla(g.rampa(brillo,1.15,1.87,0,.32),c,t("Flor crema"))
    rx,ry,rz=g.xyz(g.vm("REFLECT",pos.outputs["Incoming"],normal))
    f=g.suma(g.por(rx,5.42),g.suma(g.por(ry,3.1),g.por(rz,7.4)))
    reflex=g.suma(g.por(g.m("SINE",f),.78),g.por(g.m("SINE",g.por(f,2.26)),.46))
    reflex=g.suma(reflex,g.por(desvio,.48))
    metal=escala(g,c,g.rampa(reflex,-1,.6,.48,1.38))
    metal=g.mezcla(g.rampa(reflex,.45,.67,0,.52),metal,t("Concha dorada","Claro"))
    metal=g.mezcla(g.rampa(reflex,.86,.96,0,.93),metal,t("Flor crema","Sol",1.68))
    c=g.mezcla(oro,c,metal)
    c=escala(g,c,g.suma(.87,desvio))
    c=sombra(g,c,1.05,.77)
    c=g.mezcla(g.rampa(g.n("ShaderNodeCameraData").outputs["View Distance"],5,30,0,.088),c,t("Luz de vela"))
    g.sale(Color=("C",c))
    ordenar(g.t)
    grupo=g.t
    def pigmento(n,base,osc,clar=None,metal=0,veta=1,tam=None):
        m,g=mat("Interior · "+n,base)
        c=g.grupo(grupo,Penumbra=osc,Luz=clar or t(base),Pulido=metal,Veta=veta)[0]
        if tam:
            geo=g.n("ShaderNodeNewGeometry")
            p=geo.outputs["Position"]
            x,y,z=g.xyz(p)
            suelo=n.startswith("Losa")
            uv=g.vec(x,y) if suelo else g.vec(g.suma(x,y),z)
            r=g.ruido(uv,3.1)
            q=g.n("ShaderNodeTexBrick",label="Junta de cal")
            q.offset=0 if suelo else .50
            q.offset_frequency=2
            q.squash=1 if suelo else .85
            q.squash_frequency=3
            g.con(g.vm("ADD",uv,g.vec(g.por(r,.013),g.por(r,.009))),q.inputs[0])
            for k,v in [("Scale",1.),("Mortar Size",.009),("Mortar Smooth",.49),("Brick Width",tam[0]),("Row Height",tam[1])]:
                q.inputs[k].default_value=v
            q.inputs["Color1"].default_value=(.84,.84,.84,1)
            q.inputs["Color2"].default_value=(1.14,1.14,1.14,1)
            q.inputs["Mortar"].default_value=(.47,.47,.47,1)
            c=escala(g,c,g.rgb(q.outputs["Color"])[0])
        T._sale(g,c)
        M[n]=m
        ordenar(g.t)
    sombra_cal=mix(t("Cuerda de yute","Medio"),t("Carbón"),.59)
    pardo=mix(t("Tinta sepia","Medio"),t("Carbón","Sombra"),.38)
    pigmento("Piedra",cal,sombra_cal,t(cal,"Claro"),tam=(1.16,.52))
    pigmento("Losa","Lino crudo",sombra_cal,t(cal,"Claro"),tam=(1.04,.88))
    pigmento("Losa pulida",mar,t("Lino crudo","Sombra",.78),t("Flor crema"),.065,tam=(1.55,1.55))
    pigmento("Sillar",mar,sombra_cal,t(mar))
    pigmento("Marfil","Nieve lila",t("Lino crudo","Sombra",.82),t("Flor crema"))
    pigmento("Canto","Madera dorada",t("Castaño","Medio"),t("Cuerda de yute"))
    pigmento("Nogal","Caoba",t("Tinta sepia","Sombra"),t("Caoba"),veta=6)
    pigmento("Roble","Corteza cálida",pardo,t("Castaño","Claro"),veta=5.7)
    pigmento("Talla","Pardo oso",t("Castaño","Medio"),t("Corteza cálida","Claro"),veta=3.8)
    pigmento("Lámina","Mostaza",t("Corteza cálida","Medio"),t("Concha dorada","Claro"),.2)
    pigmento("Oro fino","Mostaza",t("Corteza cálida"),t("Concha dorada","Claro"),.95)
    pigmento("Bordado","Trigo",t("Corteza cálida"),t("Flor crema"),.25)
    pigmento("Latón","Corteza cálida",t("Caoba","Medio"),t("Concha dorada"),.36)
    pigmento("Hierro","Carbón",t("Carbón","Sombra",.47),t("Teja pizarra"),.09)
    pigmento("Plata","Gris piedra",t("Gris luna","Medio"),t("Bruma azul"),.20)
    pigmento("Velo","Violeta noche",mix(t("Noche azul","Sombra"),t("Violeta noche","Sombra"),.45),t("Violeta tarde"))
    pigmento("Carmesí","Granate",t("Granate","Sombra"),t("Granate"))
    pigmento("Azul","Añil",t("Noche azul","Sombra"),t("Añil"))
    pigmento("Lino","Lino crudo",sombra_cal,t("Lino crudo","Claro"))
    pigmento("Miga","Teja miel",t("Corteza cálida","Medio"),t("Teja miel","Claro"))
    pigmento("Greda","Teja vieja",t("Castaño","Medio"),t("Teja vieja"))
    pigmento("Húmedo","Verde mar",mix(t("Noche azul","Sombra"),t("Selva turquesa","Sombra"),.7),t("Salvia pálida"),tam=(1.26,.64))
    for n,b,f in [("Llama","Flor crema",2.46),("Ascuas","Zorro",1.38),("Interior del fuego","Flor de guayacán",1.66),("Ámbar","Naranja rana",1.61),("Vano de luz","Crema cálida",2.6),("Día","Bruma azul",1.94),("Espuma","Menta de claro",1.14)]:
        M[n]=T.plano("Interior · "+n,b,oscuro=f)
    for n in ["Rayo","Humo blanco","Agua"]:
        m,g=mat("Interior · "+n,mar)
        p=g.n("ShaderNodeTexCoord").outputs["Object"]
        x,y,z=g.xyz(p)
        r=toque(g,g.vec(g.suma(x,y),z),1.8,1.8)
        if n=="Rayo":
            c=t("Flor crema","Sol",1.6)
            f=g.por(g.rampa(z,0,1.4,.116,0),g.rampa(r,.18,.74,.50,1))
            f=g.por(f,g.rampa(g.n("ShaderNodeLayerWeight").outputs["Facing"],.62,.04,.024,1))
        elif n=="Humo blanco":
            c=t("Crema cálida","Sol",1.39)
            f=g.por(g.rampa(z,0,4,.47,0),g.rampa(r,.20,.70,.07,1))
        else:
            uv=g.vec(x,y)
            g1=toque(g,g.gira(uv,-.41),.69,3.7)
            v=g.n("ShaderNodeTexVoronoi",feature="DISTANCE_TO_EDGE",voronoi_dimensions="2D")
            g.con(g.vm("ADD",uv,g.vec(g.por(g1,.56),g.por(g1,.30))),v.inputs[0])
            v.inputs["Scale"].default_value=1.46
            c=banda(g,g1,[(.12,t("Selva honda")),(.44,t("Verde mar")),(.74,t("Turquesa")),(.85,t("Menta de claro"))])
            c=g.mezcla(g.rampa(v.outputs[0],.012,.046,.36,0),c,t("Menta de claro"))
            f=g.rampa(g1,.12,.9,.59,.78)
        transparencia(m,g,c,f)
        M[n]=m
        ordenar(g.t)

