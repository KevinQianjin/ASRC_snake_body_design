from c7 import *
from links import touch, quality
import json
from functools import lru_cache
pre=Path(os.environ["PRE"])
root=Path(os.environ['B'])/'Reference'
pl=json.loads((root/'Checks/placement.json').read_text())
metals=json.load(open(pre/'scenes.json'))['coverU']['objects']
@lru_cache(None)
def asset(path):return mesh2m(tm.load_mesh(path))
def module(n,offset):
    xf=T(z=offset)
    assembly={name:loc(asset(root/'STL'/e['STL']),xf@np.array(e['assembly_from_stl']))for name,e in pl.items()if e['module']=='U'+str(n)}
    assert len(assembly)==18
    for i,(k,p,col)in enumerate(metals):
        if k in ('uscrew','unut')or k.startswith('leaf'):
            assembly[f'{k}_{i}']=loc(asset(pre/'mesh'/(k+'.stl')),xf@np.array(p))
    assert len(assembly)==38
    return assembly
def zc(r,a,b,ns=144):return cylinder(r,min(a,b),max(a,b),ns)
def inspect(m):
    u,v=module(m,-48),module(m+1,48)
    def scan(vv,bb):
        pairs=[(a,b,touch(g,f))for a,g in vv.items()for b,f in bb.items()]
        return dict(pairs=len(pairs),max_mm3=max(x[2]for x in pairs),hits=[x for x in pairs if x[2]>.0001])
    r={'U_pair':scan(u,v)}
    L={k:p for k,p in u.items()if k.startswith('uscrew')and p.bounding_box()[-1]>-12}
    R={k:p for k,p in v.items()if k.startswith('uscrew')and p.bounding_box()[2]<12}
    assert len(L)==len(R)==4
    h=[]
    for tag,a in L.items():
        b=min(R.values(),key=lambda x:a.min_gap(x,1.))
        box=a.bounding_box()
        h.append(dict(x=(box[0]+box[3])/2,y=(box[1]+box[4])/2,near_recess=-box[5],far_recess=b.bounding_box()[2],opposed_gap=a.min_gap(b,1.)))
    r['four_pairs']=h
    base={str(j)+k:v0 for j,d in enumerate([u,v])for k,v0 in d.items()}
    hardware={};env={}
    for sign in [1,-1]:
        xyz=(0,12.5*sign,0)
        hardware['shank'+str(sign)]=zc(1,-3,7).translate(xyz)
        hardware['head'+str(sign)]=zc(1.9,-5,-3).translate(xyz)
        hardware['nut'+str(sign)]=(zc(4/math.sqrt(3),3,4.6,6)-zc(1.001,2.9,4.7)).translate(xyz)
        env['nut_spin'+str(sign)]=zc(4/math.sqrt(3),3,4.6,240).translate(xyz)
    r['stack']=scan(hardware,base)
    r['nut_sweep']=scan(env,base)
    r['flat_screw_to_stack_min_mm']=min(x.min_gap(y,10)for x in list(L.values())+list(R.values())for y in hardware.values())
    r['stack_separate_cyl_max_mm3']=max(touch(a,b) for a,b in itertools.combinations(hardware.values(),2))
    return r
if __name__=='__main__':
    d={}
    for n in range(1,4):
        d[f'U{n}_U{n+1}']=s=inspect(n)
        print(n,s['U_pair'],s['four_pairs'][0],s['stack'],s['nut_sweep'],s['flat_screw_to_stack_min_mm'],s['stack_separate_cyl_max_mm3'],flush=True)
    Path('cad.json').write_text(json.dumps(d,indent=2))
