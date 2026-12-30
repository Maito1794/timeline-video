"""Fase 2: lo único que se lee es viajes_AÑO.json, y tiene que estar aprobado."""
from comun import *
if not F_VIAJES.exists(): sys.exit(f'Falta {F_VIAJES}. Corre primero: python3 verificar.py')
J=json.load(open(F_VIAJES,encoding='utf8'))
if J['estado']!='aprobado' and os.environ.get('SIN_APROBAR')!='1': sys.exit(f"{F_VIAJES.name} está '{J['estado']}'. Revisa verificacion_{AÑO}.md y corre: python3 verificar.py --aprobar")
CASA=np.array(J['centro']);PL=Plano(CASA)
VIAJES=[]
for v in J['viajes']:
    X=np.vstack([PL.xy(t['dibujo']) for t in v['tramos']])[:,::-1]        # (este, norte) en km
    VIAJES.append(dict(t0=ts(v['inicio']),t1=ts(v['fin']),km=v['km'],local=v['zona']=='local',X=X,tipos={t['transporte'] for t in v['tramos']},tren=sum(t['km'] for t in v['tramos'] if t['transporte']=='IN_TRAIN')))
if any('FLYING' in v['tipos'] for v in VIAJES) or any(v['tren']>=float(CFG.get('tren_3d_min_km',100)) for v in VIAJES):
    print('AVISO: hay vuelos o trenes largos. Estos scripts los dibujan como punto: el modelo 3D y la cámara de vuelo del prompt no están programados todavía.')
TMP=SAL/'trabajo';TMP.mkdir(exist_ok=True)
