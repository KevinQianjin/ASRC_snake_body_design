"""Rigidly re-register the supplied panels with both round ports facing down.

World +Y remains up. Gate stores an orthonormal in-plane basis. A projection
of world vertical into a horizontal opening degenerates, so transport the
original planar basis instead of constructing it again from world vertical.
"""
from limits import J,np,save,OUT,PRE
from common import Wing,gates,O
from pathlib import Path
import json

RAW=J/"prev/inputs/native-rim-cad"
PORTS=O/"side_ports.json"
def read(p):
    return json.loads(Path(p).read_text())
def transform():
    ports=read(PORTS)
    up=-np.asarray(ports["rib-1"]["normal_world"],float)
    up/=np.linalg.norm(up)
    x=np.array([1.,0.,0.])
    R=np.stack([x,up,np.cross(x,up)])
    np.testing.assert_allclose(R@R.T,np.eye(3),atol=2e-14)
    np.testing.assert_allclose(np.linalg.det(R),1.,atol=2e-14)
    for g in ports.values():
        np.testing.assert_allclose(R@g["normal_world"],[0.,-1.,0.],atol=2e-14)
    return R
def rotate_gate(g,R):
    g.basis=R@g.basis
    g.normal=R@g.normal
    np.testing.assert_allclose(g.basis[:,0],g.normal,atol=1e-13)
    for inner in g.inner_rims: rotate_gate(inner,R)
def marker(d,R):
    q=dict(d)
    for k in ("normal_world","center_mm","outline_mm"):
        q[k]=(np.array(d[k])@R.T).tolist()
    if "world_lo_mm" in d:
        q["world_lo_mm"]=np.min(q["outline_mm"],axis=0).tolist()
        q["world_hi_mm"]=np.max(q["outline_mm"],axis=0).tolist()
    q["inner_rims"]=[marker(r,R) for r in d.get("inner_rims",())]
    return q
def prepare_frame():
    R=transform()
    root=J/"upward"
    root.mkdir(exist_ok=True)
    d=dict(np.load(RAW/"scene.npz"))
    for k in ("vertices","centers","normals"):
        a=d[k]
        d[k]=np.ascontiguousarray(a@R.T)
        np.testing.assert_allclose(d[k]@R,a,rtol=0.,atol=1e-10)
    np.savez(root/"scene.npz",**d)
    targets=read(RAW/"targets.json")
    for t in targets:
        for key in ("normal","center_mm","world_rotation","world_translation"):
            t[key]=(R@t[key]).tolist()
    save(root/"targets.json",targets)
    e=read(RAW/"source_evidence.json")
    e["datum"]="Both circular outward normals point down. World gravity is negative Y."
    e["aperture"]=marker(e["aperture"],R)
    save(root/"source_evidence.json",e)
    save(root/"ports.json",{k:marker(q,R) for k,q in read(PORTS).items()})
def scene():
    w=Wing(J/"upward")
    R=transform()
    e=w.evidence
    w.evidence=read(RAW/"source_evidence.json")
    try:
        gs=gates(w,PORTS)
    finally:
        w.evidence=e
    for k,g in gs.items():
        g.label=k
        rotate_gate(g,R)
        if k.startswith("rib"):
            for r in (g,*g.inner_rims):
                np.testing.assert_allclose(r.normal,[0,-1,0],atol=1e-7)
    return w,gs,{t["id"]:t for t in w.records}

def incidence(axis):
    return float(np.degrees(np.arccos(np.clip(axis[1],-1.,1.))))
if __name__=="__main__":
    prepare_frame()
    w,gs,ts=scene()
    R=transform()
    old=dict(np.load(RAW/"scene.npz"))
    np.testing.assert_array_equal(old["faces"],w.faces)
    np.testing.assert_array_equal(old["part_ids"],w.part_ids)
    np.testing.assert_array_equal(old["sources"],w.sources)
    info={}
    for k,g in gs.items():
        info[k]=dict(normal=g.normal.tolist(),center_mm=(g.basis@g.center).tolist(),
                     rims=[dict(local_x_mm=s.x,area_mm2=s.shape.area) for s in (g,*g.inner_rims)])
        print(k,info[k])
    from port_study import read_gz
    p=read_gz(PRE/"circular_candidate.json.gz")
    a=np.asarray(p["base"])[:,0]
    print("Earlier axis",a,"Re-registered",R@a,"off vertical",incidence(R@a))
    save(OUT/"orientation.json",dict(parent_to_underside=R.tolist(),ports=info,old_axis=a.tolist(),
        gravity_m_s2=[0.,-9.81,0.],mapped_axis=(R@a).tolist(),mapped_tilt_deg=incidence(R@a),
        source_faces=len(w.faces),targets=len(ts),owner_samples=len(w.centers),source_step=w.evidence["inspected_assembly_sha256"]))
    for i in ("A2-003","A2-030","A2-063","A1-034"):print(i,ts[i]["center_mm"],ts[i]["normal"])
