"""Mide cambios entre fotogramas y produce una hoja de candidatos a corte."""
from pathlib import Path
import subprocess, numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
video=root/'referencia.mp4'
raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(video),'-vf','scale=160:90','-pix_fmt','rgb24','-f','rawvideo','-'])
imgs=np.frombuffer(raw,np.uint8).reshape(-1,90,160,3)
delta=np.abs(np.diff(imgs.astype('int16'),axis=0)).mean(axis=(1,2,3))
np.savetxt(root/'cambios.csv',np.column_stack((np.arange(2,len(imgs)+1),delta)),fmt='%d,%.3f',header='fotograma,diferencia',comments='')
cuts=[0]+[i+1 for i,d in enumerate(delta) if d>10 and d==max(delta[max(i-4,0):i+5])]
print(len(imgs),len(cuts),cuts)
def hoja(ids,path):
    im=Image.new('RGB',(960,110*((len(ids)+5)//6)))
    draw=ImageDraw.Draw(im)
    for j,i in enumerate(ids):
        x,y=j%6*160,j//6*110
        im.paste(Image.fromarray(imgs[min(i+3,len(imgs)-1)]),(x,y))
        draw.text((x,y+90),str(i+1),fill='white')
    im.save(path,quality=90)
hoja(cuts,root/'candidatos.jpg')
hoja(range(0,len(imgs),48),root/'muestreo.jpg')
