"""Independently verify each candidate, allowing disjoint workers to share the receipt queue."""
import argparse
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import time

from port_study import Wing, gates, read_gz, save
from verify_route import verify
from independent_family import Families


@contextmanager
def claim(path):
    with path.open("a") as locked:
        try:fcntl.flock(locked,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:yield False
        else:
            try:yield True
            finally:fcntl.flock(locked,fcntl.LOCK_UN)


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    yes=a.work/"proofs";no=a.work/"verification-errors";locks=a.work/"verification-locks"
    for d in (yes,no,locks):d.mkdir(exist_ok=True)
    families=Families()
    deadline=time.monotonic()+a.seconds
    index={}
    while time.monotonic()<deadline:
        accepted={v["trace_sha256"]:v["id"] for f in [*a.work.glob("verified-*.json"),*yes.glob("*.json")]
                  for v in json.loads(f.read_text())}
        files=[f for f in sorted(a.work.glob("*/*.receipt.json.gz")) if (not a.folders or f.parent.name in a.folders)
               and f.parent.name not in a.exclude_folders]
        for f in files:
            st=f.stat();stamp=st.st_mtime_ns,st.st_size
            if f in index and index[f][0]==stamp:continue
            index[f]=(stamp,[(v["trace_sha256"],v["trace"]["target_id"],
                               sum(len(e["knots"]) for e in (v["trace"]["entry"],*v["trace"]["steering"])))
                              for v in read_gz(f)])
        waiting=[]
        for f in files:
            for h,id_,length in index[f][1]:
                if h in accepted or id_ in a.skip or (no/(h+".json")).exists():continue
                waiting.append((id_ in accepted.values(),length,f,id_,h))
        advanced=False
        for _,length,f,id_,h in sorted(waiting):
            with claim(locks/(h+".lock")) as owns:
                if not owns:continue
                if (yes/(h+".json")).exists() or (no/(h+".json")).exists():continue
                item=next(v for v in read_gz(f) if v["trace_sha256"]==h)
                print(id_,f.parent.name,"independent reconstruction started",flush=True)
                try:proof=verify(scene,ports,item,families)
                except (ValueError,AssertionError,RuntimeError,ArithmeticError) as err:
                    save(no/(h+".json"),dict(id=id_,sha256=h,failure_type=type(err).__name__,detail=str(err)[:2000]))
                    print(id_,"not verified",str(err)[:130],flush=True)
                else:
                    save(yes/(h+".json"),[proof]);print(id_,proof["port"],"verified",proof["recorded_knots"],flush=True)
                advanced=True
                break
        if not advanced:
            if not a.watch:break
            time.sleep(min(12.,max(0.,deadline-time.monotonic())))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","work"):p.add_argument(k,type=Path)
    p.add_argument("--watch",action="store_true");p.add_argument("--seconds",type=int,default=3600)
    p.add_argument("--skip",nargs="*",default=[])
    p.add_argument("--folders",nargs="*",default=[]);p.add_argument("--exclude-folders",nargs="*",default=[])
    run(p.parse_args())
