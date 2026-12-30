import pickle,numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from aprobado import VIAJES as trips,TMP
# coords km (norte,este) respecto a casa -> (x este, y norte)
def plen(X): return float(np.hypot(*np.diff(X,axis=0).T).sum()) if len(X)>1 else 0.
def dens(X,s):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];k=np.r_[True,np.diff(d)>1e-9];X=X[k];d=d[k]
    if len(d)<2:return X
    t=np.union1d(np.linspace(0,d[-1],max(2,int(np.ceil(d[-1]/s))+1)),d);return np.c_[np.interp(t,d,X[:,0]),np.interp(t,d,X[:,1])]
pos=None
for t in trips:
    t['path']=dens(t['X'],.02 if t['local'] or np.ptp(t['X'],axis=0).max()<400 else .2)
FPS=30;N0=15;NT=705
KMPX=16.46/1080   # km por px con 0.15° de ancho
PXZ=1/KMPX
KMPXR=60.35/1080
class Net:
    def __init__(s): s.P=np.zeros((0,2));s.E=[];s.W=[];s.tree=None
    def add(s,X):
        n=len(s.P);X=np.asarray(X);old=s.tree
        s.P=np.vstack([s.P,X]);m=len(X)
        d=np.hypot(*np.diff(X,axis=0).T)
        s.E+=[(n+i,n+i+1) for i in range(m-1)];s.W+=list(d)
        if old is not None:
            # unir con lo ya pintado: cruces cercanos
            dd,jj=old.query(X)
            for i in range(m):
                if dd[i]<.035 or (i in(0,m-1) and dd[i]<.135): s.E.append((n+i,jj[i]));s.W.append(dd[i]*1.5+.002)
        T=cKDTree(X)
        for a,b in T.query_pairs(.03):
            if b-a>3 or a-b>3: s.E.append((n+a,n+b));s.W.append(.03)
        s.tree=cKDTree(s.P);s.G=None
    def route(s,p,q):
        if s.G is None:
            E=np.array(s.E);W=np.maximum(np.array(s.W),1e-5);s.G=coo_matrix((W,(E[:,0],E[:,1])),shape=(len(s.P),)*2).tocsr()
        i=s.tree.query(p)[1];j=s.tree.query(q)[1]
        d,pre=dijkstra(s.G,directed=False,indices=i,return_predecessors=True)
        if not np.isfinite(d[j]): return None
        r=[j]
        while r[-1]!=i:r.append(pre[r[-1]])
        return np.vstack([p,s.P[r[::-1]],q])
net=Net();moves=[]   # dict(kind paint/transit, X, trip, phase, reg)
cur=trips[0]['path'][0].copy()
phase=0
def near(X,r=14): 
    return X[np.hypot(*X.T)<r]
def runs(mask):
    i=0;o=[]
    while i<len(mask):
        if mask[i]:
            j=i
            while j<len(mask) and mask[j]:j+=1
            o.append((i,j));i=j
        else:i+=1
    return o
def goto(q,k):
    global cur
    if np.hypot(*(q-cur))<.004: return
    R=net.route(cur,q) if len(net.P) else None
    if R is None: R=np.vstack([cur,q]);print('sin ruta',k,cur,q)
    st=np.hypot(*np.diff(R,axis=0).T).max()
    if st>.2: print('salto en desplazamiento km %.2f'%st,'viaje',k)
    moves.append(dict(kind='transit',X=R,trip=k,phase=phase,reg=False));cur=q.copy()
for k,t in enumerate(trips):
    X=t['path']
    if not t['local']:
        if k and trips[k-1]['local']: goto(trips[k-1]['path'][-1],k-1);phase+=1
        s=X[0]
        if np.hypot(*cur)<13 and np.hypot(*s)<13: goto(s,k)      # todavía en la zona base
        if np.hypot(*(X[0]-cur))>1e-6: X=np.vstack([cur,X])
        g=np.hypot(*(X[1]-X[0]))
        if g>.6: print('conector regional %.2f km'%g,k)
        moves.append(dict(kind='paint',X=X,trip=k,phase=phase,reg=True,a=0.,b=1.));cur=X[-1].copy()
        for a,b in runs(np.hypot(*X.T)<14):
            if b-a>1: net.add(dens(X[a:b],.02))
        t['drawn']=True
        continue
    if k and not trips[k-1]['local']: phase+=1
    L=plen(X)
    if net.tree is None: new=np.ones(len(X),bool)
    else: new=net.tree.query(X)[0]>.11
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))]
    rs=[]
    for a,b in runs(new):
        # extiende hasta tocar lo pintado
        a0,b0=a,b-1
        if net.tree is not None:
            while a0>0 and net.tree.query(X[a0])[0]>.03 and a-a0<12:a0-=1
            while b0<len(X)-1 and net.tree.query(X[b0])[0]>.03 and b0-b<12:b0+=1
        if d[b-1]-d[a]>.06 : rs.append([a0,b0])
    m=[]
    for r in rs:
        if m and r[0]<=m[-1][1]: m[-1][1]=max(r[1],m[-1][1])
        else:m.append(r)
    t['drawn']=bool(m)
    while m:
        # el extremo más cercano primero
        c=[(np.hypot(*(X[r[0]]-cur)),i,0) for i,r in enumerate(m)]+[(np.hypot(*(X[r[1]]-cur)),i,1) for i,r in enumerate(m)]
        _,i,rev=min(c);a,b=m.pop(i);Y=X[a:b+1];fa,fb=d[a]/L,d[b]/L
        # la parte ya pintada pudo cambiar con el tramo anterior del mismo viaje
        if net.tree is not None and (net.tree.query(Y)[0]>.11).mean()<.05: continue
        if rev: Y=Y[::-1];fa,fb=fb,fa
        if net.tree is not None:
            dq,jq=net.tree.query(Y[0]);
            if dq>.004: Y=np.vstack([net.P[jq],Y])
            de,je=net.tree.query(Y[-1])
            if .004<de<.13: Y=np.vstack([Y,net.P[je]])
            if dq>.2: print('conector local %.2f'%dq,k,Y[0].round(2),Y[1].round(2),(a,b,len(X),rev))
            Y=dens(Y,.02)
            goto(Y[0],k)
        moves.append(dict(kind='paint',X=Y,trip=k,phase=phase,reg=False,a=fa,b=fb));cur=Y[-1].copy();net.add(Y)
goto(trips[-1]['path'][-1],len(trips)-1)
if __name__=='__main__':
    ph={}
    for m in moves:
        p=ph.setdefault((m['phase'],m['reg']),dict(paint=0,transit=0,n=0));p[m['kind']]+=plen(m['X']);p['n']+=1
    for k,v in ph.items():
        fr=v['paint']/.64+v['transit']/1.15
        print(k,{a:round(b,1) for a,b in v.items()},'fot zoom %.0f'%fr if not k[1] else '')
    print('trans max',max([np.hypot(*np.diff(m['X'],axis=0).T).max() for m in moves if m['kind']=='transit'],default=0))
    print('dibujados',sum(t['drawn'] for t in trips))
    from scipy.ndimage import gaussian_filter1d as gf
    def smooth(X,sg):
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(X,axis=0).T))];n=max(3,int(d[-1]/.02)+1);t=np.linspace(0,d[-1],n)
        Y=np.c_[np.interp(t,d,X[:,0]),np.interp(t,d,X[:,1])];s=sg/(d[-1]/(n-1)+1e-9);s=min(s,n/6)
        # extremos fijos: reflejo impar
        p=int(4*s)+1;p=min(p,n-1)
        Z=np.vstack([2*Y[0]-Y[p:0:-1],Y,2*Y[-1]-Y[-2:-p-2:-1]]);return gf(Z,s,axis=0)[p:p+n]
    for m in moves: m['X']=smooth(m['X'],.07 if m['reg'] else .03)
    for t in trips: t.pop('path',None);t.pop('X',None)
    pickle.dump((trips,moves),open(TMP/'moves.pkl','wb'))
