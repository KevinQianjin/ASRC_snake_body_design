"""Plot time-resolved whole-robot steering and all twelve rope tensions for one acquisition."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MultipleLocator

from native_clearance import Wing, Gate
from aim_windows import Probe
from publish_replay import ROPE_NAMES, timeline


def run(a):
    wing=Wing(a.cad)
    receipt=next(r["trace"] for r in json.load(gzip.open(a.receipts)) if r["trace"]["target_id"]==a.target)
    gate=Gate(wing,Probe(24.,32.))
    curve=timeline(wing,gate.probe,receipt,gate)
    entry=receipt["entry"]["knots"]
    active=[k for e in receipt["steering"] for k in e["knots"]]
    target=wing.records[receipt["capture_owner"]]
    color="#16445b"; teal="#008777"; orange="#bd500a"
    fig=plt.figure(figsize=(12,8.2),facecolor="#ffffff",layout="constrained")
    gs=fig.add_gridspec(3,2,height_ratios=[.64,2.15,1.55])
    title=fig.add_subplot(gs[0,:]);title.axis("off")
    title.text(0,.83,f'{a.target}  |  Turning back to inspect the inner face',fontsize=20,fontweight="bold",color=color)
    title.text(0,.42,f'U4+M2  ·  500 g payload  ·  {curve["pose_turn_deg"]:.1f}° change in head direction from parking to capture',fontsize=12,color=color)
    title.text(0,.01,"Capture pose in teal    ·    Earlier poses in gray    ·    Dashed head path    ·    Starred target rivet",fontsize=10,color="#526974")
    final=np.array(active[-1]["nodes_mm"])
    for chart, dim, view in ((gs[1,0],2,"Plan view"),(gs[1,1],1,"Side view")):
        ax=fig.add_subplot(chart)
        def proj(v):
            v=np.asarray(v)
            return gate.x-v[...,0],v[...,dim]
        y= "World Z" if dim==2 else "World Y"
        for rim in gate.inner_rims:
            ax.axvline(gate.x-rim.x,linewidth=.8,color="#879a9a",alpha=.8)
        ax.axvline(0,linewidth=1,color="#829294",linestyle=":")
        sample_ids=np.unique(np.linspace(0,len(active)-1,5).astype(int))
        for j,i in enumerate(sample_ids):
            nodes=np.array(active[i]["nodes_mm"])
            x, yy=proj(nodes)
            ax.plot(x,yy,lw=3 if i==sample_ids[-1] else 1.2,
                    color=teal if i==sample_ids[-1] else "#88a2b1",alpha=1. if i==sample_ids[-1] else .7,zorder=2)
        ax.plot(*proj(np.array([k["nodes_mm"][-1] for k in active])),color=orange,ls="--",lw=1.,label="Head travel")
        ax.scatter(*proj(final[[1,9,17,25,33,41,49]]),s=15,color=teal,zorder=3)
        h=final[-1]; f=np.array(active[-1]["head_frame"])
        coil=h+66.*f[:,0]
        ax.plot(*proj(np.vstack((h,coil))),color=color,lw=4.,zorder=3,label="Probe at capture")
        ax.plot(*proj(np.vstack((coil,target["center_mm"]))),color=orange,lw=2.)
        ax.scatter(*proj(target["center_mm"]),marker="*",s=115,color=orange,zorder=4,label="Target rivet")
        ax.set_title(view,loc="left",fontweight="bold",color=color)
        ax.set_xlabel("Distance inward from outer rim (mm)");ax.set_ylabel(y+" (mm)")
        ax.set_aspect("equal",adjustable="datalim");ax.grid(color="#dae3e3",lw=.65);ax.set_axisbelow(True)
        for spine in ax.spines.values(): spine.set_color("#c0cfcf")
    ax=fig.add_subplot(gs[2,:])
    stages=curve["stages"]
    time=[s["start_s"] for s in stages]+[stages[-1]["end_s"]]
    loads=np.array([s["a"]["tensions_N"] for s in stages]+[stages[-1]["b"]["tensions_N"]])
    bands={"A":"#287aa6","B":"#c65e2c","C":"#087866"}
    styles=("-","--","-.",":")
    for i,name in enumerate(ROPE_NAMES):
        ax.plot(time,loads[:,i],lw=1.4,color=bands[name[0]],ls=styles[i%4],label=name)
    heating=next(s for s in stages if s["phase"]=="Heating and imaging")
    ax.axvspan(heating["start_s"],heating["end_s"],color="#d4ebe1",alpha=.65,zorder=-2)
    ax.text((heating["start_s"]+heating["end_s"])/2,30.4,"Acquisition",ha="center",va="center",fontsize=9,color="#08694d",
            bbox=dict(facecolor="white",edgecolor="none",pad=1.0))
    ax.axhline(30,color="#536568",lw=.8,ls=":");ax.axhline(2.5,color="#536568",lw=.8,ls=":")
    ax.set_ylim(0,32);ax.set_xlim(0,time[-1]);ax.set_xlabel("Round-trip simulation time (s)");ax.set_ylabel("Rope tension (N)")
    ax.set_title("Twelve winch channels during entry, active turning, imaging and withdrawal",loc="left",fontweight="bold",color=color)
    ax.grid(axis="y",color="#d8e2df",lw=.6);ax.yaxis.set_major_locator(MultipleLocator(5))
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.23),ncols=6,fontsize=8,frameon=False)
    for spine in ax.spines.values(): spine.set_color("#c0cfcf")
    fig.savefig(a.out,dpi=165,metadata={"Title":f"{a.target} large-turn route and rope tensions"})
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","receipts","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--target",default="A1-065")
    run(p.parse_args())
