"""Place the isolated floor hold at the nearer end of a two-column roof visit."""
from flip_recover import *
from crossing import show_link
def before(e,tag):
    f=next((Z/'atlas').glob(tag+'_*.npz'))
    k,p=fetch(f)
    assert k[-1].startswith('A1')
    lab=k[-1:]+k[:-1]
    depth=[r['length'] for r in p]
    print('Offsets',np.round(depth,2),flush=True)
    path=p[-1:]+p[:-1]
    show_link(e,path[0],path[1],8)
    trial=Z/'atlas'/('start'+tag+'_'+short(lab)+'.npz')
    store(trial,lab,path)
    if cross(e,trial,'carry'+trial.stem):return True
    return run(e,trial,'step'+trial.stem)
if __name__=='__main__':
    e=Scene()
    for item in sys.argv[1:]:
        print('Check',item,before(e,item),flush=True)
