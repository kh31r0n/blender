from PIL import Image,ImageFont,ImageDraw
import csv
from pathlib import Path
base=Path(__file__).resolve().parent
rows=list(csv.DictReader(open(base/'planos.csv')))
seen=set()
ids=[]
for row in rows:
    key=row['decorado'],row['camara']
    if key not in seen:ids.append(int(row['inicio']))
    seen.add(key)
def hoja(frames,n,w,path):
    h=w*9//16
    im=Image.new('RGB',(24+n*(w+16),86+((len(frames)+n-1)//n)*(h+51)),'#151926')
    d=ImageDraw.Draw(im)
    def fuente(sz):return ImageFont.truetype('DejaVuSans.ttf',sz)
    d.text((20,18),'21:13 – 23:34    /    Escenarios    ·    24 fps',font=fuente(26),fill='#ffd596')
    for j,f in enumerate(frames):
        row=next(r for r in rows if int(r['inicio'])==f)
        x,y=20+j%n*(w+16),70+j//n*(h+51)
        im.paste(Image.open(base/'previas'/('%04d.png'%f)).resize((w,h)),(x,y))
        d.text((x,y+h+8),f"{f:04}   {row['decorado']}   /   {row['camara']}",font=fuente(15),fill='#ede7db')
    im.save(base/path,quality=93)
hoja([48,241,1324,2331,2276,2886],2,576,'Escenarios.jpg')
hoja(ids,4,352,'Camaras.jpg')
with open(base/'fotogramas.csv','w') as file:
    w=csv.writer(file)
    w.writerow(['frame_blender','TC_original_MM:SS:FF','plano','frame_en_plano','decorado','camara','origen_X_m'])
    for row in rows:
        start=int(row['inicio'])
        for f in range(start,int(row['fin_inclusivo'])+1):
            sec,sub=divmod(1273*24+f-1,24)
            w.writerow([f,f'{sec//60:02}:{sec%60:02}:{sub:02}',row['plano'],f-start+1,row['decorado'],row['camara'],row['origen_X_m']])
