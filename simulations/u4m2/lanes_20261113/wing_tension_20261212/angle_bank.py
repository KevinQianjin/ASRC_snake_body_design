"""Search both downward-facing ports for angle-adjustable seed placements.
Only a full gravity solve and verified exterior round trip can award credit.
"""
import csv
from limits import J,PRE,OUT,np,read_gz,save
from underside import scene,transform,incidence
from windows import coarse
from sweep import offers
from native_clearance import centerline_segments,for_rims
from refined import refined_body
from restore import baseline
from assemble import table

def rank():
    w,gs,t=scene()
    paths=baseline()
    for v in read_gz(PRE/"receipts.json.gz"):
        p=v["trace"]
        if p["entry_label"]=="oval":paths[p["target_id"]]=p
    bank=list(offers(w,paths))
    names,bases,nodes,frames,Z,T=map(np.array,zip(*bank))
    np.savez_compressed(J/"upward/poses.npz",names=names,bases=bases,z=Z,tension=T)
    R=transform()
    views={q["id"]:q["poses"] for q in read_gz(J/"prev/inputs/optical-windows.json.gz")}
    rows=[]
    queue=[r["id"] for r in csv.DictReader((PRE/"open_targets.csv").open())]
    queue+=["A2-%03d"%i for i in range(3,28,3)]
    queue += sorted(set(t)-set(queue))
    prior=OUT/"angle_screen.csv"
    if prior.exists():
        rows=list(csv.DictReader(prior.open()))
    done={(d["id"],d["port"]) for d in rows}
    for key in queue:
        for port in ("rib-1","rib-2"):
            if (key,port) in done and (J/"upward"/(key+"_"+port+".json")).exists():continue
            g=gs[port]
            rs=(g,*g.inner_rims)
            pars=(np.ascontiguousarray(g.basis),np.array([r.x for r in rs]),np.stack([r.bounds for r in rs]),np.stack([r.center for r in rs]),True)
            pool=[]
            positive=0
            for j,v in enumerate(views[key]):
                for flip in (1,-1):
                    F=R@v["frame"]@np.diag([1,flip,flip])
                    h=R@v["head_mm"]
                    B=F@frames.transpose(0,2,1)
                    x=h-np.einsum("nij,nj->ni",B,nodes[:,-1])
                    gaps=coarse(nodes,B,x,*pars)
                    delta=np.linalg.norm(B[:,1]-bases[:,1],axis=1)
                    cost=29.*delta+1.5*np.maximum(0,8.-gaps)-.2*np.minimum(20.,gaps)+64.*np.maximum(.92-B[:,1,0],0.)
                    positive+=int((gaps>=5.).sum())
                    for m in np.argsort(cost)[:6]:
                        if gaps[m]<-85:continue
                        pool.append((cost[m],int(m),j,flip,B[m],x[m],gaps[m],delta[m]))
            ranked=[]
            for val,m,j,flip,b,x,gap,delta in sorted(pool,key=lambda e:e[0])[:36]:
                n=nodes[m]@b.T+x
                rim=min(for_rims(g,centerline_segments(n),31.5),for_rims(g,np.array([[x-1020*b[:,0],x]]),20.))
                body=refined_body(w,n)
                score=val+2.*max(0.,5.5-min(rim,body))
                ranked.append(dict(source=str(names[m]),index=m,window=j,flip=flip,score=score,tilt_deg=incidence(b[:,0]),gravity_change=delta,body_mm=body,rim_mm=rim))
            chosen=[]
            for p in sorted(ranked,key=lambda d:d["score"]):
                if any(a["index"]==p["index"] for a in chosen):continue
                chosen.append(p)
                if len(chosen)==5:break
            save(J/"upward"/(key+"_"+port+".json"),chosen)
            top=chosen[0] if chosen else {}
            rows.append(dict(id=key,port=port,shape_count=len(bank),orientations=2*len(views[key]),trials=2*len(views[key])*len(bank),coarse_crossing_shortlist=positive,tilt_deg=top.get("tilt_deg"),source=top.get("source"),body_mm=top.get("body_mm"),rim_mm=top.get("rim_mm"),proposal_count=len(chosen)))
            print(key,port,len(chosen),top.get("source"),top.get("tilt_deg"))
        if len(rows)%24==0:table(OUT/"angle_screen.csv",rows)
    assert len(rows)==336
    table(OUT/"angle_screen.csv",rows)
if __name__=="__main__":rank()
