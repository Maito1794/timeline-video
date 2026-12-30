"""Fase 1. Lee todas las cuentas, las unifica y escribe el resumen que hay que aprobar.
  python3 verificar.py            crea viajes_AÑO.json (pendiente), verificacion_AÑO.md y verificacion_AÑO.png
  python3 verificar.py --aprobar  lo mismo, y lo marca como aprobado"""
import io,tarfile,urllib.request,collections
from comun import *
import datos
from datos import NOMBRE
F_COR=DIR/f'correcciones_{AÑO}.yaml';COR=(yaml.safe_load(open(F_COR,encoding='utf8')) or {}) if F_COR.exists() else {}
MES='ene feb mar abr may jun jul ago sep oct nov dic'.split()
fd=lambda t:f'{dt(t).day} {MES[dt(t).month-1]}';hh=lambda t:dt(t).strftime('%H:%M')
def geonames():
    f=RAIZ/'cities.json'
    if not f.exists():
        try:
            m=json.load(urllib.request.urlopen('https://registry.npmjs.org/cities.json/latest',timeout=30));b=urllib.request.urlopen(m['dist']['tarball'],timeout=120).read()
            f.write_bytes(tarfile.open(fileobj=io.BytesIO(b)).extractfile('package/cities.json').read())
        except Exception as e: print('Sin GeoNames (',e,'): los lugares nuevos saldrán sin nombre');return [],np.zeros((0,2))
    D=json.load(open(f,encoding='utf8'));return [x['name'] for x in D],np.array([(float(x['lat']),float(x['lng'])) for x in D])
def main(aprobar):
    r=datos.procesar(COR);V=r['V'];pl=r['pl'];casa=r['casa'];nom,GN=geonames();P=[];listas=set(COR.get('respondidas') or [])
    LG=[dict(l,confirmado=l.get('confirmado',True),r=l.get('radio_km',.6),p=(l['lat'],l['lon'])) for l in (CFG.get('lugares') or [])];OM=COR.get('omitir_paradas') or []
    def pregunta(clave,txt):
        if clave not in listas: P.append((clave,txt))
    # --- nombre de la zona base
    base=CFG.get('nombre_base')
    if not base:
        c=[l for l in LG if H(l['p'],casa)<RADIO_LOCAL];base=min(c,key=lambda l:H(l['p'],casa))['nombre'] if c else (nom[int(np.argmin(hav(GN,casa)))] if len(GN) else 'Zona base')
        if not c: pregunta('base',f'**¿Tu zona base se llama {base}?** Es el poblado más cercano a donde pasas más tiempo.')
    lb=next((l for l in LG if l['nombre']==base),None);bp=lb['p'] if lb else (tuple(GN[int(np.argmin(hav(GN,casa)))]) if len(GN) else casa)
    # --- paradas fuera de la zona base: visitas y puntos donde se corta un tramo
    ev=[]
    for v in sorted({(v['t0'],v['t1'],v['p']) for c in r['C'] for v in c['vis'] if v['lvl']==0}):
        if H(v[2],casa)>=RADIO_LOCAL and not any(abs(v[0]-e[0])<1800 and H(v[2],e[2])<.3 for e in ev): ev.append(v)
    fuera=[t for t in V if not t['local']]
    for t in fuera:
        cort=[(a['t1'],b['t0'],a) for a,b in zip(t['legs'],t['legs'][1:])]+[(t['t1'],t['t1'],t['legs'][-1])]
        for a,b,l in cort:
            p=tuple(l['T'][-1][1:])
            if H(p,casa)>=RADIO_LOCAL and not any(e[0]-1800<a<e[1]+1800 and H(e[2],p)<.6 for e in ev): ev.append((a,b,p))
    ev.sort();S=[]
    for e in ev:
        om=next((o for o in OM if H((o['lat'],o['lon']),e[2])<.4),None)
        d,l=min(((H(l['p'],e[2])/l['r'],l) for l in LG),key=lambda x:x[0],default=(9,None))
        if om: k=('om',om.get('motivo','omitida'))
        elif d<=1: k=('l',l['nombre'])
        else: k=None
        for g in S:
            if (k and g['k']==k) or (not k and not g['k'] and H(g['p'],e[2])<.3): g['e'].append(e);break
        else: S.append(dict(k=k,p=e[2],e=[e],l=l if k and k[0]=='l' else None))
    # nombre propuesto con GeoNames para lo que no está en la lista
    for g in S:
        g['om']=bool(g['k'] and g['k'][0]=='om');g['n']=g['l']['nombre'] if g['l'] else None;g['mins']=sum(e[1]-e[0] for e in g['e'])/60
        ref=[(H(l['p'],g['p']),l['nombre']) for l in LG];
        if len(GN): i=int(np.argmin(hav(GN,g['p'])));ref.append((H(GN[i],g['p']),nom[i]))
        g['ref']=min(ref,default=(0,'?'))
        if not g['n'] and not g['om'] and len(GN) and H(GN[i],g['p'])<=.5: g['n']=nom[i];g['l']=dict(nombre=nom[i],p=tuple(GN[i]),confirmado=False,fuente='GeoNames',r=.6)
    m=[]
    for g in S:                                                       # dos grupos que acabaron con el mismo nombre
        q=next((x for x in m if g['n'] and x['n']==g['n']),None)
        if q: q['e']+=g['e'];q['mins']+=g['mins']
        else: m.append(g)
    S=m
    for i,g in enumerate(S,1): g['i']=i
    def parada(p):
        if H(p,casa)<RADIO_LOCAL: return base
        g=min(S,key=lambda g:min(H(p,e[2]) for e in g['e']));return g['n'] or (f"cerca de {g['ref'][1]}" if g['om'] else f"**sin nombre ({g['i']})**")
    def ruta(t):
        o=[]
        for p in [t['legs'][0]['T'][0][1:]]+[l['T'][-1][1:] for l in t['legs']]:
            n=parada(p)
            if not o or o[-1]!=n:o.append(n)
        return ' → '.join(o) if len(o)>1 else 'dentro de '+o[0]
    def medio(t):
        o=[]
        for l in t['legs']:
            n=NOMBRE.get(l['type'],l['type'].lower())
            if n not in o and (l['km']>1.5 or len(t['legs'])==1 or t['km']<3): o.append(n)
        return ' + '.join(o)
    # --- preguntas
    dias=lambda g:', '.join(dict.fromkeys(fd(e[0]) for e in sorted(g['e'])))
    for g in S:
        if g['om']: continue
        q=g['p'];pos=f'{q[0]:.4f}, {q[1]:.4f}'
        if not g['n']: pregunta(f'parada:{q[0]:.3f},{q[1]:.3f}',f"**Parada {g['i']}: ¿cómo se llama?** Está en {pos}, a {g['ref'][0]:.1f} km de {g['ref'][1]}. Fechas: {dias(g)}, {g['mins']:.0f} min en total. "+(f"Propuesta: {g['ref'][1]}." if g['ref'][0]<2 else 'Si no importa, la dejo sin etiqueta.'))
        elif not g['l']['confirmado']: pregunta(f"lugar:{g['n']}",f"**Parada {g['i']}: ¿{g['n']} es el nombre correcto?** {g['l'].get('nota','Lo propongo por cercanía')}. Está en {pos}. Fechas: {dias(g)}.")
    buses=[tuple(l['T'][-1][1:]) for t in V for l in t['legs'] if l['type']=='IN_BUS' and l['km']>=20]+[tuple(l['T'][0][1:]) for t in V for l in t['legs'] if l['type']=='IN_BUS' and l['km']>=20]
    for t in V:
        if t['km']<=25: continue
        F=[l for l in t['legs'] if l['km']>=20];a=[l for l in F if l['type']=='IN_PASSENGER_VEHICLE' and not l.get('tman')]
        corte=[tuple(x['T'][-1][1:]) for x in t['legs'][:-1]];c=dt(t['t0']).strftime('%Y-%m-%d %H:%M')
        if a and min(l['p'] for l in a)<.75 and any(H(p,b)<.4 and H(p,casa)>RADIO_LOCAL for p in corte for b in buses): pregunta('bus:'+c,f"**{fd(t['t0'])}, {ruta(t)}: ¿bus o auto?** Google dice auto (probabilidad {min(l['p'] for l in a):.2f}), pero paraste donde otros días paró el bus. Propuesta: bus.")
        elif any(l['p']<.5 and l['km']>=20 and not l.get('tman') for l in F): pregunta('medio:'+c,f"**{fd(t['t0'])}, {ruta(t)}: ¿en qué viajaste?** Google propone {medio(t)}, con poca seguridad.")
        if any(l['type'] in('FLYING','DESCONOCIDO') and not l.get('tman') for l in t['legs']): pregunta('sindatos:'+c,f"**{fd(t['t0'])}, {ruta(t)}: ¿fue un vuelo?** No hay datos del teléfono en parte del viaje.")
    for d in r['dec']:
        if d['dudosa']: pregunta('limite:'+dt(d['t0']).strftime('%Y-%m-%d %H:%M'),f"**{fd(d['t0'])}, {hh(d['t0'])}: ¿un viaje o dos?** Parada de {d['parada']:.0f} min en {parada(d['p'])}, con límite de {d['limite']:.0f}. Propuesta: {'unir' if d['une'] else 'separar'} {d['km'][0]:.1f} + {d['km'][1]:.1f} km.")
    gr=[n for n in r['notas'] if n['ahora'] is not None and abs(n['ahora']-n['antes'])>5]
    if gr: pregunta('km5',f'**¿Apruebas las {len(gr)} correcciones de más de 5 km de la sección 7?** Propuesta: sí.')
    if COR.get('quitar_puntos'): pregunta('puntos',f"**¿Apruebas quitar a mano {len(COR['quitar_puntos'])} punto(s) falso(s)?** {', '.join(str(x) for x in COR['quitar_puntos'])}.")
    for i,j,x in r['avisos']: pregunta(f'telefono:{i}-{j}',f'**Las cuentas {i+1} y {j+1} están en sitios distintos el {x*100:.0f}% del tiempo en común.** ¿Son dos teléfonos tuyos, o una es de otra persona?')
    # --- JSON
    tot=sum(t['km'] for t in V);C=collections.Counter()
    for t in V:
        for l in t['legs']: C[NOMBRE.get(l['type'],l['type'].lower())]+=l['km']
    lug=[dict(nombre=base,lat=round(float(bp[0]),5),lon=round(float(bp[1]),5),base=True,confirmado=True)]+[dict(nombre=g['n'],lat=round(float(g['l']['p'][0]),5),lon=round(float(g['l']['p'][1]),5),base=False,confirmado=bool(g['l']['confirmado'])) for g in S if g['n']]
    J=dict(version=2,estado='aprobado' if aprobar else 'pendiente',año=AÑO,titulo=TITULO,total_km=round(tot,2),n_viajes=len(V),cuentas=[c['archivo'] for c in r['C']],centro=[round(float(x),5) for x in casa],lugares=lug,
        viajes=[dict(n=i,inicio=iso(t['t0']),fin=iso(t['t1']),km=round(t['km'],3),zona='local' if t['local'] else 'fuera',ruta=None if t['local'] else ruta(t).replace('**',''),tramos=[dict(transporte=l['type'],inicio=iso(l['t0']),fin=iso(l['t1']),km=round(l['km'],3),km_google=round(l['google'],3),fuente_km=l['fuente'],puntos=[[iso(p[0]),round(p[1],6),round(p[2],6)] for p in l['T']],dibujo=[[round(a,6),round(b,6)] for a,b in pl.inv(l['X']).tolist()]) for l in t['legs']]) for i,t in enumerate(V,1)],
        decisiones=[dict(hora=iso(d['t0']),une=d['une'],parada_min=round(d['parada']),manual=d['manual']) for d in r['dec']],correcciones=[dict(hora=iso(n['t']),motivo=n['que'],antes=n['antes'],ahora=n['ahora']) for n in r['notas']],manuales=COR,preguntas=[dict(clave=a,texto=b) for a,b in P])
    json.dump(J,open(F_VIAJES,'w',encoding='utf8'),ensure_ascii=False,indent=None,default=str)
    # --- resumen
    n=lambda x,d=0:f'{x:,.{d}f}';loc=[t for t in V if t['local']];o=[f'# Verificación {AÑO}\n',f"Estado: **{J['estado']}**. Los números de las paradas son los del mapa `verificacion_{AÑO}.png`.\n",'## 1. Preguntas\n']
    o+=[f'{i}. {b} `{a}`' for i,(a,b) in enumerate(P,1)] or ['Ninguna: todo está resuelto.']
    o+=['\n## 2. Totales\n','| | |','|---|---|',f'| Kilómetros | {n(tot)} |',f"| Viajes | {n(len(V))} ({len(loc)} en la zona base, con {n(sum(t['km'] for t in loc))} km; {len(fuera)} fuera, con {n(sum(t['km'] for t in fuera))} km) |",'| Transportes | '+', '.join(f'{k} {n(v)} km' for k,v in C.most_common())+' |',f"| Datos | Del {fd(V[0]['t0'])} al {fd(V[-1]['t1'])}, {hh(V[-1]['t1'])} |",'\n## 3. Cuentas\n']
    if len(r['C'])==1: o.append(f"Una sola cuenta: `{r['C'][0]['archivo']}`.")
    else:
        o+=[f"{len(r['C'])} cuentas, {len(set(r['tel']))} teléfono(s). Los viajes repetidos se cuentan una sola vez.\n",'| Cuenta | Teléfono | Viajes entre | Tramos |','|---|---|---|---|']+[f"| `{c['archivo']}` | {sorted(set(r['tel'])).index(r['tel'][c['i']])+1} | "+(f"{fd(c['acts'][0]['t0'])} y {fd(c['acts'][-1]['t1'])}" if c['acts'] else 'sin viajes')+f" | {len(c['acts'])} |" for c in r['C']]
        if r['dif']: o+=['\nDonde no coincidían en más de 0.3 km:\n','| Fecha | Km de cada versión | Elegida |','|---|---|---|']+[f"| {fd(d['t'])}, {hh(d['t'])} | {' / '.join(n(x,1) for x in d['km'])} | `{r['C'][d['elegida']]['archivo']}` |" for d in r['dif']]
    o+=['\n## 4. Rutas fuera de la zona base\n','| N.º | Fecha | Salida | Ruta | Km | Transporte |','|---|---|---|---|---|---|']+[f"| {i} | {fd(t['t0'])} | {hh(t['t0'])} | {ruta(t)} | {t['km']:.1f} | {medio(t)} |" for i,t in enumerate(V,1) if not t['local']]
    o+=['\n## 5. Unidos y separados (más de 25 km)\n','| Parada | Decisión | Km | Motivo |','|---|---|---|---|']
    for d in r['dec']:
        if d['parada']>240 and not d['une']: continue
        por=d['manual'] or (f"parada de {d['parada']:.0f} min" if d['une'] else ', '.join(x for x,b in((f"parada de {d['parada']:.0f} min con límite de {d['limite']:.0f}",d['parada']>d['limite']),(f"desanda el {d['desanda']*100:.0f}% del camino",d['desanda']>.4),('no avanza en la misma dirección',d['razon']>1.35)) if b))
        o.append(f"| {fd(d['t0'])}, {hh(d['t0'])}, {parada(d['p'])} | {'Unido' if d['une'] else 'Separado'} | {d['km'][0]:.1f} + {d['km'][1]:.1f} | {por} |")
    o+=['\nLas estancias de más de 4 horas siempre separan y no se listan.','\n## 6. Paradas y lugares\n','| N.º | Nombre | Veces | Fechas | Estado |','|---|---|---|---|---|']
    for g in S: o.append(f"| {g['i']} | {g['n'] or ('Sin etiqueta' if g['om'] else '**Sin nombre**')} | {len(g['e'])} | {dias(g)} | "+(g['k'][1] if g['om'] else f"a {g['ref'][0]:.1f} km de {g['ref'][1]}" if not g['n'] else 'confirmado' if g['l']['confirmado'] or f"lugar:{g['n']}" in listas else 'por confirmar')+' |')
    o+=['\n## 7. Correcciones de más de 1 km\n','| Fecha | Google | Usado | Motivo |','|---|---|---|---|']+[f"| {fd(x['t'])}, {hh(x['t'])} | {x['antes']:.1f} | {x['ahora']:.1f} | {x['que']} |" for x in r['notas'] if x['ahora'] is not None and abs(x['ahora']-x['antes'])>1]
    o+=[f"\nTambién: {x['que'].lower()}, el {fd(x['t'])}." for x in r['notas'] if x['ahora'] is None]
    o+=['\n## 8. Rectas largas en el dibujo\n',f"El {r['rectas'][1]*100:.0f}% del recorrido queda en rectas de más de 1 km, y el {r['rectas'][2]*100:.0f}% en rectas de más de 2 km.\n"]
    vis=[]
    for d,a,b,t in sorted(r['largas'],key=lambda x:-x[0]):
        if not any(min(H(a,x)+H(b,y),H(a,y)+H(b,x))<.6 for x,y in vis): vis.append((a,b));len(vis)<=12 and o.append(f'- {d:.1f} km cerca de {min(((H(g["p"],a),g["n"] or g["ref"][1]) for g in S),default=(0,base))[1] if H(a,casa)>RADIO_LOCAL else base}, {fd(t)}.')
    (SAL/f'verificacion_{AÑO}.md').write_text('\n'.join(o)+'\n',encoding='utf8');mapa(fuera,S,pl,casa,bp,base)
    print(f"{J['estado']}: {len(V)} viajes, {tot:,.1f} km, {len(r['C'])} cuenta(s), {len(S)} paradas, {len(P)} pregunta(s)");return P
def mapa(fuera,S,pl,casa,bp,base):
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    xy=lambda p:pl.xy(p)[...,::-1];L=[xy(pl.inv(l['X'])) for t in fuera for l in t['legs']];C=[k for k,t in enumerate(fuera) for l in t['legs']]
    pts=[xy(np.array(g['l']['p'] if g['l'] else g['p'])) for g in S];b0=xy(np.array(bp));A=np.vstack(L+[b0[None]]) if L else b0[None];lo,hi=A.min(0),A.max(0);T=max((hi-lo).max(),5);lo=lo-.07*T;hi=hi+.07*T
    # recuadros: paradas demasiado juntas para el mapa general
    gr=[]
    for i,p in enumerate(pts):
        j=[g for g in gr if any(np.hypot(*(p-pts[k]))<.05*T for k in g)];n=[i]+[k for g in j for k in g];gr=[g for g in gr if g not in j]+[n]
    gr=sorted((g for g in gr if len(g)>1),key=lambda g:-len(g))[:3];cajas=[]
    for g in gr:
        q=np.array([pts[k] for k in g]);c=(q.min(0)+q.max(0))/2;m=max((q.max(0)-q.min(0)).max()*.72,.02*T);cajas.append((c-m,c+m,g))
    fig=plt.figure(figsize=(15 if cajas else 11,10.5));n=max(len(cajas),1);ax=[fig.add_axes([.05,.05,.6 if cajas else .9,.89])]+[fig.add_axes([.7,.05+(n-1-i)*.92/n,.28,.92/n-.07]) for i in range(len(cajas))];cm=plt.cm.tab20
    dentro={k:i for i,c in enumerate(cajas) for k in c[2]}
    for q,(a,(l,h)) in enumerate(zip(ax,[(lo,hi)]+[(c[0],c[1]) for c in cajas])):
        for X,c in zip(L,C):
            Y=X.copy();Y[np.hypot(*(Y-xy(np.array(casa))).T)<3]=np.nan;a.plot(Y[:,0],Y[:,1],color=cm(c%20),lw=1.6,alpha=.85)
        for k,g in enumerate(S):
            if (q==0 and k in dentro) or (q and dentro.get(k)!=q-1): continue
            c='#111' if g['n'] else '#777' if g['om'] else '#c01818';x,y=pts[k];der=x>l[0]+.68*(h[0]-l[0])
            a.plot(x,y,'o',ms=17,color=c,zorder=5);a.text(x,y,str(g['i']),color='w',ha='center',va='center',fontsize=10,weight='bold',zorder=6)
            a.annotate(g['n'] or ('sin etiqueta' if g['om'] else 'sin nombre'),(x,y),xytext=(-13 if der else 13,0),textcoords='offset points',ha='right' if der else 'left',va='center',fontsize=12,color=c,weight='bold',zorder=6,bbox=dict(fc='w',ec='none',alpha=.75,pad=1))
        if q==0:
            a.plot(*b0,'s',ms=11,color='#1a5fb4',zorder=5);a.annotate(f'{base} (zona base)',b0,xytext=(12,0),textcoords='offset points',va='center',fontsize=12,weight='bold',color='#1a5fb4',bbox=dict(fc='w',ec='none',alpha=.75,pad=1))
            for i,c in enumerate(cajas): a.add_patch(plt.Rectangle(c[0],*(c[1]-c[0]),fill=False,ec='#555',ls='--'));a.text(*c[0],f'Recuadro {"ABC"[i]}',fontsize=11,va='top',color='#333')
        a.set_xlim(l[0],h[0]);a.set_ylim(l[1],h[1]);a.set_aspect('equal',adjustable='box');a.set_title('Rutas fuera de la zona base' if q==0 else f'Recuadro {"ABC"[q-1]}',fontsize=14,weight='bold');a.tick_params(labelsize=8);a.grid(alpha=.25)
        if q==0:a.set_xlabel('km al este de la zona base');a.set_ylabel('km al norte')
    plt.savefig(SAL/f'verificacion_{AÑO}.png',dpi=105,facecolor='w');plt.close()
if __name__=='__main__':
    P=main('--aprobar' in sys.argv)
    if P and '--aprobar' in sys.argv: print('Aprobado con preguntas sin responder:',', '.join(a for a,_ in P))
