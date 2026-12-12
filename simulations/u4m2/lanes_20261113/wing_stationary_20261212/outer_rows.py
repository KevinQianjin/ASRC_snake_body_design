"""Promote close lower-row configurations and test their two-visit completions."""
from reassign import *
from grow_set import continue_group
from floor_banks import trials
from flip_recover import cross
def finisher(e,pr,tag):
    k,v=fetch(next((Z/'atlas').glob(pr+'_*.npz')))
    print('SEED',pr,quality_test(e,k,v),flush=True)
    report_loads(e,k,v)
    path=prepared(e,k,v,tag,'atlas',32,.47)
    if not path:return False
    return connect_all(e,path) or cross(e,path,'exit'+path.stem)
def endpoint(e):
    try:
        if not finisher(e,'xextendL32u38a3b','tail166'):
            print('Retained near miss only',flush=True)
    except (AssertionError,ValueError,np.linalg.LinAlgError,StopIteration):traceback.print_exc()
    grid=[(25,32,['acrossfiberL25v31','joinborderL25v30','swiftre4t4']),
        (31,38,['acrossfiberL25v31','cornerborderL33v38','rangeextendL30u34']),
        (19,25,['acrossfiberL20v25','stationcols384042','z1_140']),
        (16,20,['acrossfiberL20v25','stationlo16t19'])]
    for seq in [1,0,2]:
        for lo,hi,sources in grid:
            k=panels()['L'][lo:hi]
            if any((Z/'cases').glob('*_'+short(k)+'.npz')):continue
            for j,pr in enumerate(sources):
                try:
                    name='outer'+str(lo)+'w'+str(hi)+'d'+str(seq)+'p'+str(j)
                    ok=continue_group(e,k,pr,seq,name)
                    if ok:
                        print('SOLUTION',lo,hi,flush=True)
                        if lo in (31,16,19) or any((Z/'cases').glob('*_166,168,170,172,174,176.npz')):return
                        break
                except (ValueError,AssertionError,StopIteration,np.linalg.LinAlgError) as err:print('skip',name,repr(err)[:64],flush=True)
    for lo,hi,pr in [(25,32,['acrossfiberL25v31','swiftre4t4','joinborderL25v30','rspan0_155,:x']),
                    (31,38,['cornerborderL33v38','rangeextendL30u34','link0right3_:x','rspan0_15,:xz'])]:
        if trials(e,'L',lo,hi,pr,0,28):return
if __name__=='__main__':endpoint(Scene())
