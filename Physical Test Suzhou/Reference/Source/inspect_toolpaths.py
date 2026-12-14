"""Verify sliced openings and projected root continuity for the published layouts."""
import json,sys,os
from pathlib import Path
import sliced as sc
import metrology as m
import seat_length as ends
root=Path.cwd()
store=root/'measures'
store.mkdir(exist_ok=True)
def save(key,obj):
    (store/(key+'.json')).write_text(json.dumps(obj,indent=2,default=lambda o:o.tolist()))
def bed(t):
    return json.loads((root/'records'/(t+'.json')).read_text())['items']
sc.bed=bed
sc.done=save
src=(Path(m.__file__).read_text())
part=src[src.index('def root_tracks'):src.index('def baseline')]
part=part.replace("def root_tracks():","def root_tracks(code):").replace("for code in ['T01','C6']:","for code in [code]:").replace("done('roots_gcode',allrows)","return allrows[code]")
exec(part,m.__dict__)
m.bed=bed
oldpaths=sc.paths
for f in sorted((root/'records').glob('*.json')):
    k=f.stem
    if (store/('tracks_'+k+'.json')).exists()and (not k in ['PL10','PL13','PL14','PL15','C7-T01']or (store/('neck_'+k+'.json')).exists()):continue
    if k not in ['PL10','PL13','PL14','PL15','PL08','PL11','C7-T01','C7-T02','C7-T03','JT02'] and not k.startswith(('PL09','PL12')):continue
    arr=oldpaths(k)
    sc.paths=lambda code:arr
    sc.scan(k)
    if k in ['PL10','PL13','PL14','PL15','C7-T01']:
        m.paths=sc.paths
        out=m.root_tracks(k)
        flat=sum(out.values(),[])
        assert len(flat)==240
        print(k,'split',sum(u['tracks_merged_002']!=1 for u in flat),flush=True)
        ends.paths=sc.paths
        ends.bed=lambda token:bed(k)
        ends.done=lambda key,r:save('pinends_'+k,r)
        ends.main()
        save('neck_'+k,out)
