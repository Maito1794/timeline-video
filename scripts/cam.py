import pickle,numpy as np
from scipy.ndimage import gaussian_filter1d as gf
from aprobado import J,CFG,TMP,CASA,PL as PLANO,dt
trips,moves=pickle.load(open(TMP/'moves.pkl','rb'))
HOME=np.array(CASA);KN,KE=PLANO.k
FA=np.cos(np.radians(9.4))/np.cos(np.radians(HOME[0]))      # los anchos en grados se ajustan a la latitud, para que midan los mismos km
def merc(lat): return np.degrees(np.log(np.tan(np.pi/4+np.radians(lat)/2)))
def world(X):  # (km este, km norte) -> grados mercator (x lon, y merc hacia abajo)
    X=np.asarray(X,float);lon=HOME[1]+X[...,0]/KE;lat=HOME[0]+X[...,1]/KN
    return np.stack([lon,-merc(lat)],-1)
def cumd(X): return np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]
W,H=1080,1920;N0,NE=15,120;CY=.55
SLOW=1.0;HZ=0;HOLDS={}      # recorrido local más lento; pausa al llegar; pausa en cambios de zoom
kmpx=lambda w:w*KE/W
# --- tiempos ---
phases={}
for i,m in enumerate(moves):
    m['L']=cumd(m['X'])[-1]
# agrupa fases: fase local real = movimientos no regionales contiguos
grp=[];
for i,m in enumerate(moves):
    if grp and grp[-1]['reg']==m['reg']: grp[-1]['i'].append(i)
    else: grp.append(dict(reg=m['reg'],i=[i]))
def fr(m,w): return m['L']/(.64 if m['kind']=='paint' else 1.15)*w/WZ if w==WZ else m['L']/kmpx(w)/(42 if m['kind']=='paint' else 75)
WZ,WM,WR=.15*FA,.38*FA,.55*FA
for g in grp:
    if g['reg']: continue
    z=sum(fr(moves[i],WZ) for i in g['i']);g['zoom']=z>=48
    for i in g['i']: moves[i]['n']=fr(moves[i],WZ if (g['zoom'] or z>=12) else WM)
    g['mid']=not g['zoom'] and z>=12
    if not g['zoom']:  # sin zoom: que se vea, pero breve
        pass
PLC=[]
for q_ in J['lugares']:
    k_=np.array([(q_['lon']-HOME[1])*KE,(q_['lat']-HOME[0])*KN]);dm=min(float(np.hypot(*(m['X']-k_).T).min()) for m in moves)
    if q_['base'] or dm<6: PLC.append(dict(name=q_['nombre'],lat=q_['lat'],lon=q_['lon'],base=q_['base'],r=max(.8,dm+.4)))
    else: print('Lugar sin ruta cerca, no se dibuja:',q_['nombre'])
BASE=next((p['name'] for p in PLC if p['base']),'')
loc=sum(m['n'] for m in moves if not m['reg']);regkm=sum(m['L'] for m in moves if m['reg'])
# --- duración: SIEMPRE entre 28 y 30 s. Si no cabe a la velocidad normal, primero se usa hasta 30 s y después se acelera todo por igual
DMIN,DMAX=28.,30.;DUR=float(CFG.get('duracion_s',28));assert DMIN<=DUR<=DMAX,'duracion_s debe estar entre 28 y 30'
KPF=2.95;KPF0=.9                                  # km regionales por fotograma: máximo cómodo y mínimo
NF=int(round(DUR*30))
while NF<DMAX*30 and loc+regkm/KPF>NF-N0-NE-1: NF+=5
NT=NF-N0-NE;ACEL=max(1.,(loc+regkm/KPF)/(NT-1))
if ACEL==1 and loc+regkm/KPF0<NT-1 and loc>0: ACEL=max((loc+regkm/KPF0)/(NT-1),.05) if regkm<200 else 1.   # año con pocos km: más despacio
for m in moves:
    if not m['reg']: m['n']/=ACEL
loc/=ACEL;ABRE=min(1.25,max(1.,ACEL))             # al acelerar, la vista regional se abre como mucho hasta 0.75 grados
def layout(kpf):
    t=0
    for m in moves:
        if m['reg']: m['n']=m['L']/kpf
        m['f0']=t;t+=m['n'];m['f1']=t
    return t
def arrivals():
    # primera llegada a cada lugar, en tiempo base
    A=[]
    for p in PLC:
        if p['base']: continue
        k=np.array([(p['lon']-HOME[1])*KE,(p['lat']-HOME[0])*KN]);r=p.get('r',2.0);done=False
        for m in moves:
            d=np.hypot(*(m['X']-k).T);h=np.where(d<r)[0]
            if len(h):
                i=h[0]
                j=i
                while j<len(d) and d[j]<r: j+=1
                i+=int(np.argmin(d[i:j]))      # punto más cercano de esa pasada
                cd=cumd(m['X']);A.append((m['f0']+m['n']*cd[i]/cd[-1],HOLDS.get(p['name'],0),p['name']));done=True;break
        assert done,p['name']
    return A
nz=[g for g in grp if not g['reg'] and (g['zoom'] or g['mid'])]
def holds():
    Q=arrivals()
    for g in nz:
        a,b=moves[g['i'][0]]['f0'],moves[g['i'][-1]]['f1']
        if a>0: Q.append((a,HZ,'zoom'))
        if b<moves[-1]['f1']-1: Q.append((b,HZ,'zoom'))
    return sorted(Q)
kpf=regkm/(NT-1-loc) if regkm else 1.;TB=layout(kpf);HS=holds()
assert abs(TB+sum(h for _,h,_ in HS)-(NT-1))<1.5,(TB,sum(h for _,h,_ in HS),NT)
# tiempo de vídeo -> tiempo base, con frenado y arranque suaves
q=np.arange(0,NT*10)/10.;xs=[0.];ys=[0.];acc=0
for t_,h,_ in HS: xs+=[t_+acc,t_+acc+h];ys+=[t_,t_];acc+=h
xs+=[TB+acc];ys+=[TB]
TAU=np.maximum.accumulate(gf(np.interp(q,xs,ys),25,mode='nearest'));TAU[0]=0;TAU[-1]=TB
def tau(f): return float(np.interp(f-N0,q,TAU))      # f = fotograma de vídeo
def inv_tau(t): return N0+float(np.interp(t,TAU+np.arange(len(TAU))*1e-9,q))
# --- posición por fotograma ---
S0=np.array([m['f0'] for m in moves])
def at(f):
    x=min(max(tau(f),0),moves[-1]['f1']);i=min(max(np.searchsorted(S0,x,side='right')-1,0),len(moves)-1)
    m=moves[i];u=0 if m['n']==0 else min(1,(x-m['f0'])/m['n']);d=m.setdefault('d',cumd(m['X']));s=u*d[-1]
    return i,u,np.array([np.interp(s,d,m['X'][:,0]),np.interp(s,d,m['X'][:,1])])
F=[at(f) for f in range(NF)]
pos=world(np.array([p for _,_,p in F]))
# --- contador: puntos de control (fotograma, índice de viaje continuo) ---
cum=np.r_[0,np.cumsum([t['km'] for t in trips])];ck=[(0,0.)]
for j,g in enumerate(grp):
    n0=len(ck)
    for i in g['i']:
        m=moves[i]
        if m['kind']=='transit': continue
        a,b=m['a'],m['b']
        if m['reg']: ck+=[(m['f0'],m['trip']),(m['f1'],m['trip']+1)]
        else: 
            lo,hi=min(a,b),max(a,b)
            ck+=[(m['f0'],m['trip']+lo),(m['f1'],m['trip']+hi)]
    # al acabar la fase, todos sus viajes sumados
    nxt=[moves[i]['trip'] for h in grp[j+1:j+2] for i in h['i']]
    kend=nxt[0] if nxt else len(trips);b_=moves[g['i'][-1]]['f1'];a_=moves[g['i'][0]]['f0']
    if not g['reg'] and len(ck)>n0:
        left=cum[kend]-np.interp(max(k for _,k in ck[n0:]),np.arange(len(cum)),cum);R=min(.35*(b_-a_),left/6)
        l_=max(x for x,_ in ck[n0:]);sc=min(1,max(b_-R-a_,1)/max(l_-a_,1e-6))
        ck[n0:]=[(a_+(x-a_)*sc,k) for x,k in ck[n0:]]
    ck.append((b_,kend))
c=[ck[0]]
for f_,k in ck[1:]: c.append((max(f_,c[-1][0]),max(k,c[-1][1])))
cf=np.minimum(np.array([x[0] for x in c]),TB-3)+np.arange(len(c))*1e-9;ci=np.array([x[1] for x in c])
def trip_at(f): return float(np.interp(tau(f),cf,ci))
def km_at(f):
    k=trip_at(f);return float(np.interp(k,np.arange(len(trips)+1),cum))
MESES=('Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic' if CFG.get('idioma_textos','en')=='es' else 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec').split()
def month_at(f):
    k=min(int(trip_at(f)),len(trips)-1);return MESES[dt(trips[k]['t0']).month-1]+' '+str(J['año'])
# reparte los saltos del contador (viajes que solo repiten calles) para que suba a ritmo legible
KM=np.array([km_at(f) for f in range(NF)])
for g in grp:
    if g['reg']: continue
    a=int(inv_tau(moves[g['i'][0]]['f0']));b=min(int(np.ceil(inv_tau(moves[g['i'][-1]]['f1']))),N0+NT-1)
    if b-a<3: continue
    seg=KM[a:b+1].copy();n=len(seg);ix=np.arange(n)
    for r in np.arange(4,200,1.):
        L=np.array([max(seg[j]-r*(j-i) for j in range(i,n)) for i in range(n)])
        if L[0]<=seg[0]+1e-6: break
    KM[a:b+1]=L
trip_f=np.interp(KM,cum,np.arange(len(trips)+1))
km_at=lambda f:float(KM[f])
trip_at=lambda f:float(trip_f[int(min(f,NF-1))])
# --- cámara ---
minw=np.full(NF,WR);hold=np.zeros(NF,bool)
for g in grp:
    if g['reg']: continue
    a=int(inv_tau(moves[g['i'][0]]['f0']+.01));b=int(inv_tau(moves[g['i'][-1]]['f1']-.01));g['fr']=(a,b)
    if g['zoom']: minw[a:b+1]=WZ
    elif g['mid']: minw[a:b+1]=WM
allp=world(np.vstack([m['X'] for m in moves]))
WD={'Z':.17*FA,'M':.34*FA,'N':.53*FA*ABRE,'S':.60*FA*ABRE}
PRE=17
import etiquetas as ET
def _px(ancho_g,cand,t,borde=None,centro=None):
    e=W/ancho_g;w_=lambda X:(world(X)-(centro if centro is not None else 0))*e
    Lp=np.vstack([ET.muestrea(w_(m['X']),5) for m in moves if m['kind']=='paint']);Pp=[(np.array([p['lon'],-merc(p['lat'])])-(centro if centro is not None else 0))*e for p in PLC]
    return ET.coloca([p['name'] for p in PLC],Pp,Lp,t,cand,borde)
for p_,v_ in zip(PLC,_px((WD['N']+WD['S'])/2,ET.CERCA+ET.LEJOS[:12],39)): p_['v']=v_
for p_,v_ in zip(PLC,_px(WD['Z'],ET.ZONA,39)):
    if p_['base']: p_['z']=v_
SG,LEAD=12,4
def camera():
    """cámara que sigue al punto de cerca, con ancho estable por tipo de fase"""
    from scipy.ndimage import maximum_filter1d
    T=N0+NT;mw=np.zeros(T);last='Z'
    for g in grp:
        a,b=inv_tau(moves[g['i'][0]]['f0']+.01),inv_tau(moves[g['i'][-1]]['f1']-.01);nf=b-a
        P=world(np.vstack([moves[i]['X'] for i in g['i']]))
        if g['reg']: k='N' if np.ptp(P[:,1])>=np.ptp(P[:,0]) else 'S'
        elif nf>=48: k='Z'
        elif nf>=31: k='M'
        else: k=last                 # fases locales breves: no hay acercamiento de ida y vuelta
        mw[int(a):]=WD[k];last=k
    mw[:N0+1]=WD['Z']
    mw=maximum_filter1d(mw,21,origin=-4)      # abre un poco antes de salir
    ext=lambda v:np.r_[v[:T],np.full(90,v[T-1])]
    L=gf(ext(np.log(mw)),SG,mode='nearest')[:T]
    p=pos[:T];P=np.vstack([p,np.repeat(p[-1:],90,0)])
    X=gf(P[:,0],SG,mode='nearest')[LEAD:T+LEAD];Y=gf(P[:,1],SG,mode='nearest')[LEAD:T+LEAD]
    KP=[];PD={q_['name']:q_ for q_ in PLC}
    for t_,h,n in HS:
        if n=='zoom': continue
        f0=int(inv_tau(t_))-PRE;q_=PD[n];wd=ET.ancho(n,39);iz=max(0,wd*q_['v'][2]-q_['v'][0]);de=max(0,wd*(1-q_['v'][2])+q_['v'][0]);ww=np.zeros(T,bool);ww[max(0,f0-2):min(T,f0+KW)]=True
        KP.append((np.array([q_['lon'],-merc(q_['lat'])]),ww,60+iz,60+de))
    M=170
    for it in range(800):
        s_=W/np.exp(L);sx=(p[:,0]-X)*s_+W/2;sy=(p[:,1]-Y)*s_+CY*H
        dx=np.where(sx<M,sx-M,np.where(sx>W-M,sx-(W-M),0));dy=np.where(sy<420,sy-420,np.where(sy>H-230,sy-(H-230),0))
        for pt,mk,ml,mr in KP:
            px=(pt[0]-X)*s_+W/2;py=(pt[1]-Y)*s_+CY*H
            ex_=np.where(px<ml,px-ml,np.where(px>W-mr,px-(W-mr),0))*mk;ey_=np.where(py<430,py-430,np.where(py>H-230,py-(H-230),0))*mk
            dx=np.where(dx==0,ex_,dx);dy=np.where(dy==0,ey_,dy)
        if abs(dx).max()<1 and abs(dy).max()<1: break
        X=X+gf(dx/s_,8);Y=Y+gf(dy/s_,8)
    X,Y=gf(X,4,mode='nearest'),gf(Y,4,mode='nearest')
    s_=W/np.exp(L);sx=(p[:,0]-X)*s_+W/2;sy=(p[:,1]-Y)*s_+CY*H
    if __name__=='__main__': print('correcciones',it)
    return X,Y,np.exp(L),sx,sy
KW=42;PRE=17
X,Y,Wd,sx,sy=camera()
# --- final ---
lo,hi=allp.min(0),allp.max(0)
wf=max((hi[0]-lo[0])*W/(W-2*150),(hi[1]-lo[1])*W/(1920-190-420),.3*FA)
Xf=(lo[0]+hi[0])/2;Yf=(lo[1]+hi[1])/2
import hashlib
_k=hashlib.md5(repr((wf,Xf,Yf,[(p['name'],p['lat'],p['lon']) for p in PLC],open(ET.__file__).read(),open(__file__).read())).encode()).hexdigest();_fc=TMP/'encuadre.pkl'
_g0=pickle.load(open(_fc,'rb')) if _fc.exists() else None
if _g0 and _g0[0]==_k: _,wf,Xf,_v=_g0
else:
    _w0,_x0=wf,Xf;_op=[]
    for _m in (1.,1.06,1.12,1.2):           # vista final: el encuadre que deja sitio a todos los nombres
        for _d in (0,-35,35,-70,70):
            _g=_w0*_m;_x=_x0+_d/W*_g;_v=_px(_g,ET.CERCA+ET.LEJOS,33,(14-W/2,330-CY*H,W-14-W/2,H-130-CY*H),np.array([_x,Yf]));_op.append((ET.COSTE+(_m-1)*400+abs(_d)*.06,_g,_x,_v))
    _c,wf,Xf,_v=min(_op,key=lambda o:o[0])
    pickle.dump((_k,wf,Xf,_v),open(_fc,'wb'))
for p_,v_ in zip(PLC,_v): p_['e']=v_
u=np.clip((np.arange(1,NE+1))/38,0,1);e=u*u*u*(u*(6*u-15)+10)
CX=np.r_[X,X[-1]*(1-e)+Xf*e];CY_=np.r_[Y,Y[-1]*(1-e)+Yf*e];CW=np.exp(np.r_[np.log(Wd),np.log(Wd[-1])*(1-e)+np.log(wf)*e])
# al alejarse, el centro sigue al ancho para no dar latigazo
if abs(wf/Wd[-1]-1)>.15: r=(CW[N0+NT:]-Wd[-1])/(wf-Wd[-1]);CX[N0+NT:]=X[-1]*(1-r)+Xf*r;CY_[N0+NT:]=Y[-1]*(1-r)+Yf*r
if __name__=='__main__':
    print('duración %.1f s'%(NF/30),'aceleración x%.2f'%ACEL,'km/fotograma regional %.2f'%kpf,'fot locales %.0f'%loc,'final km',km_at(N0+NT-1),km_at(N0+NT-2))
    for g in grp: 
        a,b=inv_tau(moves[g['i'][0]]['f0']),inv_tau(moves[g['i'][-1]]['f1'])
        print('REG' if g['reg'] else 'loc','%.0f-%.0f'%(a,b),'zoom' if g.get('zoom') else '','ancho %.2f..%.2f'%(CW[int(a):int(b)+1].min(),CW[int(a):int(b)+1].max()),month_at(a),month_at(b-1))
    print('ancho final',wf)
    kk=np.array([km_at(f) for f in range(NF)]);dk=np.diff(kk);print('salto max contador',dk.max().round(1),np.argsort(dk)[-6:],np.sort(dk)[-6:].round(1),'final',kk[-1])
    v=np.hypot(np.diff(CX),np.diff(CY_))/CW[1:]*W;print('pan max px/fot',v.max().round(),np.percentile(v,[50,90]).round())
    mv=np.hypot(np.diff(sx),np.diff(sy));print('marcador en pantalla px/fot',mv.max().round(),np.percentile(mv,[50,90]).round())
    print('zoom max por s x%.2f'%np.exp(abs(np.log(CW[30:]/CW[:-30])).max()));print('zoom max/fot',abs(np.diff(np.log(CW))).max().round(3))
    d2=abs(np.diff(CW,2)/CW[2:]).max();print('acel zoom',d2.round(4))
    b_=np.argsort(v)[-1];print('peor paneo',b_,v[b_-20:b_+20:5].round());print('ancho cada 30f',CW[::30].round(2).tolist())
