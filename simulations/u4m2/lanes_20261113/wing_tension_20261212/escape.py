"""Use a regularized constrained retreat with a finite travel trust region.

The original force-continuation fallback may stop where the linearized
shape is very sensitive to load. Optimize a hinge loss in the same force
coordinates using bounds on predicted motion and an explicit segment
clearance objective. Retain the parent's nonlinear and sweep checks.
"""
import argparse
import numpy as np
from scipy import sparse
import clarabel
import retrieval
import rod_catalog
from unittest.mock import patch
from limits import J,scene,save,limit
from withdraw import ceiling,box_terms,FAILURES
from posture import load_constraints

def guide_terms(w,g,p,dr,m,dm,cushion):
    C,u=box_terms(w,g,p,dr,m,dm,6.25)
    A,b=load_constraints(w,g,p,dr,m,dm,6.25)
    return np.vstack((.35*C[:-1],A[:-2],-1.4*dm,-dm)),np.r_[.35*u[:-1],b[:-2],1.4*(m-25.8),m-26.38]

def update(f,H,Jf,p,dr,step,B,err,C,needs,retreat,weight):
    n=13
    # Minimize competing projected crossing deficits with separate slacks.
    lo=np.r_[np.maximum(-step,2.59-f),-19.]
    hi=np.r_[np.minimum(step,rod_catalog.ROPE_PLANNER_CEILING_N-.14-f),8.]
    M=np.vstack((.065*dr[:58:2].reshape(-1,n),np.diag(np.r_[np.full(12,.84),weight])))
    grad=-M.T@np.r_[np.zeros(len(M)-1),-retreat*weight]
    A=np.vstack((B,-C))
    b=-np.r_[err,needs]
    V=dr[:58:2].reshape(-1,n)
    K=np.vstack((np.eye(n),-np.eye(n),V,-V))
    rhs=np.r_[hi,-lo,np.full(2*len(V),17.),b]
    costs=np.r_[np.ones(len(B)),np.full(len(C),125.)]
    mat=sparse.bmat([[sparse.csc_matrix(K),None],[sparse.csc_matrix(A),-sparse.eye(len(A))]],format="csc")
    reg=sparse.block_diag((M.T@M,sparse.diags(costs)),format="csc")
    cfg=clarabel.DefaultSettings()
    cfg.verbose=False
    res=clarabel.DefaultSolver(sparse.triu(reg,format="csc"),np.r_[grad,np.zeros(len(A))],mat,rhs,[clarabel.NonnegativeConeT(len(rhs))],cfg).solve()
    if str(res.status) not in ("Solved","AlmostSolved"):
        raise ValueError(str(res.status))
    return np.clip(res.x[:n],lo,hi)

def attempt(w,ports,t,key,args):
    d=dict(np.load(J/"holds"/(key+".npz")))
    name=key+"_"+args.tag
    with limit(ceiling(key)),patch.object(retrieval,"constraints",guide_terms),patch.object(retrieval,"solve_step",update):
        try:
            return retrieval.walk(w,ports[str(d["port"])],t[str(d["id"])],d["base"],d["root"],d,name,
                limit=35,base_step=2.7,clear=args.clear,refresh=1,retreat=args.retreat,horizon=args.horizon,feed_weight=args.feed,bend_weight=8.,wall_weight=.85,locked=True,
                resume=key+"_"+args.previous if args.previous else None)
        except FAILURES as e:
            save(J/"failures"/(name+".json"),dict(name=name,reason=str(e)))
            print(name,e)

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("keys",nargs="+")
    a.add_argument("--tag",default="qp")
    a.add_argument("--previous")
    a.add_argument("--horizon",type=float,default=660.)
    a.add_argument("--retreat",type=float,default=8.)
    a.add_argument("--feed",type=float,default=1.55)
    a.add_argument("--clear",type=float,default=7.)
    args=a.parse_args()
    w,g,t=scene()
    for key in args.keys:attempt(w,g,t,key,args)
