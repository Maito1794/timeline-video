import numpy as np,cv2,json,skia,colorsys,subprocess,sys,pickle,io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from cam import *
from aprobado import J,RAIZ,TMP,CFG,TITULO
cv2.setNumThreads(1)
PYR=[(k,x,y,r,np.load(TMP/f'L{k}.npy',mmap_mode='r')) for k,x,y,r in sorted(json.load(open(TMP/'pyr.json')))]
R14=PYR[0][3]
def geo(lat,lon): return np.array([lon,-merc(lat)])
def km2w(X): return world(X)
# ---- mapa ----
def sample(L,f):
    k,ox,oy,r,M=L;w=CW[f];res=w/W;x0=CX[f]-w/2;y0=CY_[f]-CY*H*res
    a=(x0-ox)/r;b=(y0-oy)/r;s=res/r;h_,w_=M.shape[:2]
    i0,j0=int(np.floor(b))-3,int(np.floor(a))-3;i1,j1=int(np.ceil(b+H*s))+4,int(np.ceil(a+W*s))+4
    full=i0>=0 and j0>=0 and i1<=h_ and j1<=w_
    I0,J0,I1,J1=max(i0,0),max(j0,0),min(i1,h_),min(j1,w_)
    if I1-I0<4 or J1-J0<4: return None,False
    sub=np.ascontiguousarray(M[I0:I1,J0:J1])
    T=np.float32([[s,0,a-J0+s/2-.5],[0,s,b-I0+s/2-.5]])
    return cv2.warpAffine(sub,T,(W,H),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE),full
def basemap(f):
    kf=2*np.log2(CW[f]/W/R14)-.45;kf=min(max(kf,0),len(PYR)-1.001);k=int(kf);t=kf-k
    # nivel fino solo si cubre todo el cuadro
    while k<len(PYR)-1:
        A,ok=sample(PYR[k],f)
        if ok: break
        k+=1;t=0
    if t<.02: return A
    B,ok=sample(PYR[k+1],f)
    return cv2.addWeighted(A,1-t,B,t,0) if ok else A
# ---- colores ----
drawn=[i for i,t in enumerate(trips) if t['drawn']];rank={k:i for i,k in enumerate(drawn)}
def color(k):
    i=rank.get(k,0);h=(.02+i*.381966)%1                  # tono por el ángulo áureo
    return tuple(int(round(255*v)) for v in colorsys.hls_to_rgb(h,(.60,.55,.64)[i%3]+(.05 if .60<h<.72 else 0),.96))   # vivos; el azul puro, algo más claro
def sk(c,a=255): return skia.Color(*c,int(a))
# ---- trazos (coordenadas: mercator*1000 respecto a casa) ----
O=world(np.zeros(2))
def loc_(P): return (P-O)*1000
def simp(P,eps):
    q=cv2.approxPolyDP(np.float32(P).reshape(-1,1,2),eps,False).reshape(-1,2);return q if len(q)>1 else np.float32([P[0],P[-1]])
def mkpath(P):
    p=skia.Path();p.moveTo(float(P[0,0]),float(P[0,1]))
    for x,y in P[1:]: p.lineTo(float(x),float(y))
    return p
paints=[]
for i,m in enumerate(moves):
    if m['kind']!='paint': continue
    P=loc_(world(m['X']));m['P']=P;m['d']=cumd(m['X'])
    paints.append((i,m,mkpath(simp(P,.05)),color(m['trip'])))
# ---- tipografía ----
TFB=skia.Typeface.MakeFromFile(str(RAIZ/'OSB.ttf'));TFM=skia.Typeface.MakeFromFile(str(RAIZ/'OSM.ttf'));TFG=skia.Typeface.MakeFromFile(str(RAIZ/'GELO.ttf'))
def font(tf,s): 
    f=skia.Font(tf,s);f.setSubpixel(True);f.setEdging(skia.Font.Edging.kAntiAlias);f.setHinting(skia.FontHinting.kNone);return f
F1,F2,F3,FL,FN,FC=font(TFB,108),font(TFB,42),font(TFG,59),font(TFB,31),font(TFB,34),font(TFM,17)
def blur(s): return skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,s)
def text(c,s,x,base,F,anchor=.5,a=1.,sh=(7,.85),sh2=(2,.6),col=(255,255,255)):
    w=F.measureText(s);x=x-w*anchor
    for sg,al in(sh,sh2): c.drawString(s,x,base+(2 if sg>3 else 1),F,skia.Paint(AntiAlias=True,Color=skia.Color(0,0,0,int(255*al*a)),MaskFilter=blur(sg)))
    c.drawString(s,x,base,F,skia.Paint(AntiAlias=True,Color=sk(col,255*a)));return w
CAP=.714   # altura de mayúscula Open Sans
# ---- lugares ---- viaje: dx,dy,ancla ; final: dx,dy,ancla ; z: zoom base
PL=[dict(p) for p in PLC]
cxs,cys=pos[:,0],pos[:,1]
AR={n:t for t,h,n in HS if n!='zoom'}
for p in PL:
    p['w']=geo(p['lat'],p['lon']);p['f']=0 if p['base'] else inv_tau(AR[p['name']])-PRE   # justo al llegar
FEND=N0+NT
def lsize(f): return 39 if f<FEND+18 else 33     # nombres más grandes durante el recorrido
FLB=font(TFB,31)
def ease(u): u=np.clip(u,0,1);return u*u*(3-2*u)
def label_box(p,f):
    s=W/CW[f];x=(p['w'][0]-CX[f])*s+W/2;y=(p['w'][1]-CY_[f])*s+CY*H
    e=float(f>=FEND+18);z=ease(np.log(.42*FA/CW[f])/np.log(.42/.19)) if 'z' in p else 0
    v=np.array(p['v'],float)*(1-z)+np.array(p.get('z',p['v']),float)*z;v=v*(1-e)+np.array(p.get('e',p['v']),float)*e
    w=FLB.measureText(p['name'])*lsize(f)/31;lx=x+v[0]-w*v[2];ly=y+v[1]
    return x,y,lx,ly,w
def labels(f):
    o=[]
    for p in PL:
        a=ease((f-p['f']+1)/8)
        if a<=0: continue
        x,y,lx,ly,w=label_box(p,f)
        if x<-250 or x>W+250 or y<-60 or y>H+60: continue
        hd=ease((ly-318)/40)   # no entrar bajo el encabezado
        mg=12 if f>=FEND+18 else 52;ov=max(mg-lx,lx+w-(W-mg),ly-(H-125),0);nm=float(np.clip(1-ov/45,0,1))*float(1-ease((f-FEND-4)/12)+ease((f-FEND-24)/12))
        o.append((p,a*hd,x,y,lx,ly,w,nm))
    return o
# ---- "+N km" ----
def active(f):
    if f<N0 or f>=FEND: return None
    i,u,_=at(f);return i,u,moves[i]
tripf={}
for f in range(N0,FEND):
    i,u,m=active(f)
    k=m['trip'];T_=trips[k]
    if m['kind']=='paint' and T_['km']>=8: tripf.setdefault(k,[]).append((f,i,u))
def prog(k,m,u):
    a,b=m['a'],m['b'];return trips[k]['km']*(a+(b-a)*u)
def scr(P,f): s=W/CW[f];return np.array([(P[0]-CX[f])*s+W/2,(P[1]-CY_[f])*s+CY*H])
KMT={}
CAND=[(40,12,0),(-40,12,1),(0,-38,.5),(0,62,.5),(34,-26,0),(-34,-26,1),(34,50,0),(-34,50,1)]
runs_=[]
for k,L in tripf.items():
    L.sort();r=[L[0]]
    for q in L[1:]:
        if q[0]==r[-1][0]+1:r.append(q)
        else: runs_.append((k,r));r=[q]
    runs_.append((k,r))
for k,r in runs_:
    if len(r)<8: continue     # demasiado breve para leerse
    C=np.zeros((len(r),len(CAND)))
    for n,(f,i,u) in enumerate(r):
        p=scr(pos[f],f);lab=labels(f);w=FN.measureText('+%d km'%round(trips[k]['km']))
        path=[scr(pos[g],f) for g in range(max(N0,f-14),min(FEND,f+10))]
        for c,(dx,dy,an) in enumerate(CAND):
            x0=p[0]+dx-w*an;x1=x0+w;y0=p[1]+dy-30;y1=p[1]+dy+6
            cost=0.
            if x0<20 or x1>W-20 or y0<330 or y1>H-90: cost+=50
            for q,a,lx0,ly0,lx,ly,lw,_n in lab:
                ox=min(x1,lx+lw)-max(x0,lx)+16;oy=min(y1,ly+8)-max(y0,ly-28)+12
                if ox>0 and oy>0: cost+=20
                if x0-10<lx0<x1+10 and y0-10<ly0<y1+10: cost+=4
            for q in path:
                if x0-8<q[0]<x1+8 and y0-6<q[1]<y1+6: cost+=.8
            C[n,c]=cost+(0,.3,.6,.6,.2,.4,.2,.4)[c]
    V=C.copy();B=np.zeros(C.shape,int);sw=30*(1-np.eye(len(CAND)))
    for n in range(1,len(r)):
        q=V[n-1][:,None]+sw;B[n]=q.argmin(0);V[n]+=q.min(0)
    c=[int(V[-1].argmin())]
    for n in range(len(r)-1,0,-1): c.append(int(B[n][c[-1]]))
    c=c[::-1];v=np.array([CAND[j] for j in c],float);cut=[n for n in range(1,len(c)) if c[n]!=c[n-1]]
    for n,(f,i,u) in enumerate(r): KMT[f]=(k,prog(k,moves[i],u),v[n],min([1,(n+1)/5,(len(r)-n)/4]+[(abs(n-q+.5)+.5)/4 for q in cut]))
_hit=set()
for f,(k,v,(dx,dy,an),a) in KMT.items():
    p=scr(pos[f],f);w=FN.measureText('+%d km'%v);x0=p[0]+dx-w*an;y0=p[1]+dy-26
    for q,al,x,y,lx,ly,lw,nm in labels(f):
        if al*nm>.05 and ((min(x0+w,lx+lw)>max(x0,lx)-4 and min(y0+29,ly+5)>max(y0,ly-24)-3) or (x0-6<x<x0+w+6 and y0-4<y<y0+33)): _hit.add(f)
for f in list(KMT):
    if _hit:
        g=min(abs(f-h) for h in _hit);k,v,o_,a=KMT[f];KMT[f]=(k,v,o_,a*min(1,g/4))
CR1='EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2024)'
CR2='CC BY-NC-SA 4.0 · Bathymetry: NASA Blue Marble · Coastline: GSHHG'+CFG.get('creditos_lugares',' · Places: GeoNames (CC BY 4.0)')
CR1=CFG.get('credito_mapa',CR1);ES=CFG.get('idioma_textos','en')=='es'
PIE=f"{len(trips):,} {'viajes' if ES else 'trips'} · {MESES[dt(trips[0]['t0']).month-1]}–{MESES[dt(trips[-1]['t0']).month-1]} {J['año']}"
NTR=len(trips)
def draw(f):
    f=int(f);bg=basemap(f)
    img=np.empty((H,W,4),np.uint8);img[...,:3]=bg;img[...,3]=255
    # oscurecer arriba y un poco abajo
    g=np.ones(H,np.float32);y=np.arange(H);g=1-.35*np.clip(1-(y-120)/330,0,1)**1.3;g*=1-.35*np.clip((y-1800)/120,0,1)
    img[...,:3]=(img[...,:3]*g[:,None,None]+.5).astype(np.uint8)
    sf=skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W,H,skia.kBGRA_8888_ColorType,skia.kPremul_AlphaType),img)
    c=sf.getCanvas();s=W/CW[f]/1000;o=scr(O,f);t=tau(max(N0,min(f,FEND-1)));fin=f>=FEND-1
    c.save();c.translate(float(o[0]),float(o[1]));c.scale(s,s)
    vis=[]
    for i,m,pa,col in paints:
        if m['f0']>=t and not fin: continue
        if m['f1']>t and not fin:
            u=(t-m['f0'])/m['n'];d=m['d'];L=u*d[-1];j=np.searchsorted(d,L);P=m['P'][:j]
            q=np.array([np.interp(L,d,m['P'][:,0]),np.interp(L,d,m['P'][:,1])]);P=np.vstack([P,q])
            if len(P)<2: continue
            pa=mkpath(simp(P,.05))
        vis.append((pa,col,(6 if m['reg'] else 4)))
    def st(pa,w,color_): c.drawPath(pa,skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=w/s,StrokeCap=skia.Paint.kRound_Cap,StrokeJoin=skia.Paint.kRound_Join,Color=color_))
    for pa,col,w in vis:
        st(pa,w+7,skia.Color(0,0,0,38));st(pa,w+3.4,skia.Color(0,0,0,90));st(pa,w,sk(col))
    c.restore()
    c.drawRect(skia.Rect.MakeWH(W,400),skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,400)],[skia.Color(0,0,0,125),skia.Color(0,0,0,105),skia.Color(0,0,0,0)],[0,.62,1])))
    # lugares
    lab=labels(f)
    for p,a,x,y,lx,ly,w,nm in lab:
        far=np.hypot(np.clip(x,lx,lx+w)-x,ly-11-y)
        if far>46 and nm>.02:   # línea guía si el nombre se apartó
            tx=float(np.clip(x,lx+4,lx+w-4));ty=ly+7 if ly<y else ly-29
            for wd,cc in((4,skia.Color(0,0,0,int(120*a*nm))),(1.8,skia.Color(255,255,255,int(210*a*nm)))): c.drawLine(float(x),float(y),tx,float(ty),skia.Paint(AntiAlias=True,StrokeWidth=wd,Color=cc))
        c.drawCircle(x,y+1,8.5,skia.Paint(AntiAlias=True,Color=skia.Color(0,0,0,int(150*a)),MaskFilter=blur(2)))
        c.drawCircle(x,y,6,skia.Paint(AntiAlias=True,Color=skia.Color(255,255,255,int(255*a))))
    for p,a,x,y,lx,ly,w,nm in lab: nm*a>.01 and text(c,p['name'],lx,ly,font(TFB,lsize(f)),0,a*nm,(5,.9),(1.6,.8))
    # marcador
    if f<FEND+14:
        a=1-ease((f-FEND)/12);ff_=min(f,FEND-1);i,u,m=active(max(ff_,N0));col=color(next_draw(i))
        p=scr(pos[ff_],f)
        c.drawCircle(*map(float,p),30,skia.Paint(AntiAlias=True,Color=sk(col,170*a),MaskFilter=blur(13)))
        c.drawCircle(*map(float,p),20,skia.Paint(AntiAlias=True,Color=sk(col,255*a)))
        c.drawCircle(*map(float,p),14,skia.Paint(AntiAlias=True,Color=skia.Color(255,255,255,int(255*a))))
    if f in KMT:
        k,v,(dx,dy,an),a=KMT[f];p=scr(pos[f],f);text(c,'+%s km'%format(int(v),','),p[0]+dx,p[1]+dy,FN,an,a,(5,.95),(1.6,.8))
    # encabezado
    text(c,format(int(round(km_at(f))),',')+' km',W/2,137+108*CAP/2,F1,.5,1,(11,.8),(3,.55))
    e=ease((f-FEND-2)/14)
    if e<1: text(c,month_at(min(f,FEND-1)),W/2,216+42*CAP/2,F2,.5,1-e,(7,.85),(2,.6))
    if e>0: text(c,PIE,W/2,216+42*CAP/2,F2,.5,e,(7,.85),(2,.6))
    text(c,TITULO,W/2,283+59*.69/2,F3,.5,1,(8,.85),(2,.6))
    text(c,CR1,20,H-42,FC,0,.92,(3,.9),(1,.7));text(c,CR2,20,H-18,FC,0,.92,(3,.9),(1,.7))
    sf.flushAndSubmit()
    out=img[...,:3]
    if f<N0: out=(out*(f/N0)**1.3).astype(np.uint8)
    return out
def next_draw(i):
    for j in range(i,len(moves)):
        if moves[j]['kind']=='paint': return moves[j]['trip']
    return next(moves[j]['trip'] for j in range(len(moves)-1,-1,-1) if moves[j]['kind']=='paint')
if __name__=='__main__':
    if sys.argv[1]=='f':
        for f in sys.argv[2:]: cv2.imwrite(str(TMP/f'f{int(f):03d}.png'),draw(int(f)))
    elif sys.argv[1]=='i':
        for p in PL: print(p['name'],round(float(p['f'])))
        print(len(drawn));print([(r[0][0],r[-1][0],k,round(trips[k]['km'])) for k,r in runs_])
    else:
        a,b,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
        P=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-profile:v','high','-crf','23','-preset','veryfast','-threads','1','-g','60','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-video_track_timescale','15360',out+'.part.mp4'],stdin=subprocess.PIPE)
        for f in range(a,b): P.stdin.write(np.ascontiguousarray(draw(f)).tobytes())
        P.stdin.close();assert P.wait()==0
        import os;os.rename(out+'.part.mp4',out)
