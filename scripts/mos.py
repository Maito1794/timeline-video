import numpy as np,cv2,json
from aprobado import TMP
U=json.load(open(TMP/'teselas.json'))
cv2.setNumThreads(2)
def mosaic(src,z):
    T=[tuple(t[1:]) for t in U['usa'] if t[0]==src and t[1]==z]
    if not T: return None
    xs=[t[1] for t in T];ys=[t[2] for t in T];x0,y0=min(xs),min(ys)
    M=np.zeros(((max(ys)-y0+1)*256,(max(xs)-x0+1)*256,3),np.uint8);A=np.zeros(M.shape[:2],np.uint8)
    for _,x,y in T:
        im=cv2.imread(str(TMP/f'tiles/{src}_{z}_{x}_{y}.jpg'))
        a,b=(y-y0)*256,(x-x0)*256;M[a:a+256,b:b+256]=im;A[a:a+256,b:b+256]=255
    n=2**z;res=360/n/256
    return M,A,x0*360/n-180,y0*360/n-180,res   # origen en grados mercator (y hacia abajo)
