from render import *
import collections
ov=collections.defaultdict(list);bad=[];sc=[]
for f in range(NF):
    L=[(p['name'],lx,lx+w,ly-24*lsize(f)/31,ly+5,a*nm,x,y) for p,a,x,y,lx,ly,w,nm in labels(f) if a*nm>.15]
    if f in KMT:
        k,v,(dx,dy,an),a=KMT[f];p=scr(pos[f],f);w=FN.measureText('+%d km'%v);L.append(('+km',p[0]+dx-w*an,p[0]+dx-w*an+w,p[1]+dy-26,p[1]+dy+3,a,-99,-99))
    for i in range(len(L)):
        for j in range(len(L)):
            A,B=L[i],L[j]
            if i<j and min(A[2],B[2])>max(A[1],B[1])+1 and min(A[4],B[4])>max(A[3],B[3])+1 and min(A[5],B[5])>.35: ov[(A[0],B[0])].append(f)
            if min(A[5],B[5])>.1 and A[1]-3<B[6]<A[2]+3 and A[3]<B[7]<A[4] : ov[(A[0],'punto '+B[0])].append(f)
    if f<FEND:
        q=scr(pos[f],f)
        if not(95<q[0]<W-95 and 370<q[1]<H-150): bad.append((f,q.round()))
def rg(v):
    o=[];s=v[0];e=v[0]
    for x in v[1:]:
        if x==e+1:e=x
        else:o.append((s,e));s=e=x
    return o+[(s,e)]
for k,v in ov.items(): print(k,rg(v))
print('duración',NF/30);print('marcador fuera',bad[:5],len(bad));d=np.hypot(*np.diff(np.array([F[f][2] for f in range(N0,FEND)]),axis=0).T);print('paso máx km',d.max())
print('final',km_at(NF-1),round(sum(t['km'] for t in trips),2),len(trips))

falta=[];cortos=[]
for p in PL:
    vis=[any(q[0] is p and q[1]*q[7]>.8 for q in labels(f)) for f in range(NF)];i=next((k for k,v in enumerate(vis) if v),NF);j=i
    while j<NF and vis[j]:j+=1
    print('%-14s primera lectura %.1f s'%(p['name'],(j-i)/30),'' if vis[-1] else 'NO SALE EN LA VISTA FINAL')
    if not vis[-1]: falta.append(p['name'])
    if j-i<27: cortos.append(p['name'])
if cortos: print('AVISO: se leen menos de 0.9 s:',cortos)
assert not falta,('nombres que faltan en la vista final',falta)
assert 28<=NF/30<=30 and len(trips)==J['n_viajes'] and abs(km_at(NF-1)-J['total_km'])<.5,'no coincide con el archivo aprobado'
