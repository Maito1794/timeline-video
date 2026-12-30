import numpy as np,pickle,os,sys,math,subprocess,concurrent.futures as cf,urllib.request,time
from cam import CX,CY_,CW,W,H,CY,NF
from aprobado import TMP,CFG,json
TD=TMP/'tiles';TD.mkdir(exist_ok=True)
CAPA=CFG.get('capa_satelital','s2cloudless-2024_3857')
ZMIN=int(np.clip(np.floor(np.log2(360/256*W/CW.max())),4,10))      # el nivel más lejano que hace falta
def need(z):
    n=2**z;S=set()
    for f in range(0,NF,2):
        w=CW[f];res=360/n/256   # grados por px de tesela
        if w/W>res*2.3: continue       # se usa este nivel solo si hace falta
        x0,x1=CX[f]-w/2,CX[f]+w/2;h=w*H/W;y0,y1=CY_[f]-CY*h,CY_[f]+(1-CY)*h
        m=.02*w
        for x in range(int((x0-m+180)/360*n),int((x1+m+180)/360*n)+1):
            for y in range(int((y0-m+180)/360*n),int((y1+m+180)/360*n)+1): S.add((z,x,y))
    return S
def get(j):
    src,z,x,y=j;p=TD/f'{src}_{z}_{x}_{y}.jpg'
    if os.path.exists(p) and os.path.getsize(p)>200: return 0
    u=(f'https://tiles.maps.eox.at/wmts/1.0.0/{CAPA}/default/g/{z}/{y}/{x}.jpg' if src=='eox' else f'https://raw.githubusercontent.com/freetiler/nasa-bluemarble/main/tiles/{z}/{x}/{y}.jpeg')
    for k in range(5):
        try:
            d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'timeline-video'}),timeout=40).read();open(p,'wb').write(d);return len(d)
        except Exception as e: time.sleep(1.5*(k+1));err=e
    return f'{j} {err}'
if __name__=='__main__':
    J=[]
    for z in range(ZMIN,15):
        s=need(z)
        if z==ZMIN: # todo lo visible
            n=2**z;S=set()
            for f in range(0,NF,2):
                w=CW[f];h=w*H/W
                for x in range(int((CX[f]-w/2-.05+180)/360*n),int((CX[f]+w/2+.05+180)/360*n)+1):
                    for y in range(int((CY_[f]-CY*h-.05+180)/360*n),int((CY_[f]+(1-CY)*h+.05+180)/360*n)+1):S.add((z,x,y))
            s=S
        print(z,len(s));J+=[('eox',*t) for t in s]
    ZB=min(8,ZMIN);n=2**ZB;bx=[(CX-CW/2).min()-.2,(CX+CW/2).max()+.2,(CY_-CY*CW*H/W).min()-.2,(CY_+(1-CY)*CW*H/W).max()+.2]
    J+=[('bm',ZB,x,y) for x in range(int((bx[0]+180)/360*n),int((bx[1]+180)/360*n)+1) for y in range(int((bx[2]+180)/360*n),int((bx[3]+180)/360*n)+1)]
    if '-n' in sys.argv: sys.exit()
    with cf.ThreadPoolExecutor(5) as ex: r=list(ex.map(get,J))
    mal=[x for x in r if isinstance(x,str)];print('MB',round(sum(x for x in r if isinstance(x,int))/1e6,1),'teselas',len(J),'fallos',len(mal))
    if mal: sys.exit(f'No se pudieron bajar {len(mal)} teselas, por ejemplo {mal[0]}. Si la red bloquea el dominio, permite tiles.maps.eox.at y raw.githubusercontent.com.')
    json.dump(dict(usa=[t for t in J],zmin=ZMIN,zb=ZB),open(TMP/'teselas.json','w'))
