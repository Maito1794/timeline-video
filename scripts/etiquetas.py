"""Coloca los nombres sin posiciones puestas a mano: prueba varias por lugar y elige las que pisan menos líneas, puntos y otros nombres.
Cada posición es (dx, dy, ancla): desplazamiento en px desde el punto, línea base del texto y lado al que se ancla."""
import numpy as np,skia
from aprobado import RAIZ
_F=skia.Font(skia.Typeface.MakeFromFile(str(RAIZ/'OSB.ttf')),31)
ancho=lambda s,t:_F.measureText(s)*t/31
CERCA=[(18,11,0,0),(-18,11,1,.6),(16,-13,0,.5),(-16,-13,1,.9),(16,38,0,.6),(-16,38,1,1),(0,-22,.5,1),(0,48,.5,1.2)]
LEJOS=[(d*np.cos(a),d*np.sin(a)+11,.5-.5*np.sign(round(np.cos(a),2)),3+d/22) for d in(58,95,140,190) for a in np.radians(np.arange(0,360,30))]
ZONA=[(d*np.cos(a),d*np.sin(a)+11,.5-.5*np.sign(round(np.cos(a),2)),d/60) for d in(130,170,215,265,320) for a in np.radians(np.arange(0,360,20))]
def coloca(nombres,P,lineas,t,cand,borde=None):
    """P: puntos en px. lineas: puntos de las rutas en px, ya muestreados"""
    global COSTE
    n=len(P);P=np.array(P,float);V=np.array([c[:3] for c in cand],float);D=np.array([c[3] for c in cand],float);w=np.array([ancho(s,t) for s in nombres])
    x0=P[:,0,None]+V[:,0]-w[:,None]*V[:,2];y1=P[:,1,None]+V[:,1];B=np.stack([x0,y1-.78*t,x0+w[:,None],y1+.2*t],-1)      # caja de cada nombre en cada posición
    # líneas tapadas: conteo de celdas de 6 px con suma acumulada
    C=6.;lo=np.minimum(B[...,:2].min((0,1)),P.min(0))-50;hi=np.maximum(B[...,2:].max((0,1)),P.max(0))+50;m=np.ceil((hi-lo)/C).astype(int)+2;I=np.zeros((m[0]+1,m[1]+1),np.int32)
    if len(lineas):
        q=np.floor((lineas-lo)/C).astype(int);q=q[((q>=0)&(q<m)).all(1)];g=np.zeros(m,np.int32);g[q[:,0],q[:,1]]=1;I[1:,1:]=g.cumsum(0).cumsum(1)
    a=np.clip(np.floor((B[...,:2]-4-lo)/C).astype(int),0,m);b=np.clip(np.ceil((B[...,2:]+4-lo)/C).astype(int),0,m)
    K=D+.55*(I[b[...,0],b[...,1]]-I[a[...,0],b[...,1]]-I[b[...,0],a[...,1]]+I[a[...,0],a[...,1]])
    # puntos: que no tape ninguno y que no parezca el nombre de otro
    dx=P[None,None,:,0]-np.clip(P[None,None,:,0],B[...,0,None],B[...,2,None]);dy=P[None,None,:,1]-np.clip(P[None,None,:,1],B[...,1,None],B[...,3,None]);d=np.hypot(dx,dy)
    propio=np.maximum(d[np.arange(n),:,np.arange(n)],14);otro=70*np.clip(1.5-d/propio[...,None],0,1);otro[np.arange(n),:,np.arange(n)]=0
    K+=300*((abs(dx)<11)&(abs(dy)<11)).sum(-1)+otro.sum(-1)
    if borde: K+=2000*((B[...,0]<borde[0])|(B[...,2]>borde[2])|(B[...,1]<borde[1])|(B[...,3]>borde[3]))
    # parejas: nombres que se pisan o líneas guía que cruzan otro nombre
    G=np.stack([np.clip(P[:,0,None],B[...,0],B[...,2]),np.clip(P[:,1,None],B[...,1],B[...,3])],-1);lejos=np.hypot(*np.moveaxis(G-P[:,None],-1,0))>30;U=np.linspace(.15,1,10)[:,None]
    S=P[:,None,None]+(G-P[:,None])[:,:,None]*U                                                       # n × candidatos × muestras × 2
    par={}
    for i in range(n):
        for j in range(i+1,n):
            if abs(P[i,0]-P[j,0])>900 or abs(P[i,1]-P[j,1])>520: continue
            A,Z=B[i][:,None],B[j][None];M=90.*((np.minimum(A[...,2],Z[...,2])-np.maximum(A[...,0],Z[...,0])>-5)&(np.minimum(A[...,3],Z[...,3])-np.maximum(A[...,1],Z[...,1])>-5))
            for (u,v,tr) in((i,j,False),(j,i,True)):
                s=S[u][:,None];b_=B[v][None,:,None];c=(((s[...,0]>b_[...,0])&(s[...,0]<b_[...,2])&(s[...,1]>b_[...,1])&(s[...,1]<b_[...,3])).any(-1)&lejos[u][:,None])*40.;M=M+(c.T if tr else c)
            par[i,j]=M;par[j,i]=M.T
    vec=[[j for j in range(n) if (i,j) in par] for i in range(n)];R=np.random.default_rng(1);mejor=None
    for it in range(30):
        s=K.argmin(1) if it==0 else np.array([R.choice(np.argsort(k)[:10]) for k in K])
        for _ in range(15):
            ch=False
            for i in R.permutation(n):
                z=K[i]+sum((par[i,j][:,s[j]] for j in vec[i]),np.zeros(len(cand)));a=int(z.argmin())
                if z[a]<z[s[i]]-1e-9: s[i]=a;ch=True
            if not ch: break
        c=K[np.arange(n),s].sum()+.5*sum(par[i,j][s[i],s[j]] for i in range(n) for j in vec[i])
        if mejor is None or c<mejor[0]-1e-9: mejor=(float(c),s.copy())
    COSTE=mejor[0];return [tuple(float(x) for x in V[a]) for a in mejor[1]]
def muestrea(X,paso):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];t=np.arange(0,d[-1]+paso,paso);return np.c_[np.interp(t,d,X[:,0]),np.interp(t,d,X[:,1])]
