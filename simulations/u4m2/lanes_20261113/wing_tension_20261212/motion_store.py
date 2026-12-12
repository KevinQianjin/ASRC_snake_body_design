"""Store each common CAD motion edge once, then restore the original route hashes."""
import gzip
import hashlib
import json

def sha(x):
    b=json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return hashlib.sha256(b).hexdigest()

def pack(items):
    edges={}
    records=[]
    def index(edge):
        key=sha(edge)
        if key in edges:assert edges[key]==edge
        else:edges[key]=edge
        return key
    for q in items:
        p=q["trace"]
        assert sha(p)==q["trace_sha256"]
        reduced=dict(p,entry=index(p["entry"]),steering=[index(x) for x in p["steering"]])
        records.append(dict(q,trace=reduced))
    return dict(schema="ASRC-motion-edges-v1",edges=edges,records=records)

def load_records(file):
    with gzip.open(file,"rt") as f:data=json.load(f)
    # Older bench and parent receipts use fully expanded lists.
    if isinstance(data,list):return data
    assert data["schema"]=="ASRC-motion-edges-v1"
    edges=data["edges"]
    for key,e in edges.items():assert sha(e)==key
    result=[]
    for q in data["records"]:
        r=q["trace"]
        p=dict(r,entry=edges[r["entry"]],steering=[edges[h] for h in r["steering"]])
        assert sha(p)==q["trace_sha256"]
        result.append(dict(q,trace=p))
    return result

if __name__=="__main__":
    import sys
    for item in load_records(sys.argv[1]):
        print(item["trace"]["target_id"],item["trace_sha256"])
