"""Test a different unloaded workspace path with the full payload and a real actuation change.
A failed below-tank segment cannot be repaired by just dropping its failed sample.
"""
from fine_path import *
def redirect(e,ref,out,old,i=0):
    d=read_route(ref)
    item=next(a for a in d['exchanges'] if a['key'].startswith(old))
    name=item['key']
    _,q=fetch(Z/'bridge'/(name+'.npz'))
    a,b=q[i:i+2]
    print('prior',name,'cost',duration(q),flush=True)
    for j,(u,offset) in enumerate([(0.5,.12),(.59,.25),(.72,.32),(.46,.57),(.55,.78),(.4,.055)]):
        label=name+'-recenter'+str(j)
        try:
            m=mixed(a,b,u)
            # Add a neutralizing command to move winch tensions away from the edge.
            desired=m['tension']+offset*(13.-m['tension'])
            refcmd=m['rest']*(1.-(desired-m['tension'])/(plant().ea+m['tension']))
            x=match_length(m['z'],desired,m['base'],m['root'],m['length'],refcmd)
            w=adjust_command(x)
            assert np.max(abs(w['rest']-m['rest']))>.0001
            row=ready(w,level=-45.)
            vv=q[:i+1]+[row]+q[i+1:]
            print('change',j,'rest mm',np.max(abs(w['rest']-m['rest'])),'vertical',m['root'][1]-row['root'][1],flush=True)
            for grid in (8,32):
                base=Z if grid==8 else enhanced(Z,grid)
                dest=base/'verified_moves'/(label+'.npz')
                dest.parent.mkdir(exist_ok=True,parents=True)
                _,_,_,_,meta=audit_pass(e,['']*len(vv),vv,dest,grid=grid,free=True)
                print('checked',label,grid,meta['states'],meta['min_K'],flush=True)
            store(Z/'bridge'/(label+'.npz'),['']*len(vv),vv)
            item.update(key=label,seconds=float(duration(vv)),knots=len(vv))
            choices=read(Z/(ref+'.json'))
            save(Z/(out+'.json'),choices)
            save(Z/(out+'_journey.json'),d)
            assert totals(d)
            return
        except (ValueError,np.linalg.LinAlgError,AssertionError) as err:print('blocked',j,repr(err)[:133],flush=True)
    raise RuntimeError('No replacement')
if __name__=='__main__':redirect(Scene(),*sys.argv[1:4])
