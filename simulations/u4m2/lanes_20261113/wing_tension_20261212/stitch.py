"""Join a newly solved stop to an exactly matching approach.

A serialized parent must independently pass before any shared motion is
credited. Recheck every new edge in both directions. The combined replay
still rebuilds its equilibria, support limits, optical checks and static bounds.
"""
import argparse,traceback
from unittest.mock import patch
from limits import J,OUT,np,save,read_gz,digest
from underside import scene,read
from prove_up import validation
from refined import Refined
from independent_family import Families
from validate_turn import recheck
import extension
from place_routes import FAILURES
from verify_route import verify

class CheckedApproach(Families):
    def recheck(self,w,g,route):
        old=self.src
        proof=self.proof
        n=len(old["steering"])
        for key in ("entry","root_frame","support_mm","entry_label","geometry_scope","pose_angles_deg"):
            assert old[key]==route[key]
        assert old["steering"]==route["steering"][:n] and route["steering"][n:]
        assert digest(old)==proof["trace_sha256"] and proof["id"]==old["target_id"]
        assert g.label==proof["port"] and len(proof["checked_edges"])==1+n
        added=route["steering"][n:]
        checked=recheck(w,g,dict(route,entry=added[0],steering=added[1:]))
        assert len(checked)==len(added)
        return proof["checked_edges"]+checked

def extend(opt):
    w,ports,t=scene()
    src=read_gz(J/"receipts"/(opt.src+".json.gz"))[0]["trace"]
    assert np.array(src["root_frame"])[1,0]>0
    prefix=CheckedApproach()
    if opt.check:
        proof=read(J/"verified"/(opt.src+".json"))
    prior=opt.src
    with validation(np.inf),patch.object(extension,"DenseGuard",Refined):
        for arg in opt.files:
            trial=read(OUT/"upward"/arg)
            assert trial["source"]==src["target_id"] and trial["parent"]==prior
            name=trial["id"]+"_infN_"+opt.tag
            log=[]
            out=J/"receipts"/(name+".json.gz")
            for i in reversed(range(len(trial["options"]))):
                try:
                    if opt.check:
                        row=read_gz(out)[0]
                        assert row["trace_sha256"]==digest(row["trace"])
                        prefix.src=src
                        prefix.proof=proof
                        proof=verify(w,ports,row,prefix)
                        save(J/"verified"/(name+".json"),proof)
                        print("Verified",name,proof["recorded_knots"],proof["minimum_recorded_swept_gaps_mm"])
                    else:
                        row=extension.append(w,ports[src["entry_label"]],t[trial["id"]],trial["options"][i],src)
                        row["study"]="downward_circular_access"
                        save(out,[row])
                        log.append(dict(index=i,assembled=row["trace_sha256"],clearance_mm=row["trace"]["steering"][-1]["gaps_mm"]))
                        save(J/"logs"/(name+"_extension.json"),log)
                        print("Assembled",name,log[-1])
                    src=row["trace"]
                    prior=arg
                    break
                except (AssertionError,*FAILURES) as e:
                    traceback.print_exc()
                    if opt.check:raise
                    log.append(dict(index=i,rejected=type(e).__name__+" "+str(e)))
                    save(J/"logs"/(name+"_extension.json"),log)
            else:
                break
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("files",nargs="+")
    p.add_argument("--tag",default="near")
    p.add_argument("--check",action="store_true")
    p.add_argument("--src",default="A2-030_40N_up2_027_1_aim")
    extend(p.parse_args())
