"""Try to continue both proven runs without changing their fixed supports."""
from fixed import fit
from train import initial,precise
from underside import scene
from limits import np,OUT,save

w,ports,t=scene()
for previous,target in [("A2-042_infN_low","A2-045"),("A2-036_infN_short","A2-039")]:
    p=initial(previous)
    with precise():
        q=fit(w,ports[p["entry_label"]],t,target,np.inf,trim=True,upward=p,clearance=True)
    q["parent"]=previous
    save(OUT/"upward"/f"guard_{previous[:6]}_{target}.json",q)
    print("Forward fit",target,len(q["options"]))
