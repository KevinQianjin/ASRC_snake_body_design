"""Search small gravity-preserving fixture changes near a force-limited equilibrium."""
from limits import J,scene,limit
from withdraw import ceiling
from shift import trial,InspectionPlant,HEAD_COM_MM
import argparse

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("keys",nargs="+")
    p.add_argument("--power",type=int,default=11)
    p.add_argument("--take",type=int,default=2)
    p.add_argument("--tag",default="yaw")
    args=p.parse_args()
    w,g,t=scene()
    plant=InspectionPlant(HEAD_COM_MM)
    for key in args.keys:
        files=sorted((J/"leads").glob(key+"_*.npz"),key=lambda f:int(f.stem.split("_")[-1]),reverse=True)
        for f in files[:args.take]:
            with limit(ceiling(f.stem)):
                if trial(w,g,t,plant,f,args.tag,args.power,1,5.29):
                    break
