import sys,io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from cam import *
v=np.hypot(np.diff(CX),np.diff(CY_))/CW[1:]*W;T=N0+NT
ac=np.abs(np.diff(np.c_[np.diff(CX)/CW[1:]*W,np.diff(CY_)/CW[1:]*W],axis=0));ac=np.hypot(*ac.T)[:T]
d=np.diff(np.c_[CX,CY_],axis=0);d/=np.linalg.norm(d,axis=1)[:,None]+1e-12
t=[(d[i]*d[i+8]).sum()<0 and min(v[i],v[i+8])>4 for i in range(T-10)]
lw=np.log(CW[:T]);z=np.abs(np.diff(lw));dz=np.sign(np.diff(lw))*(z>.012)
print('pan máx %.0f p90 %.0f | acel p95 %.1f máx %.1f | inversiones %d | zoom/s máx x%.1f | zooms %d'%(v[:T].max(),np.percentile(v[:T],90),np.percentile(ac,95),ac.max(),(np.diff(np.r_[0,t])==1).sum(),np.exp(np.abs(lw[30:]-lw[:-30]).max()),(np.diff(np.r_[0,np.abs(dz)])==1).sum()),'ancho máx recorrido %.2f'%CW[:T].max())
