"""Connect neighboring holds with a loaded intermediate shape clear of the wall.

A change of winch length at one central waypoint can pull the sensor away
from the fastener row as the carriage travels. Keep the fixed insertion axis.
"""
from train import initial,precise
from limits import J,OUT,save,np
from limits import released
from underside import scene,read
from retrieval import local,FAILURES
from reel_fit import qp,FixedWinch,InspectionPlant,HEAD_COM_MM,cho_solve
from refined import Refined,refined_body
from passage import rims,limiting_faces
from active_motion import Rejected
import extension
import argparse,traceback

def via(w,g,p,end,u,buffer):
    b=np.asarray(p["root_frame"]); a=b[:,0]
    k=p["steering"][-1]["knots"][-1]
    x=np.asarray(k["root_mm"])
    guard=Refined(g,a,np.asarray(p["support_mm"]))
    plant=InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    m=FixedWinch(plant)
    z=(1-u)*np.array(k["z"])+u*np.array(end["z"])
    base=((1-u)*np.ravel(k["commands_mm"])+u*np.ravel(end["rest"])).reshape(3,4)/1000.
    initial=u*end["shift"]
    r=np.zeros(13)
    choices=[]
    profile=[]
    def evaluate(z,cmd,root):
        pts,ang,F=local(plant,z,g,6.)
        return pts@b.T+x+root*a,b@F,ang,m.drive.force(z,cmd).ravel()
    for j in range(7):
        cmd=base+r[:12].reshape(3,4)*1.e-5
        shift=initial+r[-1]
        z,res,_=m.solve(z,cmd)
        if res>2.e-7:raise Rejected("residual")
        pts,F,ang,f=evaluate(z,cmd,shift)
        row=dict(index=j,shift_mm=shift,M6_deg=ang,min_N=f.min(),max_N=f.max(),body_mm=refined_body(w,pts[:50]),rims_mm=rims(g,pts).tolist())
        try:
            gaps=guard.static(w,pts[:50],F)
            row["gaps_mm"]=list(gaps)
            if f.min()>2.52 and (released() or ang<26.95) and min(gaps)>5.32 and plant.geometry_constraints(z).min()>-1.e-7:
                score=min(gaps[1],9.)+min(gaps[0],6.2)+.25*min(gaps[2],8.)
                choices.append((score,j,dict(z=z.tolist(),rest=(cmd*1000).ravel().tolist(),shift=shift)))
                if gaps[1]>buffer-.15 and j>0:
                    profile.append(row)
                    break
        except FAILURES as e:row["failure"]=str(e)
        profile.append(row)
        print("Bridge",j,row,flush=True)
        m.tangent(z,cmd)
        gradient=m.drive.energy(z,cmd)[1]
        G=np.column_stack([(m.drive.energy(z,cmd+v.reshape(3,4)*1.e-7)[1]-gradient)/1.e-7 for v in np.eye(12)])
        dz=-cho_solve(m.factor,G)*1.e-5
        h=2.e-4
        perturb=[evaluate(z+dz@v[:12],cmd+v[:12].reshape(3,4)*1.e-5,shift+v[-1]) for v in np.eye(13)*h]
        def diff(i,current):
            return (np.stack([t[i] for t in perturb],axis=-1)-np.asarray(current)[...,None])/h
        dr=diff(0,pts); dF=diff(1,F); dm=diff(2,ang); df=diff(3,f)
        def margins(P):
            return np.r_[rims(g,P),refined_body(w,P[:50])]
        L=margins(pts)
        Jg=np.column_stack([(margins(pts+h*v)-margins(pts-h*v))/(2*h) for v in dr.transpose(2,0,1)])
        n,points,val=limiting_faces(w,g,pts[49],F)
        B=np.einsum("nl,kla,nk->na",n,dF,points-pts[49])-(n@F.T)@dr[49]
        C=np.vstack((5.*Jg,2.3*B,4.*df,-4.*dm))
        gap=np.r_[5.*(L-5.88),2.3*(val-buffer),4.*(f-2.68),4.*(26.55-ang)]
        if released(): C,gap=C[:-1],gap[:-1]
        bound=np.r_[np.full(12,140.),4.]
        dx=qp(C,gap,np.r_[np.full(12,.075),.18],r,-bound,bound,np.r_[np.full(12,17.),1.6])
        z=z+dz@(.89*dx[:12])
        r+=.89*dx
    return (max(choices)[2] if choices else None),profile

def run(opt):
    w,ports,ts=scene()
    src=initial(opt.src)
    g=ports[src["entry_label"]]
    with precise():
        for file in opt.files:
            q=read(OUT/"upward"/file)
            assert q["source"]==src["target_id"]
            key=q["id"]
            label=key+"_infN_"+opt.tag
            path=J/"receipts"/(label+".json.gz")
            if path.exists():
                nxt=initial(label)
                assert src["steering"]==nxt["steering"][:-2] and src["support_mm"]==nxt["support_mm"]
                src=nxt
                continue
            hist=[]
            for u,buf,ind in ((.50,8.2,-1),(.44,9.5,0),(.64,9.,-1)):
                record=dict(fraction=u,clearance_objective_mm=buf,option=ind)
                hist.append(record)
                try:
                    end=q["options"][ind][-1]
                    mid,profile=via(w,g,src,end,u,buf)
                    record["iterates"]=profile
                    if mid is None:raise Rejected("no intermediate state")
                    save(J/"logs"/(label+"_extension.json"),hist)
                    row=extension.append(w,g,ts[key],[mid,end],src)
                    row.update(released_bend=bool(released()),study="downward_circular_access",parent=opt.parent,shorten_mm=opt.shorten,case=label,file=file)
                    record.update(assembled=row["trace_sha256"],knots=[len(e["knots"]) for e in row["trace"]["steering"][-2:]])
                    save(path,[row])
                    save(J/"logs"/(label+"_extension.json"),hist)
                    src=row["trace"]
                    print("Joined",key,record["knots"],flush=True)
                    break
                except (AssertionError,*FAILURES) as exc:
                    traceback.print_exc()
                    record["rejected"]=type(exc).__name__+" "+str(exc)
                    save(J/"logs"/(label+"_extension.json"),hist)
            else:break
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("files",nargs="+")
    a.add_argument("--src",default="A2-021_infN_far")
    a.add_argument("--parent",default="A2-030_40N_up2_027_1_aim")
    a.add_argument("--tag",default="far")
    a.add_argument("--shorten",type=float,default=260.)
    run(a.parse_args())
