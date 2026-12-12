"""Check only newly proposed visits against the same CAD, control and equilibrium screen."""
from patch_dense import *
from gate_checks import compute
def selected(e,plan,level=32):
    tracks=ordered(plan)
    simplify(e,plan)
    root=enhanced(Z,level)
    out=Z/'proof'
    aux=Z/'fixed';aux.mkdir(exist_ok=True)
    for path in tracks:
        print('TRACK',path.stem,flush=True)
        process(e,[path],out,grid=8)
        if not (out/path.name).exists():
            try:repair(e,path,out,aux,grid=8)
            except Exception:traceback.print_exc();continue
        try:
            done=densify(e,False,path.stem,root,level)
        except (ValueError,AssertionError,np.linalg.LinAlgError) as error:
            print("Unresolved segment",path.stem,repr(error)[:140],flush=True)
            done=False
        if not done:
            try:intervention(e,path.stem,False,level,maximum=12)
            except Exception:traceback.print_exc()
        if (root/'proof'/path.name).is_file():print("VERIFIED",path.stem,flush=True)
if __name__=='__main__':
    plan=read(Z/(sys.argv[1]+'.json'))
    old={}
    for p in sys.argv[2:]:old.update(read(Z/(p+'.json')))
    part={k:v for k,v in plan.items() if sorted(old.get(k,[]))!=sorted(v)}
    print("New visits",len(part))
    selected(Scene(),part)
