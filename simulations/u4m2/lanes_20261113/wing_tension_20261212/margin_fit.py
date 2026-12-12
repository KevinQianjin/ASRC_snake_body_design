"""Give a static endpoint enough probe clearance for the adaptive motion reserve."""
from fixed import fit
from train import precise
from bend_extension import endpoint,start
from underside import scene,read
from limits import OUT,save,np,released
w,ports,t=scene()
folder=OUT/"upward"

def refine(anchor,tag,resume,goals):
    prev=anchor
    p=start(anchor)
    if resume:
        p["support_mm"]+=140.*p["root_frame"][:,0]
    for file in resume:
        row=read(folder/file)
        assert row["parent"]==prev
        p=endpoint(p,row["options"][-1][-1],row["id"])
        prev=file
    with precise():
        assert released()
        for target in goals:
            key=target["id"]
            file=folder/f"{tag}_{p['target_id']}_{key}_margin.json"
            if file.exists():
                q=read(file)
            else:
                if target.get("parent")==prev:
                    draft=target
                else:
                    draft=fit(w,ports[p["entry_label"]],t,key,np.inf,trim=True,upward=p)
                    save(file.with_name("seed_"+file.name),draft)
                if not draft["options"]:break
                init=draft["options"][-1][-1]
                q=fit(w,ports[p["entry_label"]],t,key,np.inf,trim=True,upward=p,refine_state=init)
                q.update(parent=prev,seed=init)
                save(file,q)
            print("Margin",key,len(q["options"]))
            if not q["options"]:break
            p=endpoint(p,q["options"][-1][-1],key)
            prev=file.name
def records(tag,nums):
    return [read(folder/f"{tag}_A2-{a:03d}_A2-{a+3:03d}_ordinary.json") for a in nums]
refine("A2-045_infN_unb0p2m1_free","margin",[],records("deep",[45,48]))
refine("A2-016_infN_rank0p1m1_aim","longer",["left_A2-016_A2-019_ordinary.json","left_A2-019_A2-022_ordinary.json"],records("left",[22,25]))
