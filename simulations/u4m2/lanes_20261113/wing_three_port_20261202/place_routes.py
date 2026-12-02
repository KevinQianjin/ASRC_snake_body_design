"""Search gravity-preserving yaw and off-centre acquisition placements of verified motions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

import numpy as np
from scipy.stats import qmc
from scipy.spatial.transform import Rotation

from port_study import Wing, NativeClearance, digest, gates, get_baseline, save
from active_motion import Rejected, Transitions
from aim_windows import optical
from aperture_motion import corners
from native_clearance import BODY_RADIUS_MM, REAR_RADIUS_MM, centerline_segments, for_rims
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM, yaw_matrix
from screen_ports import passes_bounds
from solve_routes import angles_of, encode_edge, recheck_reverse, register
from transfer_routes import entering_with_pose

FAILURES=(Rejected, RuntimeError, ValueError, np.linalg.LinAlgError)


def labels(p):
    return [p["entry"],*p["steering"]]


def transformed(rotations, points, offsets):
    return points @ rotations.transpose(0,2,1) + offsets[:,None,:]


def prepare(scene, paths):
    result={}
    for key,path in paths.items():
        edges=labels(path)
        if len(edges[0]["knots"])!=2 or edges[0]["knots"][0]["commands_mm"]!=edges[0]["knots"][-1]["commands_mm"]:
            continue
        knots=[e["knots"][-1] for e in edges]
        tip=knots[-1]
        base=np.array(path["root_frame"])
        root=np.array(tip["root_mm"])
        result[key]=dict(path=path,native=scene.records[path["capture_owner"]],base=base,
                         pos=np.array(tip["nodes_mm"][-1]),frame=np.array(tip["head_frame"]),
                         support=np.array(path.get("support_mm",root-1020.*base[:,0])),
                         nodes=[np.array(k["nodes_mm"]) for k in knots],
                         frames=[np.array(k["head_frame"]) for k in knots])
    return result


def samples(seed, power):
    broad=qmc.Sobol(4,scramble=True,seed=seed).random_base2(power)*2.-1.
    # Per-axis translated rows also retain geometry at exactly zero yaw.
    shifts=np.vstack((np.zeros((1,4)),np.eye(4),-np.eye(4)))
    return np.vstack((shifts*np.array([10.,4.,4.,4.]),broad*np.array([64.,11.,10.,13.])))


def placement(wing,gate,template,target,draws,counts,limit, *, rolled=False, exact_trials=0):
    p=template
    native=np.asarray(p["native"]["center_mm"]); center=np.asarray(target["center_mm"])
    a,b=np.asarray(p["native"]["normal"]),np.asarray(target["normal"])
    if abs(a[1]-b[1])>.8:
        return []
    heading=np.degrees(np.arctan2(b[2],b[0])-np.arctan2(a[2],a[0]))
    rotations=np.array([yaw_matrix(v) for v in draws[:,0]+heading])
    if rolled:
        # Roll about the native cap normal. Exact elastic states must later be
        # recalculated at the new gravity vector for every motion boundary.
        rotvec=np.radians(draws[:,4,None])*b
        rotations=Rotation.from_rotvec(rotvec).as_matrix()@rotations
    frames=rotations@p["frame"]
    heads=center+(rotations@(p["pos"]-native)) + np.einsum("nij,nj->ni",frames,draws[:,1:4])
    offsets=heads-(rotations@p["pos"])
    axes=rotations@p["base"][:,0]
    support=rotations@p["support"]+offsets
    use=np.flatnonzero((axes@gate.normal < -.01)&(support@gate.normal > gate.x+5.))
    counts["fixture_placements"]+=len(draws)
    # At every phase end, the center of a tube crossing a throat plane must lie in its usable bounds.
    for nodes in reversed(p["nodes"]):
        if not len(use): return []
        world=transformed(rotations[use],nodes,offsets[use])
        rear=np.stack((support[use],world[:,0]),axis=1)
        for rim in (gate,*gate.inner_rims):
            subset=passes_bounds(world,rim,BODY_RADIUS_MM)&passes_bounds(rear,rim,REAR_RADIUS_MM)
            use,world,rear=use[subset],world[subset],rear[subset]
    if not len(use): return []
    # Bound the projection of the entire exterior-to-entry feed on all native throat sections.
    entry_nodes=p["nodes"][0]
    axis=axes[use]@gate.basis
    final=transformed(rotations[use],entry_nodes,offsets[use])@gate.basis
    nearest=np.minimum(final[:,:,0].min(axis=1)-BODY_RADIUS_MM,
                       np.array([(corners(gate.probe,head,rot@p["frames"][0])@gate.normal).min()
                                 for head,rot in zip(transformed(rotations[use],entry_nodes[-1:],offsets[use])[:,0],rotations[use])]))
    travel=np.maximum(1.,(gate.x+30.-nearest)/(-axis[:,0]))
    win=np.ones(len(use),bool)
    for rim in (gate,*gate.inner_rims):
        # All three parallel rings of one gate use the same axes.
        crossings=(final[:,:,0]<=rim.x)&(final[:,:,0]-travel[:,None]*axis[:,0,None]>=rim.x)
        at=final[:,:,1:]+(rim.x-final[:,:,0])[:,:,None]*axis[:,None,1:]/axis[:,None,0:1]
        pad=BODY_RADIUS_MM+5.5
        inside=np.all((at>=rim.bounds[0]+pad)&(at<=rim.bounds[1]-pad),axis=2)
        win &= ~np.any(crossings & ~inside,axis=1)
    use=use[win]
    counts["phase_and_entry_rectangle"]+=len(use)
    if not len(use): return []
    visible,coils=optical(wing,gate.probe,target["owner"],heads[use],frames[use],counts)
    passed=[]
    ids=np.arange(len(visible))
    if exact_trials and len(ids)>exact_trials:
        # Spread the exact trials over the sampled orientation and target window.
        ids=np.linspace(0,len(visible)-1,exact_trials).astype(int)
    for index in ids:
        local,coil=visible[index],coils[index]
        i=use[local]
        if not gate.keeps_inboard(heads[i],frames[i]):continue
        rot,delta,axis=rotations[i],offsets[i],axes[i]
        checks=NativeClearance(gate,axis,support[i])
        try:
            endnodes=p["nodes"][0]@rot.T+delta
            enframe=rot@p["frames"][0]
            nearest=min((endnodes@gate.normal).min()-BODY_RADIUS_MM,(corners(gate.probe,endnodes[-1],enframe)@gate.normal).min())
            length=max(1.,(gate.x+30.-nearest)/(-axis@gate.normal))
            if for_rims(gate,centerline_segments(endnodes,-length*axis),BODY_RADIUS_MM)<5.:
                raise Rejected("entry_spatial_rim")
            gaps=[]
            for nodes,frame in reversed(list(zip(p["nodes"],p["frames"]))):
                margins=checks.static(wing,nodes@rot.T+delta,rot@frame)
                gaps.append(min(margins))
            checks.feed(wing,endnodes-length*axis,enframe,length*axis)
        except FAILURES as err:
            counts[str(err)]+=1
            continue
        passed.append(dict(source=p["path"]["target_id"],port=gate.label,angle_deg=float(draws[i,0]+heading),
                           shift_mm=delta.tolist(),coil_mm=coil.tolist(),min_boundary_mm=min(gaps),
                           target=target["id"], boundary_count=len(gaps),rotation=rot.tolist(),
                           gravity_change_deg=float(np.degrees(np.arccos(np.clip((rot@p["base"])[1]@p["base"][1],-1.,1.))))))
        if exact_trials and len(passed)>=limit:break
    counts["fully_screened_placements"]+=len(passed)
    return sorted(passed,key=lambda r:-r["min_boundary_mm"])[:limit]


def preload(model,angles,original_base,edge,a,b):
    """Reuse already reconstructed elastic states only under exactly the source gravity.

    The world placement can change. The command fraction must map unambiguously
    to the source dyadic subdivision. All CAD checks still use the new placement.
    Unmapped fractions use the ordinary fixed-winch solve.
    """
    if a==b:return
    knots=edge["knots"]; qa=np.asarray(knots[0]["commands_mm"]);qb=np.asarray(knots[-1]["commands_mm"])
    dq=qb-qa;ra=np.array(knots[0]["root_mm"]);dr=np.array(knots[-1]["root_mm"])-ra
    for k in knots[1:-1]:
        cmd=np.array(k["commands_mm"])
        if dr@dr>1e-8:
            u=(np.array(k["root_mm"])-ra)@dr/(dr@dr)
        elif dq@dq>1e-8:
            u=(cmd-qa)@dq/(dq@dq)
            if np.max(abs(cmd-(qa+u*dq)))>1e-7:continue
        else:continue
        dyadic=round(float(u)*512)/512.
        if abs(u-dyadic)>2e-8 or not 0.<dyadic<1.:continue
        sig=(a,b,round(dyadic,10)) if a<b else (b,a,round(1.-dyadic,10))
        if sig in model.samples:continue
        tangent=k["scaled_tangent"]
        if tangent is None:continue
        node=register(model,angles,np.array(k["z"]),cmd.reshape(3,4)/1000.,tangent)
        key,state=model.get(node,node,0.)
        np.testing.assert_allclose(state.nodes@original_base.T+k["root_mm"],k["nodes_mm"],atol=2e-6,rtol=0.)
        np.testing.assert_allclose(state.force,k["tensions_N"],atol=2e-6,rtol=0.)
        model.samples[sig]=state
        model.eigen[sig]=model.eigen[key]


def certify(wing,gate,source,target,offer,model):
    rot=yaw_matrix(offer["angle_deg"]); shift=np.array(offer["shift_mm"])
    base=rot@source["base"]; angles=angles_of(base)
    support=rot@source["support"]+shift
    checks=NativeClearance(gate,base[:,0],support)
    model.pose_clearance=checks.static;model.feed_clearance=checks.feed
    known={}
    def endpoint(k):
        key=(tuple(k["z"]),tuple(k["commands_mm"]))
        if key not in known:
            known[key]=register(model,angles,np.array(k["z"]),np.array(k["commands_mm"]).reshape(3,4)/1000,k["scaled_tangent"])
        return known[key],rot@k["root_mm"]+shift
    old=source["path"]
    a,root=endpoint(old["entry"]["knots"][-1])
    entry=entering_with_pose(wing,gate,checks,model,a,base,root)
    arcs=[]
    for e in old["steering"]:
        a,r0=endpoint(e["knots"][0]); b,r1=endpoint(e["knots"][-1])
        preload(model,angles,source["base"],e,a,b)
        edge=model.certify(wing,a,b,base,r0,r1,fine=True)
        recheck_reverse(wing,model,base,a,b,[(e["phase"],edge)])
        arcs.append(dict(phase=e["phase"],**encode_edge(edge,base)))
    route={**old,"target_id":target["id"],"area":target["area"],"capture_owner":target["owner"],
           "entry_label":gate.label,"source_anchor_id":old["target_id"],"root_frame":base.tolist(),
           "pose_angles_deg":angles,"support_mm":support.tolist(),"coil_mm":offer["coil_mm"],
           "entry":encode_edge(entry,base),"steering":arcs}
    timeline(wing,gate.probe,route,gate)
    return dict(study="three_port_gravity_preserving_placement",trace_sha256=digest(route),trace=route)


def run(a):
    wing=Wing(a.cad); ports=gates(wing,a.ports)
    for key,gate in ports.items():gate.label=key
    _,paths=get_baseline()
    sources=prepare(wing,paths)
    targets=[r for r in wing.records if r["id"] not in paths and (not a.only or r["id"] in a.only)]
    def distance(x,y):return np.linalg.norm(np.subtract(x["center_mm"],y["center_mm"]))
    def order(target):
        nearest=min(distance(target,s["native"]) for s in sources.values() if s["native"]["area"]==target["area"])
        return nearest
    a.out.mkdir(parents=True,exist_ok=True)
    for target in sorted(targets,key=order):
        identifier=target["id"]
        report=a.out/(identifier+".json")
        if report.exists():continue
        flags=Counter()
        draws=samples(target["owner"]+470,a.power)
        same=sorted(sources.values(),key=lambda s:distance(target,s["native"]))
        offers=[]
        for p in same[:a.templates]:
            for label,gate in ports.items():
                offers.extend(placement(wing,gate,p,target,draws,flags,2,exact_trials=a.exact_trials))
        offers.sort(key=lambda x:-x["min_boundary_mm"])
        save(a.out/(identifier+".offers.json"),dict(id=identifier,checks=flags,offers=offers))
        attempts=[];passed=False
        for o in offers[:a.attempts]:
            blank={k:[] for k in ("pitch","roll","z","rest","stiffness")};blank["com_mm"]=HEAD_COM_MM
            model=Transitions(blank)
            try:
                item=certify(wing,ports[o["port"]],sources[o["source"]],target,o,model)
            except FAILURES as err:
                attempts.append(dict(offer=o,status=str(err)))
            else:
                save(a.out/(identifier+".receipt.json.gz"),[item])
                attempts.append(dict(offer=o,status="whole_route"));passed=True
                break
        save(report,dict(id=identifier,checks=flags,offers=offers,attempts=attempts,route=passed))
        print(identifier,len(offers),"whole route" if passed else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","ports","out"):p.add_argument(name,type=Path)
    p.add_argument("--power",type=int,default=7)
    p.add_argument("--templates",type=int,default=18)
    p.add_argument("--attempts",type=int,default=8)
    p.add_argument("--exact-trials",type=int,default=18)
    p.add_argument("--only",nargs="+")
    run(p.parse_args())
