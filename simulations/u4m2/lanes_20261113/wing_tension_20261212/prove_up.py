"""Two-way verification in the re-registered scene with 32-subdivision bounds."""
from contextlib import contextmanager
from unittest.mock import patch
from underside import scene,incidence
from limits import J,save,limit,np,released
from withdraw import ceiling,FAILURES
from refined import Refined
from port_study import NativeClearance
import certify,sys,traceback

@contextmanager
def validation(cap,free=None):
    with limit(cap,free),patch.object(NativeClearance,"static",Refined.static),patch.object(NativeClearance,"rear_gap",Refined.rear_gap):
        yield

def check(w,g,t,name,fine=False):
    src=J/"proposals"/(name+".npz")
    d=dict(np.load(src))
    a=d["base"][:,0]
    p=g[str(d["port"])]
    assert p.label.startswith("rib") and a[1]>0 and d["support"][1] < -p.x-5.
    print("Starting",name,"tilt",incidence(a),"steps",len(d["z"]),"peak",d["tension"].max())
    from train import precise
    with precise() if fine else validation(ceiling(name)):
        item=certify.certify(w,g,t,src)
        item["precise_anchor"]=fine
        item["study"]="downward_circular_access"
        item["released_bend"]=bool(released())
        return certify.write_verified(w,g,item,name)
if __name__=="__main__":
    w,g,t=scene()
    fine="--fine" in sys.argv
    for name in [k for k in sys.argv[1:] if k!="--fine"]:
        try:
            check(w,g,t,name,fine)
        except (AssertionError,*FAILURES) as exc:
            save(J/"failures"/(name+("_fine_verify.json" if fine else "_verify.json")),dict(name=name,reason=type(exc).__name__+" "+str(exc)))
            traceback.print_exc()
