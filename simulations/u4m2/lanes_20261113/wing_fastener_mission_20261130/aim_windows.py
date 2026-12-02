"""Find owner-matched static and swept acquisition windows on the exact Drive wing."""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import time

from numba import njit
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.stats import qmc

from wing_scene import MARKS, Wing, encode
from assemble_ledger import read
from bench_scan import attitude
from inspection_checks import (CAD_DEFLECTION_MM, COIL_CLEAR_APERTURE_HALF_MM, EFFECTIVE_HALF_MM,
                               FOCUS_MM, INCIDENCE_DEG, MIN_GAP_MM, TANGENTS, guard_box_gap)
from rod_catalog import COIL_PLANE_MM, LENS_PLANE_MM

AXIAL_MM = COIL_PLANE_MM-LENS_PLANE_MM
COSINE = np.cos(np.radians(INCIDENCE_DEG))
STANDOFF_MM = (3.,28.)
GRID = np.array([(0.,y,z) for y in (-.5,0.,.5) for z in (-.5,0.,.5)])
FRONT = np.array([COIL_PLANE_MM,0.,0.])


@dataclass(frozen=True)
class Probe:
    height: float
    width: float

    @property
    def span(self):
        return np.array([self.height,self.width])

    @property
    def effective(self):
        return EFFECTIVE_HALF_MM*self.span/70.

    @property
    def aperture(self):
        return COIL_CLEAR_APERTURE_HALF_MM*self.span/70.


@njit(cache=True)
def separates(tri, axis, half):
    r = np.abs(axis)@half
    a,b,c = tri[0]@axis,tri[1]@axis,tri[2]@axis
    return min(a,b,c)>r+1e-9 or max(a,b,c)<-r-1e-9


@njit(cache=True)
def touches_box(triangles, half):
    basis = np.eye(3)
    for t in triangles:
        if (separates(t,basis[0],half) or separates(t,basis[1],half) or separates(t,basis[2],half)):
            continue
        if separates(t,np.cross(t[1]-t[0],t[2]-t[0]),half):
            continue
        outside = False
        for j in range(3):
            edge = t[(j+1)%3]-t[j]
            for axis in basis:
                if separates(t,np.cross(edge,axis),half):
                    outside = True
                    break
            if outside:
                break
        if not outside:
            return True
    return False


def local_triangles(wing, probe, head, frame, delta, reserve):
    travel = delta@frame
    mid = head + .5*(COIL_PLANE_MM*frame[:,0]+delta)
    half = .5*(np.r_[COIL_PLANE_MM,probe.span]+abs(travel))+CAD_DEFLECTION_MM
    world = abs(frame)@(half+reserve)
    overlap = np.all((wing.low_tri <= mid+world)&(wing.high_tri >= mid-world),axis=1)
    return np.ascontiguousarray((wing.tri[overlap]-mid)@frame),half


def box_clear(wing, probe, head, frame, delta, reserve=MIN_GAP_MM):
    """Check the inflated OBB containing a constant-frame probe sweep."""
    triangles,half = local_triangles(wing,probe,head,frame,delta,reserve)
    return not touches_box(triangles,half+reserve)


def box_margin(wing, probe, head, frame, delta, maximum=20.):
    low,high = MIN_GAP_MM,maximum
    triangles,half = local_triangles(wing,probe,head,frame,delta,high)
    if touches_box(triangles,half+low):
        return None
    for _ in range(7):
        trial = (low+high)/2
        if touches_box(triangles,half+trial):
            high = trial
        else:
            low = trial
    return low


def propose(record, probe, samples):
    normal = np.asarray(record["normal"])
    normal /= np.linalg.norm(normal)
    side = attitude(-normal,0.)[:,1:]
    polar,az,roll,depth,L,M = samples.T
    tilt = np.arccos(1.-polar*(1.-COSINE))
    tangent = np.column_stack((np.cos(2*np.pi*az),np.sin(2*np.pi*az)))@side.T
    view = -np.cos(tilt[:,None])*normal-np.sin(tilt[:,None])*tangent
    y = side[:,0]-(view@side[:,0])[:,None]*view
    y /= np.linalg.norm(y,axis=1)[:,None]
    y = np.cos(2*np.pi*roll[:,None])*y+np.sin(2*np.pi*roll[:,None])*np.cross(view,y)
    aimed = np.stack((view,y,np.cross(view,y)),axis=2)
    lo = max(FOCUS_MM[0],AXIAL_MM+STANDOFF_MM[0])
    hi = min(FOCUS_MM[1],AXIAL_MM+STANDOFF_MM[1])
    local = np.column_stack((lo+(hi-lo)*depth,2*probe.effective[0]*(L-.5),2*probe.effective[1]*(M-.5)))
    radius = np.linalg.norm(local,axis=1)
    direction = local/radius[:,None]
    cross = np.cross(direction,[1.,0.,0.])
    skew = np.cross(cross[:,None,:],np.eye(3)[None]).transpose(0,2,1)
    frame = aimed@(np.eye(3)+skew+(skew@skew)/(1.+direction[:,0,None,None]))
    lens = np.asarray(record["center_mm"])-radius[:,None]*view
    return lens-LENS_PLANE_MM*frame[:,:,0],frame


def optical(wing, probe, owner, heads, frames, flags):
    slots = slice(5*owner,5*owner+5)
    p,n = wing.centers[slots],wing.normals[slots]
    axis = frames[:,:,0]
    lens = heads+LENS_PLANE_MM*axis
    vector = p[None]-lens[:,None]
    local = vector@frames
    depth,offset = local[:,:,0],abs(local[:,:,1:])
    q = depth-AXIAL_MM
    angle = -np.einsum("npi,pi->np",vector,n)/np.linalg.norm(vector,axis=2)
    eligible = ((depth>=FOCUS_MM[0])&(depth<=FOCUS_MM[1])&(q>=STANDOFF_MM[0])&(q<=STANDOFF_MM[1])&
                (angle>=COSINE)&(offset<=probe.effective).all(axis=2)&
                (offset*AXIAL_MM<=depth[:,:,None]*probe.aperture).all(axis=2)&
                (offset[:,:,::-1]<=depth[:,:,None]*TANGENTS).all(axis=2)).all(axis=1)
    ids = np.flatnonzero(eligible)
    flags["all_five_in_window"] += len(ids)
    if not len(ids):
        return ids,np.empty((0,2))
    coil = (GRID*np.r_[0.,probe.span]+FRONT) @ frames[ids].transpose(0,2,1) + heads[ids,None]
    starts = coil.reshape(-1,3)
    distance,_ = wing.first_hit(starts,starts+70.*np.repeat(axis[ids],9,axis=0))
    ranges = distance.reshape(-1,9)
    bounds = np.c_[ranges.min(axis=1),ranges.max(axis=1)]
    use = (bounds[:,0]>=STANDOFF_MM[0])&(bounds[:,1]<=STANDOFF_MM[1])
    ids,bounds = ids[use],bounds[use]
    flags["guarded_coil_passes"] += len(ids)
    if not len(ids):
        return ids,bounds
    stated = np.tile(p,(len(ids),1))
    seen = np.repeat(lens[ids],5,axis=0)
    lit = (p[None]-q[ids,:,None]*axis[ids,None]).reshape(-1,3)
    target = np.vstack((stated,stated))
    origin = np.vstack((seen,lit))
    d,tri = wing.first_hit(origin,target)
    actual = (tri>=0)&(wing.part_ids[np.maximum(tri,0)]==owner)
    good = (actual&(abs(d-np.linalg.norm(target-origin,axis=1))<=.85)).reshape(2,-1,5).all(axis=2).all(axis=0)
    flags["all_five_native_owner_passes"] += int(good.sum())
    return ids[good],bounds[good]


def stroke(wing, probe, h, f):
    shifts = 25.*np.vstack((f.T,-f[:,1:].T,-f[:,0]))
    for shift in shifts:
        gap = box_margin(wing,probe,h-shift,f,shift)
        if gap is not None:
            return dict(start_mm=(h-shift).tolist(),lower_gap_mm=gap,approach_mm=25.)
    return None


def append_pose(result, h, f, coil, approach, evidence):
    result.append(dict(head_mm=h.tolist(),frame=f.tolist(),coil_mm=coil.tolist(),
                       approach=approach, origin=evidence))


def novel(accepted, h, f):
    return all(np.linalg.norm(h-r["head_mm"])>5. or
               np.trace(f.T@np.asarray(r["frame"]))<1.+2.*np.cos(np.radians(9.))
               for r in accepted)


def prior_holds(folder, records):
    by_id = {r["id"]:r for area in range(1,4) for r in read(folder/f"area-{area}.json.gz")}
    return [by_id[r["id"]] for r in records]


def search(wing, probe, i, prior, power, nposes):
    source = wing.records[i]
    flags, results = Counter(), []
    if prior["local_status"]=="passed":
        transform,offset = np.asarray(source["world_rotation"]),np.asarray(source["world_translation"])
        h,f,s = (transform@prior["head_mm"]+offset, transform@prior["frame"], transform@prior["start_mm"]+offset)
        ids,gaps = optical(wing,probe,i,h[None],f[None],flags)
        if len(ids):
            span = s-h
            keep = box_margin(wing,probe,s,f,-span)
            if keep is None and probe==Probe(70.,70.):
                direct = guard_box_gap(wing,s,f,-span)
                if direct>=MIN_GAP_MM:
                    keep = direct
            if keep is not None:
                append_pose(results,h,f,gaps[0],dict(start_mm=s.tolist(),lower_gap_mm=keep,
                                                     approach_mm=float(np.linalg.norm(span))),"retraced_previous_hold")
    seed = 215000+int(217*probe.height+57*probe.width)+i
    span = power if not results else min(power,13)
    samples = qmc.Sobol(d=6,scramble=True,seed=seed).random_base2(span)
    # The first family deliberately covers every roll and uses a near-normal view.
    centered = qmc.Sobol(d=6,scramble=True,seed=seed+11700).random_base2(9)
    centered[:,0] *= .12
    samples = np.vstack((centered,samples))
    for chunk in np.array_split(samples,max(1,len(samples)//4096)):
        if len(results)>=nposes:
            break
        h,f = propose(source,probe,chunk)
        flags["tested_pose_parameters"] += len(h)
        ids,gaps = optical(wing,probe,i,h,f,flags)
        order = np.argsort(abs(gaps.mean(axis=1)-15.5)+.22*np.diff(gaps,axis=1).ravel())
        for j in order:
            index = ids[j]
            head,frame = h[index],f[index]
            if not novel(results,head,frame):
                continue
            if not box_clear(wing,probe,head,frame,np.zeros(3)):
                flags["nominal_body_guard_open"] += 1
                continue
            flags["static_guard_passes"] += 1
            move = stroke(wing,probe,head,frame)
            append_pose(results,head,frame,gaps[j],move,"new_targeted_six_parameter_pose")
            if len(results)>=nposes:
                break
    results.sort(key=lambda p:(p["approach"] is None,-(p["approach"] or {}).get("lower_gap_mm",0.)))
    return dict(id=source["id"],owner=i,area=source["area"],poses=results,checks=dict(flags),
                local_clear_stroke=any(p["approach"] is not None for p in results))


def run(args):
    started = time.monotonic()
    wing = Wing(args.cad)
    probe = Probe(*args.section)
    reference = prior_holds(args.prior,wing.records)
    args.out.mkdir(parents=True,exist_ok=False)
    published = []
    order = sorted(range(len(reference)),key=lambda i:(wing.records[i]["area"]!=2,i))
    if args.only:
        order = [i for i in order if wing.records[i]["id"] in args.only]
    for index in order:
        power = max(args.power,18) if wing.records[index]["id"] in args.dense else args.power
        row = search(wing,probe,index,reference[index],power,args.poses)
        published.append(row)
        if len(published)%8==0:
            encode(args.out/"target_poses.json.gz",published)
            print(f"{len(published)}/168 targets, {sum(r['local_clear_stroke'] for r in published)} local strokes",flush=True)
    published.sort(key=lambda row:row["owner"])
    assert len(published)==len(order)
    encode(args.out/"target_poses.json.gz",published)
    metrics = [dict(area=a,targets=n,tested=sum(r["area"]==a for r in published),static_holds=sum(bool(r["poses"]) for r in published if r["area"]==a),
                    local_sweeps=sum(r["local_clear_stroke"] for r in published if r["area"]==a))
               for a,n in enumerate(MARKS,1)]
    counters = Counter()
    for r in published:
        counters.update(r["checks"])
    result = dict(probe_section_mm=probe.span.tolist(),areas=metrics,pose_candidates=sum(len(r["poses"]) for r in published),
                  counts=dict(counters),elapsed_s=time.monotonic()-started,retained_poses_per_target=args.poses,
                  nominal_head=probe==Probe(70.,70.),coverage_scope="Intact placed source panels and local swept head")
    encode(args.out/"summary.json",result)
    print(json.dumps(result),flush=True)


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","prior","out"):
        ap.add_argument(name,type=Path)
    ap.add_argument("--section",nargs=2,type=float,default=(70.,70.))
    ap.add_argument("--power",type=int,default=15)
    ap.add_argument("--poses",type=int,default=14)
    ap.add_argument("--only",nargs="*")
    ap.add_argument("--dense",nargs="*",default=[])
    run(ap.parse_args())
