"""Pinta cielos originales con ruido multiescala y nubes estratificadas."""
import numpy as np
from PIL import Image
from pathlib import Path
rng=np.random.default_rng(215)
W,H=2560,1280
x,y=np.meshgrid(np.linspace(0,1,W,dtype='f'),np.linspace(0,1,H,dtype='f'))
def ruido(w,h):
    return np.asarray(Image.fromarray(rng.normal(size=(h,w)).astype('f')).resize((W,H),Image.Resampling.BICUBIC))
f=sum(ruido(12*2**i,44*2**i)*.58**i for i in range(6))
g=ruido(6,9)
def rgb(c):return np.array(list(bytes.fromhex(c)),dtype='f')
for k,p in enumerate(['123369 377bc3 ffebbc fff3d5 b9c8d9','060e2b 19346a 627ba2 7997c3 344978','16264b 356096 ffc77e ffdb95 595975','261848 824780 ff794c ffa362 643d77','351446 b34960 ffac76 ffa16f 9b4979']):
    a,b,c,d,e=map(rgb,p.split())
    t=np.clip(y*1.75,0,1)[...,None]
    sky=a+(b-a)*t+(c-b)*np.clip((y-.32)*4.6,0,1)[...,None]**1.6
    val=f+.46*g-(1.48 if k<2 else .57)-np.maximum(.38-y,0)*4
    light=np.clip((f-np.roll(f,-7,axis=0))*(-1 if k>=2 else 1)*1.4+.24,0,1)
    cloud=e+(d-e)*light[...,None]
    sky+=(cloud-sky)*np.clip(val*5,0,1)[...,None]*np.clip((.55-y)*22,0,1)[...,None]
    if k==3:
        sea=rgb('664478')+np.clip((f+.5*g)*.29+.5,0,1)[...,None]*(rgb('ed97a6')-rgb('664478'))
        sky+=(sea-sky)*np.clip((y-.55)*10,0,1)[...,None]
    Image.fromarray(np.clip(sky+rng.normal(0,1.25,(H,W,1)),0,255).astype('uint8')).save(Path(__file__).with_name('cielo%d.jpg'%k),quality=96)
