"""Render the verified return-facing pass and twelve synchronized forces to a standalone MP4."""

import argparse
from bisect import bisect_right
import gzip
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation, Slerp

from native_clearance import Gate, Wing
from aim_windows import Probe
from aperture_motion import corners
from publish_replay import timeline, ROPE_NAMES


def run(args):
    wing=Wing(args.cad);probe=Probe(24.,32.);gate=Gate(wing,probe)
    path=next(r["trace"] for r in json.load(gzip.open(args.receipts)) if r["trace"]["target_id"]==args.target)
    checked=timeline(wing,probe,path,gate);stages=checked["stages"]
    end=checked["duration_s"]; start_dir=np.array(stages[0]["a"]["head_frame"])[:,0]
    target=np.array(wing.records[path["capture_owner"]]["center_mm"])
    points=wing.centers[path["capture_owner"]*5:(path["capture_owner"]+1)*5]
    initial=np.array(path["entry"]["knots"][0]["nodes_mm"])
    final=np.array(path["steering"][-1]["knots"][-1]["nodes_mm"])
    width,height=1200,700
    panel=(24,106,836,616); cw,ch=panel[2]-panel[0],panel[3]-panel[1]
    u=np.array([-.95,0.,-.32]);u/=np.linalg.norm(u)
    v=np.array([.16,.89,-.48]);v-=u*(u@v);v/=np.linalg.norm(v)
    view=np.column_stack((u,v));depth=np.cross(u,v)
    extent=np.vstack((initial,final,points))@view
    low,high=extent.min(axis=0),extent.max(axis=0)
    scale=min((cw-68.)/(high[0]-low[0]),(ch-82.)/(high[1]-low[1]))
    middle=(low+high)*.5
    def screen(a):
        return (np.asarray(a)@view-middle)*[scale,-scale]+[cw/2,ch/2]
    def point(p):
        return tuple(np.round(p).astype(int))
    def line(draw, seq, fill, w=2):
        draw.line([point(a) for a in screen(seq)],fill=fill,width=w,joint="curve")
    def dot(draw, p, r, color):
        x,y=screen(p);draw.ellipse((x-r,y-r,x+r,y+r),fill=color)
    def font(size,bold=False):
        name="DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        return ImageFont.truetype(name,size)
    fonts={k:font(*v) for k,v in dict(title=(30,True),sub=(18,False),h=(19,True),body=(15,False),
                                           small=(13,False),value=(19,False)).items()}
    base=Image.new("RGB",(width,height),"#f3f6f5");dr=ImageDraw.Draw(base)
    ink="#173139";light="#516971";teal="#087b73";orange="#ae4e13"
    dr.text((26,19),f"{args.target}   |   Return-facing rivet inspection",font=fonts["title"],fill=ink)
    dr.text((28,64),"U4+M2   /   500 g head   /   Three source panels   /   Simulation at 3× speed",font=fonts["sub"],fill=light)
    bk=Image.new("RGB",(cw,ch),"#edf4f4");gd=ImageDraw.Draw(bk)
    tris=wing.tri
    proj=screen(tris);valid=(proj.max(axis=1)[:,0]>=0)&(proj.min(axis=1)[:,0]<=cw)&(proj.max(axis=1)[:,1]>=0)&(proj.min(axis=1)[:,1]<=ch)
    selected=np.flatnonzero(valid)
    order=selected[np.argsort(tris[selected].mean(axis=1)@depth)]
    for i in order:
        normal=wing.mesh.face_normals[i]
        tone=int(214+15*abs(normal@depth))
        gd.polygon([point(v) for v in proj[i]],fill=(tone-3,tone+4,tone+5))
    for rim in (gate,*gate.inner_rims):
        wire=np.column_stack((np.full(len(rim.shape.exterior.coords),rim.x),np.asarray(rim.shape.exterior.coords)))@rim.basis.T
        line(gd,wire,"#94acaf",1)
    for mark in wing.records[:80]:
        dot(gd,mark["center_mm"],1.8,"#839898")
    dr.rounded_rectangle((855,106,1175,654),radius=12,fill="white",outline="#ccdad8")
    dr.text((875,124),"Rope tensions",font=fonts["h"],fill=ink)
    dr.text((875,151),"12 channels  ·  0–30 N",font=fonts["small"],fill=light)
    dr.text((26,630),"Dark teal  ·  snake body      Blue  ·  probe      Orange  ·  target and heating rays",font=fonts["body"],fill=light)
    dr.text((26,659),"Geometry and commanded motion are simulated on the supplied wing panels.",font=fonts["small"],fill=light)
    stops=[s["end_s"] for s in stages]
    fps=20;length=int(np.ceil(end/3.*fps))+1
    command=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}",
             "-r",str(fps),"-i","-","-an","-c:v","libx264","-threads","1","-preset","veryfast","-crf","21",
             "-pix_fmt","yuv420p","-movflags","+faststart",str(args.out)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        for i in range(length):
            time=min(end,3*i/fps); s=stages[min(len(stages)-1,bisect_right(stops,time))]
            q=np.clip((time-s["start_s"])/(s["end_s"]-s["start_s"]),0.,1.);a,b=s["a"],s["b"]
            pts=(1-q)*np.array(a["nodes_mm"])+q*np.array(b["nodes_mm"])
            f=Slerp([0.,1.],Rotation.from_matrix(np.array([a["head_frame"],b["head_frame"]])))(q).as_matrix()
            loads=(1-q)*np.array(a["tensions_N"])+q*np.array(b["tensions_N"])
            image=base.copy();bg=bk.copy();d=ImageDraw.Draw(bg)
            line(d,np.vstack((path["support_mm"],pts[0])),"#6b8088",3)
            line(d,pts,"#195e61",8);line(d,pts,"#4fb2a7",3)
            for pt in pts[[1,9,17,25,33,41,49]]: dot(d,pt,4,"#145657")
            shell=corners(probe,pts[-1],f)
            for k in range(8):
                for bit in (1,2,4):
                    if k<(k^bit): line(d,shell[[k,k^bit]],"#1c5574",2)
            if s["phase"]=="Heating and imaging":
                for pt in points:line(d,[pts[-1]+12.*f[:,0],pt],"#d27728",2)
            dot(d,target,6,"#f4f6ef");dot(d,target,4,"#0c805b" if time>=checked["capture_s"] else "#c56319")
            image.paste(bg,(panel[0],panel[1]));d=ImageDraw.Draw(image)
            d.rounded_rectangle((36,119,298,211),radius=8,fill="white",outline="#b7ccca")
            text={"Steer and feed":"Active steering and feed","Insertion":"Straight insertion",
                  "Reverse steering and feed":"Reverse steering + feed"}.get(s["phase"],s["phase"])
            d.text((48,127),text,font=fonts["h"],fill=ink)
            turn=np.degrees(np.arccos(np.clip(f[:,0]@start_dir,-1.,1.)))
            d.text((48,158),f"{time:04.1f} / {end:.1f} s    ·    {turn:.1f}° turn",font=fonts["body"],fill=light)
            d.text((48,181),"Acquisition logged" if time>=checked["capture_s"] else "Acquisition pending",font=fonts["small"],fill=teal if time>=checked["capture_s"] else orange)
            for j,(name,value) in enumerate(zip(ROPE_NAMES,loads,strict=True)):
                y=190+j*35+(j//4)*8
                d.text((875,y),name,font=fonts["body"],fill=ink)
                d.rounded_rectangle((947,y+4,1095,y+13),radius=4,fill="#e6eeed")
                d.rounded_rectangle((947,y+4,947+148*value/30.,y+13),radius=4,fill=["#4f89ac","#be7647","#4b8e79"][j//4])
                d.text((1106,y-1),f"{value:5.2f}",font=fonts["body"],fill=ink)
            proc.stdin.write(image.tobytes())
    finally:
        proc.stdin.close()
    if proc.wait()!=0: raise RuntimeError("Video encoder exited before completion")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","receipts","out"):p.add_argument(k,type=Path)
    p.add_argument("--target",default="A1-065")
    run(p.parse_args())
