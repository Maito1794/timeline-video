"""Fase 2: python3 hacer_video.py. Necesita viajes_AÑO.json aprobado."""
import subprocess,zipfile,re
from comun import *
import aprobado
from aprobado import TMP
def py(f,*a,**k): print('·',f,*a,flush=True);subprocess.run([sys.executable,str(RAIZ/f),*map(str,a)],check=True,**k)
if not (RAIZ/'bmx').exists():
    subprocess.run([sys.executable,'-m','pip','download','basemap-data-hires','--no-deps','-q','-d',str(TMP/'bm')],check=True);zipfile.ZipFile(next((TMP/'bm').glob('basemap_data_hires*.whl'))).extractall(RAIZ/'bmx')
if not (RAIZ/'GELO.ttf').exists(): py('fuentes.py')
reg=open(TMP/'registro.txt','w');py('plan.py',stdout=reg);py('cam.py',stdout=reg);py('met.py');py('tiles.py');py('pyr.py',stdout=reg);py('chk.py')
from cam import NF
n=max(1,min(os.cpu_count() or 1,6));c=[round(NF*i/n/60)*60 for i in range(n)]+[NF];P=[(TMP/f's{i}.mp4',subprocess.Popen([sys.executable,str(RAIZ/'render.py'),'r',str(a),str(b),str(TMP/f's{i}.mp4')])) for i,(a,b) in enumerate(zip(c,c[1:])) if b>a]
for f,p in P:
    if p.wait(): sys.exit('Falló el render')
(TMP/'l.txt').write_text(''.join(f"file '{f}'\n" for f,_ in P));o=SAL/(re.sub(r'[^\w.-]+','_',TITULO).strip('_')+'.mp4')
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',str(TMP/'l.txt'),'-c','copy','-movflags','+faststart',str(o)],check=True)
d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(o)]));assert 27.9<=d<=30.05,d
print(f'Listo: {o} ({d:.1f} s, {o.stat().st_size/1e6:.0f} MB)')
