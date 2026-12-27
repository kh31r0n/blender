"""Prueba. Lo mismo para el pelo, con la lámina de tres vistas. Uso: python3 2_calco_pelo.py CARPETA"""
import os, sys; AQUI = os.path.dirname(os.path.abspath(__file__)); ANIME = os.path.dirname(os.path.dirname(AQUI)); SAL = os.path.abspath(sys.argv[-1]) + '/'
from PIL import Image, ImageFilter; import numpy as np
im=Image.open(ANIME + "/referencia/jesus_cara_tres_vistas.jpg").convert("RGB"); W,H=im.size; k=2; g=im.resize((W*k,H*k),Image.LANCZOS); a=np.asarray(g).astype(float); L=a@[.299,.587,.114]
B=lambda x,r:np.asarray(Image.fromarray(np.clip(x,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(float); paso=lambda x,a_,b_:(lambda t:t*t*(3-2*t))(np.clip((x-a_)/(b_-a_),0,1))
md=B(L,3*k); f=B(L,.3*k); tin=paso(md-f,8,18)*paso(f,62,42); s=1-paso(f,52,72); br=paso(f,102,122)*(L<165); Image.fromarray((np.stack([tin,s,br],-1)*255).astype(np.uint8)).save(SAL + "calco_pelo.png")
