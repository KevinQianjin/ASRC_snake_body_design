"""Append imaging stops at one unchanged base angle and exterior support.

The access part of the parent route is unchanged. Its support may be advanced
along the same line before the run, removing part of its rear envelope.
Verify this subset and both independent rear bounds before reusing any proof.
"""
from limits import J,OUT,save,read_gz,digest,np,released
from underside import scene,read
from refined import Refined
from contextlib import contextmanager
from unittest.mock import patch
from prove_up import validation
import argparse,traceback,extension,refined
from place_routes import FAILURES
from aim_windows import local_triangles,touches_box

def box(w,probe,h,F,dx,maximum=20.):
    # Same conservative inflated rectangular guard with smaller bisection error.
    lo=5.
    tris,half=local_triangles(w,probe,h,F,dx,maximum)
    if touches_box(tris,half+lo):return None
    hi=maximum
    for _ in range(16):
        mid=.5*(lo+hi)
        if touches_box(tris,half+mid):hi=mid
        else:lo=mid
    return lo

def shortened(src,mm):
    p=dict(src)
    b=np.array(src["root_frame"])
    s=np.asarray(src["support_mm"])
    new=s+mm*b[:,0]
    p["support_mm"]=new.tolist()
    assert mm>=0 and b[1,0]>0
    for e in (src["entry"],*src["steering"]):
        roots=np.array([k["root_mm"] for k in e["knots"]])
        r=roots-new
        a=r@b[:,0]
        assert np.min(a)>=0 and np.max(a)+mm<=1084.0+1e-8
        np.testing.assert_allclose(r,np.outer(a,b[:,0]),atol=1e-7,rtol=0.)
    return p

@contextmanager
def precise(free=None):
    from shaft import tight
    from port_study import NativeClearance
    with validation(np.inf,free),patch.object(Refined,"rear_gap",tight),patch.object(NativeClearance,"rear_gap",tight),patch.object(extension,"DenseGuard",Refined),patch.object(refined,"box_margin",box):
        yield

def initial(name):
    r=read_gz(J/"receipts"/(name+".json.gz"))[0]
    assert digest(r["trace"])==r["trace_sha256"]
    return r["trace"]

def plan(w,ports,ts,opt):
    src=shortened(initial(opt.src),opt.shorten)
    if opt.preceding:
        q0=initial(opt.preceding)
        assert src["support_mm"]==q0["support_mm"] and q0["steering"][:len(src["steering"])]==src["steering"]
        src=q0
    g=ports[src["entry_label"]]
    assert src["support_mm"][1]<-g.x-5
    with precise():
        for file in opt.files:
            q=read(OUT/"upward"/file)
            assert q["source"]==src["target_id"]
            key=q["id"]
            label=key+"_infN_"+opt.tag
            path=J/"receipts"/(label+".json.gz")
            if path.exists():
                nxt=initial(label)
                assert src["steering"]==nxt["steering"][:-1] and src["support_mm"]==nxt["support_mm"]
                src=nxt
                continue
            hist=[]
            for i in reversed(range(len(q["options"]))):
                try:
                    print("Join",src["target_id"],key,i,flush=True)
                    row=extension.append(w,g,ts[key],q["options"][i],src)
                    row["study"]="downward_circular_access"
                    row["released_bend"]=bool(released())
                    row["parent"]=opt.src
                    row["shorten_mm"]=opt.shorten
                    row["case"]=label
                    row["file"]=file
                    edge=row["trace"]["steering"][-1]
                    hist.append(dict(index=i,assembled=row["trace_sha256"],knots=len(edge["knots"]),gaps_mm=edge["gaps_mm"]))
                    save(path,[row])
                    save(J/"logs"/(label+"_extension.json"),hist)
                    src=row["trace"]
                    print("Joined",key,hist[-1],flush=True)
                    break
                except (AssertionError,*FAILURES) as e:
                    traceback.print_exc()
                    hist.append(dict(index=i,rejected=type(e).__name__+" "+str(e)))
                    save(J/"logs"/(label+"_extension.json"),hist)
            else:
                break

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--preceding")
    p.add_argument("--tag",required=True)
    p.add_argument("--shorten",type=float,default=260.)
    p.add_argument("--src",default="A2-030_40N_up2_027_1_aim")
    p.add_argument("files",nargs="+")
    opt=p.parse_args()
    plan(*scene(),opt)
