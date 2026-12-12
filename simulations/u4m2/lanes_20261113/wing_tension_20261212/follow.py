"""Check if one support setting can serve the second run's last stop."""
from fixed import fit
from extend_up import endpoint
from train import initial,precise
from underside import scene,read
from limits import np,OUT,save

w,ports,t=scene()
previous="guard_A2-036_A2-039.json"
options=read(OUT/"upward"/previous)["options"]
for j in reversed(range(len(options))):
    p=endpoint(initial("A2-036_infN_short"),options[j][-1],"A2-039")
    with precise():
        q=fit(w,ports[p["entry_label"]],t,"A2-042",np.inf,trim=True,upward=p,clearance=True)
    q.update(parent=previous,parent_index=j)
    save(OUT/"upward"/f"again_A2-039_A2-042_{j}.json",q)
    print("Forward fit",j,len(q["options"]))
    if q["options"]:break
