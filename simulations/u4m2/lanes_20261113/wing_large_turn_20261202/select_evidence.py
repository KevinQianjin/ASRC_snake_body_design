"""Select one independently verified route per target and retain all checked alternatives."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from turn_bank import encode


def run(a):
    raw={}
    for f in a.receipts:
        for item in json.load(gzip.open(f)):
            path=item["trace"]
            digest=hashlib.sha256(json.dumps(path,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
            assert digest==item["trace_sha256"]
            raw[digest]=item
    proofs={r["trace_sha256"]:r for f in a.verifications for r in json.loads(f.read_text())}
    picks={}; ranked={}
    for digest,proof in proofs.items():
        candidate=raw[digest]
        p=candidate["trace"];name=p["target_id"]
        assert proof["id"]==name and proof["turn_deg"]>=90.
        # Select the lower active-phase insertion assistance for each already verified target.
        rank=(-p["feed_assist_mm"],min(proof["minimum_recorded_swept_gaps_mm"]),proof["turn_deg"])
        if name not in ranked or rank>ranked[name]:
            picks[name]=digest;ranked[name]=rank
    a.out.mkdir(exist_ok=True,parents=True)
    chosen=[picks[k] for k in sorted(picks)]
    encode(a.out/"selected-receipts.json.gz",[raw[d] for d in chosen])
    encode(a.out/"selected-checks.json",[proofs[d] for d in chosen])
    encode(a.out/"all-checked-alternatives.json",[dict(id=r["id"],trace_sha256=d,selected=d in chosen,
           study=raw[d]["study"],active_turn_deg=r["turn_deg"],active_feed_mm=r["active_feed_mm"]) for d,r in proofs.items()])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    p.add_argument("--receipts",nargs="+",type=Path,required=True)
    p.add_argument("--verifications",nargs="+",type=Path,required=True)
    run(p.parse_args())
