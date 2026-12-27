"""Prueba. Saca de jesus_cuerpo.jpg una lámina por prenda: R tinta, G sombra, B brillo. Uso: python3 1_calco_ropa.py CARPETA"""
import os, sys; AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(os.path.dirname(AQUI)); SAL = os.path.abspath(sys.argv[-1]) + '/'
from PIL import Image, ImageFilter; import numpy as np
im=Image.open(ANIME + "/referencia/jesus_cuerpo.jpg").convert("RGB"); W,H=im.size; k=3
g=im.resize((W*k,H*k),Image.LANCZOS); a=np.asarray(g).astype(float); L=a@[.299,.587,.114]; B=lambda x,r:np.asarray(Image.fromarray(np.clip(x,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(float)
paso=lambda x,a_,b_:(lambda t:t*t*(3-2*t))(np.clip((x-a_)/(b_-a_),0,1))
r=a[...,0]-a[...,2]
manto=(r>45)&(a[...,0]>a[...,1]*1.45); lino=(r<75)&(a[...,0]>=a[...,2]+8)&(a[...,0]<a[...,1]*1.25)
for n,m,sol,som in (("manto",manto,115,70),("tunica",lino,205,150)):
    md=B(L,2.2*k); fino=B(L,.35*k); tin=paso(md-fino,9,20)*paso(fino,130 if n=="tunica" else 78,95 if n=="tunica" else 58)
    s=1-paso(B(L,.9*k),som,sol-8); br=paso(B(L,.9*k),sol+8,sol+26); o=np.stack([tin,s,br],-1); Image.fromarray((o*255).astype(np.uint8)).save(SAL + f"calco_{n}.png"); print(n,"lum de la zona",np.percentile(L[m],[5,25,50,75,95]).round())
