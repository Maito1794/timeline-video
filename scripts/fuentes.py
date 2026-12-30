"""Crea OSB.ttf, OSM.ttf (Open Sans) y GELO.ttf (Gelasio con cifras antiguas) desde Google Fonts."""
import os,urllib.request,pathlib
os.chdir(pathlib.Path(__file__).resolve().parent)
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
R='https://raw.githubusercontent.com/google/fonts/main/ofl/'
for n,u in(('OpenSans.ttf','opensans/OpenSans%5Bwdth%2Cwght%5D.ttf'),('Gelasio.ttf','gelasio/Gelasio%5Bwght%5D.ttf')):
    if not os.path.exists(n): urllib.request.urlretrieve(R+u,n)
for w,o in((700,'OSB.ttf'),(500,'OSM.ttf')): instancer.instantiateVariableFont(TTFont('OpenSans.ttf'),{'wght':w,'wdth':100}).save(o)
f=instancer.instantiateVariableFont(TTFont('Gelasio.ttf'),{'wght':700});g=f['GSUB'].table;m={}
for r in g.FeatureList.FeatureRecord:
    if r.FeatureTag=='onum':
        for i in r.Feature.LookupListIndex:
            for st in g.LookupList.Lookup[i].SubTable: m.update(getattr(getattr(st,'ExtSubTable',st),'mapping',{}))
for t in f['cmap'].tables:
    for c in range(48,58):
        if c in t.cmap and t.cmap[c] in m: t.cmap[c]=m[t.cmap[c]]
f.save('GELO.ttf')
