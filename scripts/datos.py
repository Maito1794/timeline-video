"""Fase 1: de N archivos Timeline (N>0) a una sola lista de viajes.
Funciona igual con una cuenta o con muchas, en cualquier orden y con cualquier nombre de archivo."""
import hashlib,itertools,collections
from comun import *
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra,connected_components
VMAX={'WALKING':10,'RUNNING':20,'CYCLING':50,'IN_PASSENGER_VEHICLE':125,'IN_TAXI':125,'MOTORCYCLING':125,'IN_BUS':115,'IN_TRAIN':120,'IN_SUBWAY':120,'IN_TRAM':90,'IN_FERRY':80,'FLYING':1100}
vmax=lambda t:VMAX.get(t,130)
ALIAS={'auto':'IN_PASSENGER_VEHICLE','moto':'MOTORCYCLING','bus':'IN_BUS','tren':'IN_TRAIN','a_pie':'WALKING','pie':'WALKING','avion':'FLYING','avión':'FLYING','bici':'CYCLING','barco':'IN_FERRY','metro':'IN_SUBWAY','tranvia':'IN_TRAM','taxi':'IN_TAXI'}
NOMBRE={v:k for k,v in ALIAS.items()};NOMBRE.update({'WALKING':'a pie','FLYING':'avión','IN_TRAM':'tranvía','DESCONOCIDO':'sin datos'})
tipo=lambda s:ALIAS.get(str(s).lower(),str(s))

# ---------------------------------------------------------------- 1. lectura
def ll(s):
    a,b=s.replace('°','').replace('geo:','').split(',');return float(a),float(b)
def leer(f):
    """una cuenta -> actividades, visitas, puntos y señales crudas del año"""
    b=open(f,'rb').read();d=json.loads(b)
    if not(isinstance(d,dict) and 'semanticSegments' in d):
        raise SystemExit(f'{f.name}: formato no reconocido. Se espera la exportación de Timeline de Android, con "semanticSegments".')
    Y0,Y1=ts(f'{AÑO}-01-01T00:00:00'),ts(f'{AÑO+1}-01-01T00:00:00');A=[];V=[];P=[];R=[]
    for s in d['semanticSegments']:
        a,z=ts(s['startTime']),ts(s['endTime'])
        if z<Y0 or a>=Y1: continue
        if 'activity' in s:
            x=s['activity'];c=x.get('topCandidate',{})
            if a>=Y0 and 'latLng' in x.get('start',{}) and 'latLng' in x.get('end',{}):
                A.append(dict(t0=a,t1=z,s=ll(x['start']['latLng']),e=ll(x['end']['latLng']),km=(x.get('distanceMeters') or 0)/1000,type=c.get('type','UNKNOWN'),p=c.get('probability',0) or 0))
        elif 'visit' in s:
            x=s['visit'];c=x.get('topCandidate',{})
            if 'latLng' in c.get('placeLocation',{}): V.append(dict(t0=a,t1=z,p=ll(c['placeLocation']['latLng']),sem=c.get('semanticType') or '',lvl=x.get('hierarchyLevel',0) or 0))
        elif 'timelinePath' in s: P+=[(ts(q['time']),*ll(q['point'])) for q in s['timelinePath']]
    for r in d.get('rawSignals') or []:
        q=r.get('position')
        if q and 'LatLng' in q: R.append((ts(q['timestamp']),*ll(q['LatLng']),q.get('accuracyMeters',999),q.get('source','')))
    return dict(archivo=f.name,sha=hashlib.sha256(b).hexdigest(),acts=A,vis=V,pts=sorted(dict.fromkeys(P),key=lambda p:p[0]),raw=R)
def leer_todo():
    F=sorted(p for p in DATOS.glob('*.json') if not p.name.startswith('viajes_'))
    if not F: raise SystemExit(f'No hay ningún .json en {DATOS}')
    C={}
    for f in F:
        c=leer(f)
        if c['sha'] in C: print('Archivo repetido, se ignora:',f.name);continue
        C[c['sha']]=c
    # el orden no depende del nombre del archivo
    C=sorted(C.values(),key=lambda c:(-len(c['acts']),c['acts'][0]['t0'] if c['acts'] else 0,c['sha']))
    if not any(c['acts'] for c in C): raise SystemExit(f'Ningún archivo tiene viajes de {AÑO}')
    for i,c in enumerate(C):
        c['i']=i
        for x in c['acts']+c['vis']: x['c']=i
    return C

# ---------------------------------------------------------------- 2. ¿mismo teléfono?
def telefonos(C):
    """agrupa las cuentas que registran el mismo teléfono. Devuelve grupo de cada cuenta y avisos"""
    n=len(C);g=list(range(n));av=[]
    def raiz(i):
        while g[i]!=i:i=g[i]
        return i
    for i,j in itertools.combinations(range(n),2):
        a,b=C[i]['pts'],C[j]['pts']
        if not a or not b: continue
        lo,hi=max(a[0][0],b[0][0]),min(a[-1][0],b[-1][0]);u={p for p in a if lo<=p[0]<=hi};v={p for p in b if lo<=p[0]<=hi}
        if min(len(u),len(v))<20: igual=True;parte=None                    # periodos que casi no coinciden: no hay conflicto
        else:
            parte=len(u&v)/min(len(u),len(v));igual=parte>=.5
            if not igual:
                U=np.array(sorted(u));V=np.array(sorted(v));k=np.clip(np.searchsorted(V[:,0],U[:,0]),1,len(V)-1)
                k=np.where(abs(V[k,0]-U[:,0])<abs(V[k-1,0]-U[:,0]),k,k-1);ok=abs(V[k,0]-U[:,0])<=120
                d=hav(U[ok,1:],V[k[ok],1:]) if ok.any() else np.array([0.])
                if (d>1).mean()>.2: av.append((i,j,float((d>1).mean())))
        if igual: g[raiz(j)]=raiz(i)
    return [raiz(i) for i in range(n)],av

class Trazas:
    def __init__(s,C,g,quitar):
        s.g=g;s.P={}
        for r in set(g):
            vis=set();P=[]
            for c in C:
                if g[c['i']]==r:
                    for p in c['pts']:
                        if p not in vis: vis.add(p);P.append(p)
            P.sort(key=lambda p:p[0]);o=[];i=0
            while i<len(P):                       # puntos del mismo minuto: el orden que da el camino más corto
                j=i
                while j<len(P) and P[j][0]==P[i][0]:j+=1
                q=P[i:j]
                if 1<len(q)<=5 and o and j<len(P): q=min(itertools.permutations(sorted(q)),key=lambda z:plen(np.array([o[-1],*z,P[j]])[:,1:]))
                o+=list(q);i=j
            s.P[r]=np.array(o).reshape(-1,3)
        s.malos=set()
        R=np.array([r[:4] for r in {r for c in C for r in c['raw']}]).reshape(-1,4);R=R[np.argsort(R[:,0])] if len(R) else R
        mal=R[R[:,3]>=300] if len(R) else R
        for r,P in s.P.items():
            if len(mal):
                for p in P:
                    a,b=np.searchsorted(mal[:,0],[p[0]-100,p[0]+100])
                    if a<b and (hav(p[1:],mal[a:b,1:3])<.03).any(): s.malos.add(tuple(p))
            for t in quitar:
                for p in P[(P[:,0]>=t)&(P[:,0]<t+60)]: s.malos.add(tuple(p))
    def de(s,c,t0,t1,limpio=False):
        P=s.P[s.g[c]];X=P[(P[:,0]>=t0)&(P[:,0]<=t1)]
        return np.array([p for p in X if tuple(p) not in s.malos]).reshape(-1,3) if limpio else X

# ---------------------------------------------------------------- 3. picos imposibles
def _picos(T,vm,ks,pausa,ex0,ex1,fa,fb,primero):
    T=np.array(T);fuera=[]
    while len(T)>2:
        mejor=None
        for k in ks:
            if len(T)-k<2: continue
            i=np.arange(1,len(T)-k);p,q1,q2,r=T[i-1],T[i],T[i+k-1],T[i+k]
            a=hav(p[:,1:],q1[:,1:]);b=hav(q2[:,1:],r[:,1:]);c=hav(p[:,1:],r[:,1:])
            va=a/((np.maximum(q1[:,0]-p[:,0],0)+pausa)/3600);vb=b/((np.maximum(r[:,0]-q2[:,0],0)+pausa)/3600);ex=a+b-c
            ok=(ex>np.maximum(ex0,ex1*c))&(np.maximum(va,vb)>vm*fa)&(np.minimum(va,vb)>vm*fb)
            if ok.any():
                if primero: mejor=(0,int(i[ok][0]),k);break
                j=int(np.argmax(np.where(ok,ex/k,-1)))
                if mejor is None or ex[j]/k>mejor[0]: mejor=(ex[j]/k,int(i[j]),k)
        if mejor is None: break
        _,i,k=mejor;fuera+=T[i:i+k].tolist();T=np.delete(T,slice(i,i+k),0)
    return T,fuera
def picos(T,vm): return _picos(T,vm,(1,2,3,4),45,.15,1.,1.,.5,False)
def picos2(T,vm):
    T,a=picos(T,vm);T,b=_picos(T,vm,(1,2,3),30,.3,.8,.75,.3,True);return T,a+b

# ---------------------------------------------------------------- 4. una sola versión de cada actividad
def elegir(C,tz):
    acts=sorted((a for c in C for a in c['acts']),key=lambda a:(a['t0'],-a['t1'],a['c']));gr=[]
    for a in acts:
        if gr and a['t0']<max(x['t1'] for x in gr[-1])-1: gr[-1].append(a)
        else: gr.append([a])
    sel=[];dif=[]
    def nota(v,pv,nx):
        s=0
        for a in v:
            T=np.vstack([[a['t0'],*a['s']],tz.de(a['c'],a['t0'],a['t1']),[a['t1'],*a['e']]]);s+=abs(a['km']-plen(picos(T,vmax(a['type']))[0][:,1:]))
        if nx: s+=3*H(v[-1]['e'],nx)
        if pv: s+=3*H(pv,v[0]['s'])
        return s+sum(H(x['e'],y['s']) for x,y in zip(v,v[1:]))
    for i,g in enumerate(gr):
        vs={}
        for a in g: vs.setdefault(a['c'],[]).append(a)
        vs=[v for _,v in sorted(vs.items())];j=0
        # dentro de una misma cuenta puede haber solapes: se conserva la más larga
        for v in vs:
            k=0
            while k<len(v)-1:
                if v[k+1]['t0']<v[k]['t1']-1: v.pop(k if v[k]['t1']-v[k]['t0']<v[k+1]['t1']-v[k+1]['t0'] else k+1)
                else: k+=1
        if len(vs)>1:
            n=[nota(v,sel[-1]['e'] if sel else None,gr[i+1][0]['s'] if i+1<len(gr) else None) for v in vs];j=int(np.argmin(np.round(n,6)))
            km=[sum(a['km'] for a in v) for v in vs]
            if max(km)-min(km)>.3: dif.append(dict(t=g[0]['t0'],km=km,cuentas=[v[0]['c'] for v in vs],elegida=vs[j][0]['c']))
        sel+=vs[j]
    return sorted(sel,key=lambda a:a['t0']),dif

def casa(C):
    """centro del sitio donde más tiempo se está; manda lo que Google marcó como casa"""
    if CFG.get('casa'): return tuple(CFG['casa'])
    V=list({(v['t0'],v['t1'],v['p'],v['sem']) for c in C for v in c['vis'] if v['lvl']==0});W=[v for v in V if 'HOME' in v[3]] or V
    P=np.array([v[2] for v in W]);w=np.array([v[1]-v[0] for v in W]);best=max(range(len(W)),key=lambda i:w[hav(P[i],P)<.3].sum())
    m=hav(P[best],P)<.3;return tuple((P[m]*w[m,None]).sum(0)/w[m].sum())

# ---------------------------------------------------------------- 5. tramos: extremos, huecos, km
def tramos(C,tz,sel,notas):
    legs=[dict(t0=a['t0'],t1=a['t1'],s=a['s'],e=a['e'],google=a['km'],type=a['type'],p=a['p'],c=a['c']) for a in sel];o=[]
    for l in legs:
        if l['t1']-l['t0']>10*3600 and l['type']!='FLYING':       # varias horas quieto dentro de una actividad: son dos
            X=np.vstack([[l['t0'],*l['s']],tz.de(l['c'],l['t0'],l['t1'],True),[l['t1'],*l['e']]]);an=[0]
            for i in range(1,len(X)):
                if H(X[an[-1],1:],X[i,1:])>.15: an.append(i)
            an.append(len(X)-1);g=[(X[b,0]-X[a,0],a,b) for a,b in zip(an,an[1:])];d,a,b=max(g)
            if d>3*3600:
                q=tuple(X[a,1:]);ini=max(X[b-1,0] if b-1>a else X[a,0],X[b,0]-600)
                for m in(dict(l,t1=X[a,0]+30 if X[a,0]>l['t0'] else l['t0']+30,e=q),dict(l,t0=ini,s=q)): m.update(google=0,p=0,fix='actividad partida');o.append(m)
                notas.append(dict(t=l['t0'],que=f'Actividad de {(l["t1"]-l["t0"])/3600:.0f} h partida en dos',antes=l['google'],ahora=None));continue
        o.append(l)
    legs=o;V=sorted({(v['t0'],v['t1'],v['p']) for c in C for v in c['vis'] if v['lvl']==0});nuevos=[]
    for a,b in zip(legs,legs[1:]):
        d=H(a['e'],b['s'])
        if d<1: continue
        G=tz.de(a['c'],a['t1'],b['t0'],True);G=G if len(G) else tz.de(b['c'],a['t1'],b['t0'],True)
        vs=[v for v in V if v[0]>=a['t1']-60 and v[1]<=b['t0']+60]
        cerca=lambda q,r:np.where(hav(G[:,1:],q)<r)[0] if len(G) else np.array([],int)
        i,j=cerca(a['e'],.5),cerca(b['s'],.5);viaja=len(i) and len(j) and i[0]<j[-1]
        if (len(vs)>1 and H(vs[0][2],a['e'])<.6 and H(vs[-1][2],b['s'])<1) or (not vs and viaja):
            t0=max(a['t1'],min(vs[0][1],b['t0']-60)) if vs else G[i[-1],0]
            nuevos.append(dict(t0=t0,t1=b['t0'],s=a['e'],e=b['s'],google=0,type=b['type'],p=0,c=a['c'],fix='tramo sin registrar'))
        elif not vs and not len(G):
            v=d/max((b['t0']-a['t1'])/3600,.01);nuevos.append(dict(t0=a['t1'],t1=b['t0'],s=a['e'],e=b['s'],google=0,type='FLYING' if d>100 and v>250 else 'DESCONOCIDO',p=0,c=a['c'],fix='sin datos del teléfono'))
        else:
            q0,q1=(vs[0][2],vs[-1][2]) if vs else (tuple(np.median(G[:,1:],0)),)*2
            if H(a['e'],q0)>.5: a['e2']=q0
            if H(b['s'],q1)>.5: b['s2']=q1
    legs=sorted(legs+nuevos,key=lambda l:l['t0'])
    for l in legs:
        s,e=l.get('s2',l['s']),l.get('e2',l['e']);T=np.vstack([[l['t0'],*s],tz.de(l['c'],l['t0'],l['t1'],True),[l['t1'],*e]])
        K,rm=picos2(T,vmax(l['type']));g=plen(K[:,1:]);G=l['google'];ext=0;l['T']=K;l['fuente']='google'
        if 's2' in l or 'e2' in l:
            def falta(pt,rev):
                Q=K[::-1] if rev else K;return plen(Q[:int(np.argmin(hav(Q[:,1:],pt)))+1,1:])
            ext=(falta(l['e'],True) if 'e2' in l else 0)+(falta(l['s'],False) if 's2' in l else 0);l['fix']='extremo corregido'
        km=min(G+ext,g*1.12) if ext else G
        if (km<g-.05 and g>1.25*km+.25) or (rm and km>g*1.4+.2) or l['p']==0: km=g;l['fuente']='gps'
        l['km']=km
        if abs(km-G)>.3 or 'fix' in l: notas.append(dict(t=l['t0'],que=l.get('fix') or ('pico falso de GPS' if rm else 'km de Google imposibles'),antes=G,ahora=km,tipo=l['type']))
    return legs

# ---------------------------------------------------------------- 6. calles
class Calles:
    """red hecha con todos los puntos por los que se pasó. No conoce las calles reales."""
    def __init__(s,legs,C,pl,malos):
        s.pl=pl;mv=np.array([(l['t0']-60,l['t1']+60) for l in legs]);o=np.argsort(mv[:,0]);mv=mv[o]
        def mov(t): i=np.searchsorted(mv[:,0],t,side='right')-1;return i>=0 and mv[i,0]<=t<=mv[i,1]
        rg=[r[1:3] for r in sorted({r for c in C for r in c['raw']}) if r[3]<=25 and r[4]=='GPS' and mov(r[0])]
        N=pl.xy(np.vstack([l['T'][:,1:] for l in legs]+([np.array(rg)] if rg else [])))
        if malos: N=N[cKDTree(pl.xy([m[1:] for m in malos])).query(N)[0]>=.02]
        _,ix=np.unique(np.round(N/.018).astype(int),axis=0,return_index=True);s.N=N=N[ix];s.t=t=cKDTree(N);k=min(14,len(N));d,j=t.query(N,k=k);d=d.reshape(len(N),k);j=j.reshape(len(N),k);I=[];J=[];W=[]
        for a in range(1,k): ok=d[:,a]<9;I+=list(np.where(ok)[0]);J+=list(j[ok,a]);W+=list(d[ok,a])
        pr=t.query_pairs(.16,output_type='ndarray').reshape(-1,2);I+=list(pr[:,0]);J+=list(pr[:,1]);W+=list(np.hypot(*(N[pr[:,0]]-N[pr[:,1]]).T))
        # grupos aislados: se unen por el salto más corto
        while True:
            n,lab=connected_components(coo_matrix((np.ones(len(I)),(I,J)),shape=(len(N),)*2),directed=False)
            if n==1: break
            c=np.bincount(lab).argmin();a=np.where(lab==c)[0];b=np.where(lab!=c)[0];dd,jj=cKDTree(N[b]).query(N[a]);q=int(dd.argmin());I.append(a[q]);J.append(b[jj[q]]);W.append(dd[q])
        I,J,W=map(np.array,(I,J,W));a,b=np.minimum(I,J),np.maximum(I,J);_,u=np.unique(a.astype(np.int64)*len(N)+b,return_index=True)
        s.G=[coo_matrix((np.maximum(W[u],.005)**e,(a[u],b[u])),shape=(len(N),)*2).tocsr() for e in(1.7,2.4)];s.mem=[collections.OrderedDict(),collections.OrderedDict()]
    def une(s,p,q,lim=1.8):
        d0=np.hypot(*(q-p));recta=np.array([p,q])
        if d0<=.22: return recta
        i,j=int(s.t.query(p)[1]),int(s.t.query(q)[1])
        if i==j: return recta
        z=int(d0>.8);m=s.mem[z]
        if i not in m:
            m[i]=dijkstra(s.G[z],directed=False,indices=i,return_predecessors=True)
            if len(m)>400: m.popitem(last=False)
        d,pre=m[i]
        if not np.isfinite(d[j]): return recta
        r=[j]
        while r[-1]!=i:r.append(pre[r[-1]])
        X=np.vstack([p,s.N[r[::-1]],q]);return X if largo(X)<=lim*d0 else recta
largo=lambda X:float(np.hypot(*np.diff(X,axis=0).T).sum()) if len(X)>1 else 0.
def dibujar(legs,C,pl,malos):
    R=Calles(legs,C,pl,malos);Q=[pl.xy(l['T'][:,1:]) for l in legs];tag=np.repeat(np.arange(len(Q)),[len(q) for q in Q]);tt=cKDTree(np.vstack(Q));largas=[]
    for k,l in enumerate(legs):
        q=Q[k];tot=largo(q);o=[q[:1]]
        for a,b in zip(q[:-1],q[1:]):
            L=R.une(a,b) if l['type'] not in('FLYING','DESCONOCIDO') else np.array([a,b]);d0=np.hypot(*(b-a))
            if len(L)==2 and d0>5 and l['type'] not in('FLYING','DESCONOCIDO'):
                L2=R.une(a,b,3)
                if tot-d0+largo(L2)<=l['google']*1.1: L=L2
            o.append(L[1:])
        X=np.vstack(o);Y=[X[0]]
        for x in X[1:]:
            if np.hypot(*(x-Y[-1]))>.004:Y.append(x)
        X=np.array(Y);ch=True
        while ch and len(X)>3:                       # puntos sueltos que se salen y vuelven
            ch=False;v=np.diff(X,axis=0);h=np.hypot(*v.T);la,lb=h[:-1],h[1:];c=np.hypot(*(X[2:]-X[:-2]).T);mi=np.minimum(la,lb)
            for i in np.where((la+lb>2.2*c+.02)&(mi>.02)&(mi<2.6))[0]:
                if mi[i]<.06 or len({t for t in tag[tt.query_ball_point(X[i+1],.03)] if t!=k})<1: X=np.delete(X,i+1,0);ch=True;break
        l['X']=X if len(X)>1 else np.vstack([X,X+1e-5]);d=np.hypot(*np.diff(l['X'],axis=0).T)
        if l['type']!='FLYING': largas+=[(float(d[i]),tuple(pl.inv(l['X'][i])),tuple(pl.inv(l['X'][i+1])),l['t0']) for i in np.where(d>2)[0]]
    d=np.concatenate([np.hypot(*np.diff(l['X'],axis=0).T) for l in legs if l['type']!='FLYING']);return largas,{u:float(d[d>u].sum()/d.sum()) for u in(1,2)}

# ---------------------------------------------------------------- 7. unir paradas intermedias
def denso(X,s=.03):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];t=np.linspace(0,d[-1],max(2,int(d[-1]/s)+1));return np.c_[np.interp(t,d,X[:,0]),np.interp(t,d,X[:,1])]
def desanda(A,B):
    a,b=denso(A),denso(B);s,l=(a,b) if len(a)<=len(b) else (b,a);return float((cKDTree(l).query(s)[0]<(.06 if largo(s)<15 else .15)).mean())
def unir(legs,cor):
    T=[];dec=[];h=lambda k:[ts(x) for x in cor.get(k) or []];sep,jun=h('separar'),h('unir')
    for l in (l for l in legs if l['km']>=.02):
        if T:
            t=T[-1];p=t[-1];n=np.hypot;A,B,C_=t[0]['X'][0],(p['X'][-1]+l['X'][0])/2,l['X'][-1];par=(l['t0']-p['t1'])/60
            lim=min(60,10+.6*(n(*(p['X'][-1]-p['X'][0]))+n(*(C_-l['X'][0]))));raz=(n(*(B-A))+n(*(C_-B)))/max(n(*(C_-A)),.001);des=desanda(np.vstack([x['X'] for x in t]),l['X'])
            ok=[par<=lim,raz<=1.35,des<=.4];bor=[abs(par/lim-1)<=.1,abs(raz/1.35-1)<=.1,abs(des/.4-1)<=.1];une=all(ok);man=None
            for L,v in((sep,False),(jun,True)):
                if any(p['t1']-60<=x<=l['t0']+60 for x in L): une=v;man='lo pediste así'
            km=(sum(x['km'] for x in t),l['km']);limite=man is None and (any(bor) if all(ok) else all(o or b for o,b in zip(ok,bor)))
            if max(km)>25: dec.append(dict(t0=p['t1'],t1=l['t0'],parada=par,limite=lim,razon=raz,desanda=des,une=une,km=km,dudosa=limite,manual=man,p=tuple(np.array(p['T'][-1][1:]))))
            if une: t.append(l);continue
        T.append([l])
    for t in T:
        g=[l for l in t if l['km']>=20]
        if {l['type'] for l in g}=={'IN_BUS','IN_PASSENGER_VEHICLE'}:
            for l in g: l['type']='IN_BUS'
    return T,dec

def procesar(cor):
    C=leer_todo();g,av=telefonos(C);notas=[];tz=Trazas(C,g,[ts(x) for x in cor.get('quitar_puntos') or []]);sel,dif=elegir(C,tz);home=casa(C);pl=Plano(home)
    legs=tramos(C,tz,sel,notas);orig=[l['type'] for l in legs]
    for l in legs:
        l['type0']=l['type'];l['type']=tipo((CFG.get('transportes_corregidos') or {}).get(NOMBRE.get(l['type'],l['type']),l['type']))
        for x in cor.get('transporte') or []:
            if ts(x['desde'])-60<=l['t0']<=ts(x['hasta'])+60 and l['km']>=x.get('desde_km',0): l['type']=tipo(x['tipo']);l['tman']=True
    largas,rectas=dibujar(legs,C,pl,tz.malos);T,dec=unir(legs,cor)
    V=[dict(t0=t[0]['t0'],t1=t[-1]['t1'],km=sum(l['km'] for l in t),lejos=max(float(np.hypot(*l['X'].T).max()) for l in t),legs=t) for t in T]
    for v in V: v['local']=v['lejos']<=RADIO_LOCAL
    sol=[(a['t1'],b['t0']) for a,b in zip(V,V[1:]) if b['t0']<a['t1']-1];assert not sol,('viajes solapados',sol[:3])
    return dict(C=C,tel=g,avisos=av,dif=dif,casa=home,pl=pl,V=V,dec=dec,notas=notas,largas=largas,rectas=rectas)
