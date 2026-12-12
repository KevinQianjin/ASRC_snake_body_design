"""Check the shared entry, every new edge in both directions and the capture stops."""
from train import initial,shortened,precise
from limits import J,np,save,read_gz,digest
from underside import read,scene
from validate_turn import ReferenceClearance,recheck
from prove_up import validation
from verify_route import verify
from independent_family import Families
import argparse,time

def relocate(w,gate,p,mm):
    if mm==0:return p
    q=shortened(p,mm)
    a=np.array(q["root_frame"])[:,0]
    s=np.array(q["support_mm"])
    assert s@gate.normal>gate.x+5
    # The replacement rear segment is a subset of the original for every
    # feed and steering interpolation. The reference rim check must also
    # preserve the required clearance at every retained sample. For the
    # second opening, also reproduce the old 42 mm numerical cap. The first
    # opening can cross the plane. Its 3D shaft is a strict subset even
    # when the conservative bound changes with the shortened support.
    guard=ReferenceClearance(gate,a,s)
    with precise() if gate.label=="rib-1" else validation(np.inf):
        for e in [q["entry"],*q["steering"]]:
            for k in e["knots"]:
                value=guard.rear_gap(w,np.asarray(k["root_mm"]))
                assert value>=5. and k["gaps_mm"][2]>=5.
                if gate.label=="rib-2":
                    assert k["gaps_mm"][2]==42. and value>=42.
    return q

class Prefix(Families):
    def __init__(self):
        super().__init__()
        self.edges={}
    def recheck(self,wing,gate,route):
        original=self.orig
        proof=self.proof
        assert digest(original)==proof["trace_sha256"]
        assert proof["id"]==original["target_id"] and proof["port"]==gate.label
        n=len(original["steering"])
        assert len(proof["checked_edges"])==1+n
        for key in ("entry","root_frame","support_mm","entry_label","geometry_scope","pose_angles_deg"):
            assert route[key]==self.parent[key]
        assert original["steering"]==route["steering"][:n]
        values=list(proof["checked_edges"])
        for edge in route["steering"][n:]:
            key=(self.parent_hash,digest(edge))
            if key not in self.edges:
                self.edges[key]=recheck(wing,gate,dict(route,entry=edge,steering=[]))[0]
            values.append(self.edges[key])
        assert len(values)==1+len(route["steering"])
        return values

def validate(w,ports,t,names,wait=0,replay=None):
    cache=Prefix()
    parent=None
    for name in names:
        path=J/"receipts"/(name+".json.gz")
        if replay is None:
            start=time.monotonic()
            while not path.exists() and time.monotonic()-start<wait:time.sleep(4)
            if not path.exists():raise FileNotFoundError(name)
            row=read_gz(path)[0]
        else:
            row=replay[name][0]
        assert row["case"]==name
        if (row["parent"],row["shorten_mm"])!=parent:
            parent=(row["parent"],row["shorten_mm"])
            if replay is None:
                cache.orig=initial(parent[0])
                cache.proof=read(J/"verified"/(parent[0]+".json"))
            else:
                cache.orig=replay[parent[0]][0]["trace"]
                cache.proof=replay[parent[0]][1]
            gate=ports[cache.orig["entry_label"]]
            cache.parent=relocate(w,gate,cache.orig,parent[1])
            cache.parent_hash=digest(cache.parent)
        print("Checking",name,"from",parent)
        free=bool(row.get('released_bend'))
        with precise(free):
            data=verify(w,ports,row,cache)
        assert min(data["minimum_recorded_swept_gaps_mm"])>=5.0
        assert data["force_min_N"]>=2.5 and np.isfinite(data["max_M6_deg"])
        assert free or data["max_M6_deg"]<=27.
        assert data["minimum_boundary_scaled_tangent"]>1e-7
        assert all(e["forward_knots"]==e["reverse_knots"] for e in data["checked_edges"])
        if replay is None:
            save(J/"verified"/(name+".json"),data)
        else:
            assert data=={k:v for k,v in replay[name][1].items() if k!="case"}
        print("Confirmed",name,data["recorded_knots"],data["force_max_N"],data["end_after_s"])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("names",nargs="+")
    p.add_argument("--wait",type=int,default=0)
    args=p.parse_args()
    validate(*scene(),args.names,args.wait)
