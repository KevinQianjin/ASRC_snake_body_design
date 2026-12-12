"""Search backward from one loaded hold. Forward and reverse certification is separate."""
import argparse
from unittest.mock import patch
from scipy.optimize import minimize
import retrieval
from exit_fit import box_terms
from limits import J,scene,save,limit,np
from place_routes import FAILURES
import rod_catalog
from family import support
import certify
import traceback

# Follow the parent continuation step with the scenario's upper planning bound.

def solve_step(f, H, J, points, dr, limit, B, err, C, needs, retreat, weight=0.2):
    n = dr.shape[-1]
    # Penalise motion of the head and body so that control updates are local.
    A = dr[::3].reshape(-1, n)
    lo = np.r_[np.maximum(-limit, 2.75 - f), -28.0]
    hi = np.r_[np.minimum(limit, rod_catalog.ROPE_PLANNER_CEILING_N - 0.28 - f), 10.0]
    effort = np.diag(np.r_[np.full(12, 1.4), weight])
    M = np.vstack((0.12 * A, effort))
    desired = np.zeros(len(M))
    desired[-1] = -weight * retreat

    # Piecewise quadratic penalties avoid pulling good sections out of alignment.
    def loss(x):
        e = M @ x - desired
        u = np.maximum(0.0, err + B @ x)
        v = np.maximum(0.0, needs - C @ x)
        return ((e @ e + u @ u + 150.0 * (v @ v)) * 0.5, M.T @ e + B.T @ u - 150.0 * C.T @ v)

    res = minimize(
        loss,
        np.zeros(n),
        method="L-BFGS-B",
        jac=True,
        bounds=list(zip(lo, hi)),
        options={"ftol": 1.0e-11, "maxiter": 250, "gtol": 1e-6, "maxcor": 22},
    )
    return res.x

def ceiling(name):
    return float(name.split("_")[1].rstrip("N"))

def plan(w,ports,t,name,opt):
    data=dict(np.load(J/"holds"/(name+".npz")))
    tag=name+"_"+opt.tag
    resume=None
    if opt.offset:
        from preload import init
        resume=name+"_"+opt.offset+"_offset"
        (J/"stroke").mkdir(exist_ok=True)
        init(rod_catalog.InspectionPlant(rod_catalog.HEAD_COM_MM),w,ports["oval"],name+"_"+opt.offset)
        if not (J/"proposals"/("partial_"+resume+".npz")).exists():
            return
    # Keep the original conservative 29.93 N predictor fallback at force folds.
    with patch.object(retrieval, "constraints",box_terms),patch.object(retrieval,"solve_step",solve_step):
        return retrieval.walk(w,ports[str(data["port"])],t[str(data["id"])],data["base"],data["root"],data,tag,
                            limit=opt.steps,base_step=2.,clear=8.,refresh=1,retreat=opt.retreat,
                            horizon=opt.horizon,feed_weight=opt.feed,bend_weight=opt.bend,wall_weight=opt.wall,
                            locked=True,resume=resume)

def check(w,ports,t,name,refit=False):
    file=J/"proposals"/(name+".npz")
    if refit:
        file=support(w,ports,file)
    d=dict(np.load(file))
    print("Checking",file.stem,len(d["z"]),d["tension"].min(),d["tension"].max())
    if np.array_equal(d["z"][0],d["z"][1]):
        import straight_feed
        return straight_feed.check(w,ports,t,file.stem)
    item=certify.certify(w,ports,t,file)
    return certify.write_verified(w,ports,item,file.stem)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["plan","check","support"])
    p.add_argument("names",nargs="+")
    p.add_argument("--steps",type=int,default=42)
    p.add_argument("--horizon",type=float,default=700.)
    p.add_argument("--feed",type=float,default=.85)
    p.add_argument("--bend",type=float,default=32.)
    p.add_argument("--wall",type=float,default=.75)
    p.add_argument("--retreat",type=float,default=7.)
    p.add_argument("--offset")
    p.add_argument("--tag",default="r")
    opt=p.parse_args()
    w,ports,t=scene()
    for name in opt.names:
        with limit(ceiling(name)):
            try:
                if opt.action=="plan":
                    plan(w,ports,t,name,opt)
                else:
                    check(w,ports,t,name,opt.action=="support")
            except (AssertionError,*FAILURES) as exc:
                traceback.print_exc()
                label=name+"_"+opt.action+("_"+opt.tag if opt.action=="plan" else "")
                save(J/"failures"/(label+".json"),dict(name=label,reason=type(exc).__name__+" "+str(exc)))
