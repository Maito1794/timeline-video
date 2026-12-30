"""Configuración y utilidades compartidas. Nada de aquí depende de una cuenta, un año o una casa concretos."""
import os,sys,json,pathlib,datetime as _dt
import numpy as np,yaml
from zoneinfo import ZoneInfo
RAIZ=pathlib.Path(__file__).resolve().parent
CFG_F=pathlib.Path(os.environ.get('TV_CONFIG','config.yaml')).resolve()
if not CFG_F.exists(): sys.exit(f'Falta {CFG_F}. Copia config.ejemplo.yaml como config.yaml.')
CFG=yaml.safe_load(open(CFG_F,encoding='utf8')) or {}
DIR=CFG_F.parent
AÑO=int(CFG['año']);TZ=ZoneInfo(CFG.get('zona_horaria','UTC'))
DATOS=(DIR/CFG.get('carpeta_datos','datos')).resolve();SAL=(DIR/CFG.get('carpeta_salida','salida')).resolve();SAL.mkdir(parents=True,exist_ok=True)
TITULO=CFG.get('titulo',f'My Travel Timeline {AÑO}').replace('{año}',str(AÑO))
RADIO_LOCAL=float(CFG.get('radio_local_km',12))
F_VIAJES=SAL/f'viajes_{AÑO}.json'
def ts(s):
    d=_dt.datetime.fromisoformat(str(s).replace('Z','+00:00'))
    return (d if d.tzinfo else d.replace(tzinfo=TZ)).timestamp()
def dt(t): return _dt.datetime.fromtimestamp(t,TZ)
def iso(t): return dt(t).isoformat(timespec='seconds')
def hav(a,b):
    a=np.radians(np.asarray(a,float));b=np.radians(np.asarray(b,float))
    h=np.sin((b[...,0]-a[...,0])/2)**2+np.cos(a[...,0])*np.cos(b[...,0])*np.sin((b[...,1]-a[...,1])/2)**2
    return 6371.0088*2*np.arcsin(np.sqrt(np.clip(h,0,1)))
def H(a,b): return float(hav(a,b))
def plen(X): return float(hav(X[:-1],X[1:]).sum()) if len(X)>1 else 0.
class Plano:
    """km al este y al norte de un punto, y de vuelta"""
    def __init__(s,c): s.c=np.array(c,float);s.k=np.array([111.195,111.195*np.cos(np.radians(c[0]))])
    def xy(s,P): return (np.asarray(P,float)-s.c)*s.k      # (norte, este)
    def inv(s,X): return np.asarray(X)/s.k+s.c
