import numpy as np,cv2,json,struct
from mos import mosaic,U
from cam import merc,CX,CW
from aprobado import TMP,RAIZ
ZM,ZB=U['zmin'],U['zb'];LO,HI=(CX-CW/2).min()-1,(CX+CW/2).max()+1
R14=360/2**14/256
MM=[];meta=[]
def grade(M):
    x=M.astype(np.float32)/255
    l=x.max(2,keepdims=True)
    y=np.where(l>.38,.38+.42*(1-np.exp(-(l-.38)/.42*1.0))*.78,l)      # rodilla: atenúa blancos
    x=x*y/np.maximum(l,1e-3)
    g=x.mean(2,keepdims=True);hi=np.clip((l-.35)/.4,0,1);x=g+(x-g)*(1.06-.38*hi)   # ciudades menos saturadas
    x=np.power(np.clip(x,0,1),.96)*.93
    return np.clip(x*255,0,255).astype(np.uint8)
# tierra GSHHG
def gshhs(res='f'):
    b=str(RAIZ/'bmx/mpl_toolkits/basemap_data')+'/';D=open(b+f'gshhs_{res}.dat','rb');P=[]
    for ln in open(b+f'gshhsmeta_{res}.dat'):
        v=ln.split();ty=int(v[0]);n=int(v[2]);s,nn=float(v[3]),float(v[4]);off,cnt=int(v[5]),int(v[6])
        if ty!=1: continue
        D.seek(off);p=np.frombuffer(D.read(cnt),'<f4').reshape(-1,2).astype(float).copy()
        p[:,0]=np.where(p[:,0]>180,p[:,0]-360,p[:,0])
        if p[:,0].max()<LO or p[:,0].min()>HI: continue
        P.append(p)
    return P
base,A,x0,y0,r10=mosaic('eox',ZM)
land=np.zeros(base.shape[:2],np.uint8)
P=gshhs();print('polig',len(P),[len(p) for p in P][:4])
for p in P:
    q=np.c_[(p[:,0]-x0)/r10,(-merc(np.clip(p[:,1],-80,80))-y0)/r10]
    q=np.clip(q,-30000,30000);cv2.fillPoly(land,[np.round(q*16).astype(np.int32)],255,shift=4)
nl,lb,stt,_=cv2.connectedComponentsWithStats(land,connectivity=8)
big=np.isin(lb,[i for i in range(1,nl) if stt[i,4]*(r10*110)**2>60]).astype(np.uint8)*255
D_=lambda m:cv2.distanceTransform(255-m,cv2.DIST_L2,5)*r10*110   # km mar adentro
al=np.minimum(np.clip((D_(big)-2.0)/20,0,1),np.clip((D_(land)-1.2)/3,0,1));al=(al*al*(3-2*al))*.9
bm,_,bx,by,br=mosaic('bm',ZB)
b=bm.astype(np.float32)/255;b=cv2.GaussianBlur(b,(0,0),1.2)
g=b.mean(2,keepdims=True);b=(g+(b-g)*.95);b=np.power(b,1.25)*np.array([.80,.62,.50],np.float32)  # azul profundo (BGR)
bmg=np.clip(b*255,0,255).astype(np.uint8)
def ocean(M,ox,oy,r):
    h,w=M.shape[:2]
    T=lambda sx,sy,sr:np.float32([[r/sr,0,(ox+r/2-sx)/sr-.5],[0,r/sr,(oy+r/2-sy)/sr-.5]])
    a=cv2.warpAffine(al.astype(np.float32),T(x0,y0,r10),(w,h),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    if a.max()<=0: return M
    B=cv2.warpAffine(bmg,T(bx,by,br),(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    for i in range(0,h,1024):
        s=slice(i,i+1024);aa=a[s][...,None];M[s]=(M[s]*(1-aa)+B[s]*aa+.5).astype(np.uint8)
    return M
prev=None;out=[]
for z in range(ZM,15):
    m_=mosaic('eox',z)
    if m_ is None: continue
    M,A,ox,oy,r=m_
    for i in range(0,len(M),1024): M[i:i+1024]=grade(M[i:i+1024])
    M=ocean(M,ox,oy,r)
    if prev is not None and (A==0).any():
        pm,px,py,pr=prev;T=np.float32([[r/pr,0,(ox+r/2-px)/pr-.5],[0,r/pr,(oy+r/2-py)/pr-.5]])
        U=cv2.warpAffine(pm,T,(M.shape[1],M.shape[0]),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
        M[A==0]=U[A==0]
    out.append((z,M,ox,oy,r));prev=(M,ox,oy,r)
meta=[]
for z,M,ox,oy,r in out[::-1]:
    k=2*(14-z)
    np.save(TMP/f'L{k}.npy',M);meta.append((k,ox,oy,r))
    h,w=M.shape[:2];s=2**.5;nw,nh=int(w/s),int(h/s)
    X=cv2.warpAffine(cv2.GaussianBlur(M,(0,0),.45),np.float32([[s,0,s/2-.5],[0,s,s/2-.5]]),(nw,nh),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
    np.save(TMP/f'L{k+1}.npy',X);meta.append((k+1,ox,oy,r*s))
json.dump(meta,open(TMP/'pyr.json','w'))
