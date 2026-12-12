"""Generate a network-free WebGL replay from the rotated CAD and audited traces."""
from limits import np,ROOT,PRE,OUT,J
from underside import read
from evidence import certified,rows
from build_replay import pack_stages
from publish_replay import array,ROPE_NAMES
import gzip,base64,json,re

FILE="ASRC-Underside-Inspection-2026-12-12.html"

def library():
    parent=next(PRE.glob("*.html")).read_bytes().split(b'<script type="module">',1)[1].split(b"</script>",1)[0].decode()
    def take(a,b):
        return parent[parent.index(a):parent.index(b)]
    js=take("function restoreStages","const portNames")+take("function bodyEnvelopeGeometry","function showSearch")+take("function headTrail","function localAt")
    return js

def build(bundle=None):
    w,ports,ts,views,events=certified(True,replay=True) if bundle is None else bundle
    from sorties import assemble
    combo=assemble(w,ports,views)
    for x in combo.values(): pack_stages(x)
    d=OUT/"upward"
    ledger=rows(d/"fasteners.csv")
    assert views and len(ledger)==168 and {e["id"] for e in ledger if e["status"]=="verified"}==set(views)
    rec={e["id"]:e for e in events}
    coverage=read(d/"coverage.json")
    holds=rows(d/"holds.csv")
    free={r["id"]:r for r in holds if "_unb0" in r["case"]}
    targets=[]
    for i,f in enumerate(ledger):
        key=f["id"]
        t=w.records[i]
        assert key==t["id"] and t["owner"]==i
        status=f["status"]
        if key in views:
            e=rec[key]
            note=f"{key} · Passed entry, imaging and return. Port {e['access'][-1]}, {e['tilt_from_vertical_deg']:.2f}° from vertical. Standoffs {e['standoff_min_mm']:.2f}–{e['standoff_max_mm']:.2f} mm."
        elif status=="candidate":
            note=f"{key} · Motion proposed. No verified round trip."
        elif status=="hold":
            note=f"{key} · Loaded imaging pose only. A complete approach and return remain unverified."
        else:
            reason=f["ranked_result"].replace("_"," ")
            note=f"{key} · Open. Ranked attempt — {reason}. Alternate approaches may exist."
        if key in free:
            h=free[key]
            note+=f" Independently fitted hold with both upper screens removed. M6 {float(h['M6_deg']):.2f}°, peak {float(h['peak_N']):.2f} N. This hold does not establish an entry path."
        elif key not in views:
            note+=" Unrestricted search outcome — "+f["free_result"].replace("_"," ")+"."
        targets.append(dict(id=key,center_mm=t["center_mm"],verification_points_mm=w.centers[5*i:5*i+5].tolist(),status=status,note=note))
    mesh=np.c_[w.tri.reshape(-1,3),np.repeat(w.mesh.face_normals,3,axis=0)]
    names=["fasteners.csv","stops.csv","bend_comparison.csv","continuous_tensions.csv"]
    files={name:(d/name).read_text() for name in names}
    data=dict(files=files,geometry=dict(vertex_data=array(mesh)),ports=read(J/"upward/ports.json"),ropes=ROPE_NAMES,
        sections=[dict(section_mm=[24,32],paths=combo)],targets=targets,summary=read(d/"continuous.json"),coverage=coverage,
        scope="The two circular ports face down. The 63 mm body and 24 × 32 × 66 mm probe enter from below. The exploration removes the upper tension and M6 angle screens. Earlier valid paths remain eligible. Every accepted route retains the 2.5 N floor, 5 mm swept clearance and full optical checks. High curvature or tension can exceed what the hardware can survive. Each run has a single entry, a fixed support, multiple stops where available and a single withdrawal. Times exclude setup or repositioning between runs. Display interpolation connects verified states. The source panels omit installed obstructions. This study gives no load rating, hardware release or measured thermal diagnosis.")
    raw=json.dumps(data,separators=(",",":"),allow_nan=False).encode()
    payload=base64.b64encode(gzip.compress(raw,compresslevel=6,mtime=0)).decode("ascii")
    html=(ROOT/"replay.html").read_text().replace("__PAYLOAD__",payload).replace("__LIBRARY__",library())
    assert not re.search(r"<(?:script|link|iframe|img)[^>]+(?:src|href)=",html,re.I)
    assert json.loads(gzip.decompress(base64.b64decode(html.split('type="application/octet-stream">')[1].split("</script>")[0])))==json.loads(raw)
    (d/FILE).write_text(html)
    print("Offline bytes",len(html.encode()),len(mesh)//3,"triangles",len(views),"verified targets")
if __name__=="__main__":build()
