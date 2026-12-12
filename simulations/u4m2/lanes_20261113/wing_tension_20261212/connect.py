"""Join the fitted neighbors of one anchor, with credit only after verification."""
import argparse
from types import SimpleNamespace
from limits import FREE_BEND, J, OUT
from train import plan
from confirm_train import validate
from underside import scene,read

def branches(anchor,tags):
    for tag in tags:
        files=[]
        ids=[]
        parent=anchor
        for _ in range(168):
            fits=[]
            for f in (OUT/"upward").glob(tag+"_*.json"):
                item=read(f)
                if item.get("parent")==parent and item["options"]:
                    assert item["M6_limit_deg"] is None and item["upper_N"] is None
                    fits.append((f.name,item["id"]))
            if not fits:break
            assert len(fits)==1
            parent,key=fits[0]
            files.append(parent)
            ids.append(key+"_infN_"+tag)
        if files:yield tag,files,ids

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--exclude",default="",help="Comma-separated targets assigned to another run, stop before them.")
    parser.add_argument("--advance",type=float,default=0.)
    parser.add_argument("action",choices=["plan","verify"])
    parser.add_argument("anchor")
    parser.add_argument("tags",nargs="+")
    args=parser.parse_args()
    assert FREE_BEND
    assert (J/"receipts"/(args.anchor+".json.gz")).exists()
    w,g,t=scene()
    names=[]
    for tag,files,ids in branches(args.anchor,args.tags):
        for i,name in enumerate(ids):
            if name[:6] in args.exclude.split(","):
                files,ids=files[:i],ids[:i]
                break
        if args.action=="plan":
            plan(w,g,t,SimpleNamespace(src=args.anchor,tag=tag,shorten=args.advance,preceding=None,files=files))
        for name in ids:
            if not (J/"receipts"/(name+".json.gz")).exists():
                print("No motion receipt",name)
                break
            names.append(name)
    if args.action=="verify":
        assert (J/"verified"/(args.anchor+".json")).exists()
        validate(w,g,t,[n for n in names if not (J/"verified"/(n+".json")).exists()])
