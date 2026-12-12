"""Qualify one or more named station families, keeping partial progress."""
from qualify import *
def go(e,patterns):
    chosen={}
    for pat in patterns:
        for p in sorted((Z/'cases').glob(pat+'*.npz')):
            with np.load(p)as raw:
                chosen[p.stem]=[str(s) for s in raw['keys']if s]
    assert chosen
    selected(e,chosen)
    for f in ordered(chosen):
        assert (enhanced(Z,32)/'proof'/f.name).is_file(),f.stem
    print('PASSED SELECTED',len(chosen),flush=True)
if __name__=='__main__':go(Scene(),sys.argv[1:])
