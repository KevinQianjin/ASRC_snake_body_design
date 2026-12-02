"""Screen exact holds on certified paths and assemble the chronological inspection ledger."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import heapq
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from expand_mission import EXTENSION, HERE, INITIAL
from inspection_checks import MIN_GAP_MM, frame_coverage
from tank_geometry import GROUP_NAMES, SOURCE_HASH, TankGeometry, subdivide

CLOSURE = HERE.parent / "tank_coverage_closure_20261129/results"
MOTION_PHASES = {"insertion", "withdrawal", "articulate", "articulate_return",
                 "articulate_with_feed", "articulate_with_feed_return", "feed_assist", "feed_assist_return"}
SETTLE_S = 1.5
CAPTURE_S = 10.


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def write(path, value):
    tmp = path.with_suffix(".part")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(value, f, separators=(",",":"), allow_nan=False)
    tmp.replace(path)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class FixtureCaps:
    """Five points on one intact exposed end face, tracked by owning STEP occurrence."""

    def __init__(self, tank, cache):
        with np.load(cache) as f:
            labels = json.loads(f["labels"].item())
        self.leaves = [i for i, row in enumerate(labels) if any("HL FN6-4 Assy" in a for a in row)]
        self.paths = [labels[i] for i in self.leaves]
        self.part_ids = tank.part_ids
        self.first_hit = tank.first_hit
        self.caps = []
        clouds, normals, source = [], [], []
        for i, leaf in enumerate(self.leaves):
            triangles = np.flatnonzero(tank.part_ids==leaf)
            xyz = tank.vertices[np.unique(tank.faces[triangles])]
            centre = xyz.mean(axis=0)
            _, basis = np.linalg.eigh((xyz-centre).T@(xyz-centre))
            axis, e1, e2 = basis.T
            direction = tank.mesh.face_normals[triangles]@axis
            for sign in (-1,1):
                caps = triangles[sign*direction>.985]
                if not len(caps):
                    continue
                centres = tank.mesh.triangles_center[caps]
                n = tank.mesh.face_normals[caps]
                planes = np.c_[np.round(n,5),np.round(np.einsum("ij,ij->i",centres,n),3)]
                _, assignment = np.unique(planes,axis=0,return_inverse=True)
                area = np.bincount(assignment,weights=tank.mesh.area_faces[caps])
                keep = assignment==int(area.argmax())
                ids = caps[keep]
                anchor = np.average(centres[keep],axis=0,weights=tank.mesh.area_faces[ids])
                pieces, outward, _, source_faces = subdivide(tank.mesh.triangles[ids],
                     tank.mesh.face_normals[ids], np.zeros(len(ids),dtype=int),ids,1.3)
                points = pieces.mean(axis=1)
                radius = float(np.sqrt(area.max()/np.pi))
                aims = anchor+radius*.55*np.array([np.zeros(3),e1,e2,-e1,-e2])
                if len(points)<5:
                    continue
                remaining = np.ones(len(points),bool)
                take = []
                for aim in aims:
                    score = np.sum((points-aim)**2,axis=1)
                    score[~remaining] = np.inf
                    idx = int(score.argmin())
                    take.append(idx)
                    remaining[idx] = False
                take = np.asarray(take)
                start = len(clouds)
                clouds.extend(points[take])
                normals.extend(outward[take])
                source.extend(source_faces[take])
                self.caps.append((i,range(start,start+5),anchor.tolist()))
        self.centers = np.array(clouds)
        self.normals = np.array(normals)
        self.sources = np.array(source,dtype=int)
        self.tile_index = cKDTree(self.centers)
        keys = {}
        for idx,(i, ids, _) in enumerate(self.caps):
            keys.setdefault(i,idx)
        self.reference_centres = {idx:self.caps[c][2] for idx,c in keys.items()}
        assert len(self.reference_centres) == len(self.leaves)

    def capture(self, head, rotation):
        _, good, _ = frame_coverage(self,head,rotation,require_target_part=True)
        votes = Counter(good//5)
        return sorted({self.caps[i][0] for i,n in votes.items() if n==5})


def exact_candidates(run, step):
    for index,row in enumerate(run["intervals"]):
        phase = row["phase"]
        if phase not in MOTION_PHASES or any(g is None or g<MIN_GAP_MM for g in row["gaps_mm"]):
            continue
        if row["tangent_start"] is None or row["tangent_start"]<=0:
            continue
        start, end = np.array(row["root_start_mm"]), np.array(row["root_end_mm"])
        if phase.startswith("articulate"):
            yield index,0.,start
            continue
        assert row["view_start"]==row["view_end"]
        n = max(1,int(np.ceil(np.linalg.norm(end-start)/step)))
        for f in np.arange(n+1)/n:
            yield index,float(f),start+(end-start)*f


def tested_hold(tank, fixture, run, index, fraction, root):
    interval = run["intervals"][index]
    view = interval["view_start"]
    shape = run["shapes"][view]
    frame = Rotation.from_matrix(shape["module_frames"][-1]).as_matrix()
    head = root+shape["nodes_mm"][-1]
    _, accepted, gap = frame_coverage(tank,head,frame,require_target_part=True)
    screws = fixture.capture(head,frame)
    return dict(interval=index,fraction=fraction,root_mm=list(map(float,root)),view=int(view),
                cells=accepted.tolist(),fixture=screws,coil_mm=gap,
                head_mm=head.tolist(),frame=frame.tolist())


def test_campaign(tank, fixture, result, name, step, cache):
    original=result/"replay.bin"
    supplement=CLOSURE/"supplemental_stops.csv" if result==INITIAL else None
    fingerprint=hashlib.sha256(original.read_bytes())
    if supplement is not None:
        fingerprint.update(supplement.read_bytes())
    path=cache/f"{name}-{fingerprint.hexdigest()[:16]}-{tank.tile_edge:g}-{step:g}.json.gz"
    run=read(original)
    if path.exists():
        return run,read(path)
    mandatory, optional = [],[]
    for index, segment in enumerate(run["intervals"]):
        if segment["phase"]=="heat_and_capture":
            hold=tested_hold(tank,fixture,run,index,0.,np.array(segment["root_start_mm"]))
            hold["existing"]=True
            mandatory.append(hold)
    if supplement is not None:
        with supplement.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                root = np.array([float(row[f"root_{a}_mm"]) for a in "xyz"])
                hold=tested_hold(tank,fixture,run,int(row["source_interval"]),float(row["fraction"]),root)
                hold["existing"]=False
                mandatory.append(hold)
    seen=set()
    checks=Counter()
    for i,f,root in exact_candidates(run,step):
        interval=run["intervals"][i]
        key=(interval["view_start"],*np.round(root,3))
        if key in seen:
            continue
        seen.add(key)
        checks[interval["phase"]]+=1
        v=tested_hold(tank,fixture,run,i,f,root)
        if v["cells"] or v["fixture"]:
            v["existing"]=False
            optional.append(v)
    data=dict(mandatory=mandatory,optional=optional,checked_stances=dict(checks))
    write(path,data)
    print(name,"checks",sum(checks.values()),"sites with usable pixels or caps",len(optional),flush=True)
    return run,data


def select_holds(candidates, selected, area, fixture_count):
    claimed = np.zeros(len(area),bool)
    screws = np.zeros(fixture_count,bool)
    for _,h in selected:
        claimed[np.asarray(h["cells"],dtype=int)]=True
        screws[np.asarray(h["fixture"],dtype=int)]=True
    cache=[(np.asarray(h["cells"],dtype=int),np.asarray(h["fixture"],dtype=int)) for _,h in candidates]

    def value(i):
        cells, targets = cache[i]
        return float(area[cells[~claimed[cells]]].sum()+800.*(~screws[targets]).sum())

    heap = [(-value(i),i) for i in range(len(cache))]
    heapq.heapify(heap)
    saved=[]
    while heap:
        _, i=heapq.heappop(heap)
        gain=value(i)
        if gain<1e-7:
            continue
        if heap and gain+1e-8 < -heap[0][0]:
            heapq.heappush(heap,(-gain,i))
            continue
        cells, targets = cache[i]
        claimed[cells]=True
        screws[targets]=True
        saved.append(candidates[i])
    return saved


def compose(tank, fixture, runs, selected):
    first=np.full(len(tank.centers),-1,dtype=int)
    mockup=np.full(len(fixture.leaves),-1,dtype=int)
    segments, states, captures, passes=[],[],[],[]
    t=0.

    def segment(phase, dt, a, b, x, y, source, stage_pass, shot=-1):
        nonlocal t
        movable = a!=b or x!=y
        segments.append(dict(phase=phase,start_s=t,end_s=t+dt,view_start=a,view_end=b,
                             root_start_mm=x,root_end_mm=y,gaps_mm=source["gaps_mm"],
                             tangent_start=source["tangent_start"],
                             tangent_end=source["tangent_end"] if movable else source["tangent_start"],
                             port=source["port"],pass_id=stage_pass,scan=shot))
        t+=dt

    def expose(hold, source, stage_id, campaign, view, extra):
        i=len(captures)
        cells=np.asarray(hold["cells"],dtype=int)
        fresh=cells[first[cells]<0]
        first[fresh]=i
        side=np.asarray(hold["fixture"],dtype=int)
        mockup[side[mockup[side]<0]]=i
        captures.append(dict(frame=i,complete_s=t,pass_id=stage_id,port=source["port"],
                             head_mm=hold["head_mm"],root_mm=hold["root_mm"],frame_matrix=hold["frame"],
                             view=view,coil_mm=hold["coil_mm"],fixture=hold["fixture"],
                             credit_m2=float(tank.areas[fresh].sum()/1e6),
                             useful_m2=float(tank.areas[cells].sum()/1e6),cell_ids=cells.tolist(),
                             campaign=campaign,added_hold=extra))

    groups=defaultdict(list)
    for c,h in selected:
        groups[c,h["interval"]].append(h)
    for c,(name,run) in enumerate(runs):
        state_offset, pass_offset=len(states),len(passes)
        states.extend(run["shapes"])
        for record in run["passes"]:
            passes.append(dict(**{**record,"pass_id":record["pass_id"]+pass_offset},campaign=name))
        for index,row in enumerate(run["intervals"]):
            a,b=row["view_start"]+state_offset,row["view_end"]+state_offset
            x,y=row["root_start_mm"],row["root_end_mm"]
            dt=row["end_s"]-row["start_s"]
            chosen=sorted(groups[c,index],key=lambda v:v["fraction"])
            pid=pass_offset+row["pass_id"]
            phase=row["phase"]
            if c and index==0:
                segment("exterior_reset",0.,a,a,x,x,{**row,"gaps_mm":[None]*3},pid)
            if phase=="heat_and_capture":
                assert len(chosen)==1 and chosen[0]["existing"]
                segment(phase,dt,a,b,x,y,row,pid,len(captures))
                expose(chosen[0],row,pid,name,a,False)
                continue
            last, prior_x=0.,x
            for h in chosen:
                fraction,point=h["fraction"],h["root_mm"]
                assert 0.<=fraction<=1. and (a==b or fraction==0.)
                if fraction>last:
                    segment(phase,dt*(fraction-last),a,a,prior_x,point,row,pid)
                segment("settle",SETTLE_S,a,a,point,point,row,pid,len(captures))
                segment("heat_and_capture",CAPTURE_S,a,a,point,point,row,pid,len(captures))
                expose(h,row,pid,name,a,True)
                last,prior_x=fraction,point
            if last<1. or not chosen:
                segment(phase,dt*(1.-last),a,b,prior_x,y,row,pid)
    assert len(captures)>0 and captures[-1]["complete_s"]<=t
    np.testing.assert_allclose(sum(x["credit_m2"] for x in captures),tank.areas[first>=0].sum()/1e6)
    return dict(shapes=states,passes=passes,frames=captures,intervals=segments,
                ports_mm=runs[0][1]["ports_mm"],rope_names=runs[0][1]["rope_names"],duration_s=t),first,mockup


def consume(args):
    args.output.mkdir(parents=True,exist_ok=False)
    args.cache.mkdir(parents=True,exist_ok=True)
    tank=TankGeometry(args.tank,args.grid)
    fixture=FixtureCaps(tank,args.tank)
    sources=[("Reference A/B campaign",INITIAL),("A/B expansion",EXTENSION)]
    for i,path in enumerate(args.expansion,1):
        sources.append((f"Additional active campaign {i}",path))
    runs,keep,candidates,counts=[],[],[],[]
    for i,(name,path) in enumerate(sources):
        run,tests=test_campaign(tank,fixture,path,"campaign-"+str(i),args.step,args.cache)
        runs.append((name,run))
        keep.extend((i,h) for h in tests["mandatory"])
        candidates.extend((i,h) for h in tests["optional"])
        counts.append(tests["checked_stances"])
    base=np.zeros(len(tank.areas),bool)
    for i,h in keep:
        if i<2:
            base[np.asarray(h["cells"],dtype=int)]=True
    additions=select_holds(candidates,keep,tank.areas,len(fixture.leaves))
    run, first, mockup = compose(tank,fixture,runs,keep+additions)
    checked=first>=0
    total=float(tank.areas.sum()/1e6)
    done=float(tank.areas[checked].sum()/1e6)
    by_surface=[]
    for i,name in enumerate(GROUP_NAMES):
        selected=tank.kinds==i
        goal=float(tank.areas[selected].sum()/1e6)
        actual=float(tank.areas[selected&checked].sum()/1e6)
        by_surface.append(dict(surface=name,target_m2=goal,verified_geometry_m2=actual,
                               open_m2=goal-actual,percent=100*actual/goal))
    summary=dict(step_sha256=SOURCE_HASH,grid_mm=args.grid,target_area_m2=total,target_cell_count=len(first),
                 prior_active_area_m2=float(tank.areas[base].sum()/1e6),
                 verified_geometry_m2=done,verified_geometry_percent=100*done/total,open_m2=total-done,
                 surface_gate_percent=95.,surface_gate_passed=done>=.95*total,
                 registered_source_targets=0,source_target_total=168,
                 fixture_total=len(mockup),fixture_tested_caps=len(fixture.caps),
                 fixture_geometrically_observed=int((mockup>=0).sum()),
                 scheduled_passes=len(run["passes"]),scheduled_captures=len(run["frames"]),
                 active_capable_routes=[r[0] for r in runs],scheduled_additional_holds=len(additions),
                 model_checks=counts,estimated_elapsed_s=run["duration_s"],
                 per_surface=by_surface,cell_scan_mode="Area-weighted surface samples with target-owned camera and induction rays",
                 motion_mode="Assembled CAD, 500 g head, fixed-winch equilibria and bounded straight feed",
                 qualified_defect_detection=False)
    contacts=[]
    for i,(leaf,path) in enumerate(zip(fixture.leaves,fixture.paths,strict=True)):
        xyz=fixture.reference_centres[i]
        contacts.append(dict(fixture_id=f"F-{i+1:03}",step_leaf=leaf,assembly="/".join(path),xyz_mm=xyz,
                             credited_capture=int(mockup[i]),status="cap_geometry_passed" if mockup[i]>=0 else "open"))
    run["summary"]=summary
    run["fixture"]=contacts
    write(args.output/"mission.json.gz",run)
    np.savez_compressed(args.output/"coverage.npz", xyz_mm=tank.centers,first_capture=first,
                        area_m2=tank.areas/1e6,group=tank.kinds,first_fixture_capture=mockup,
                        source_face=tank.sources)
    write_csv(args.output/"surface_balance.csv",by_surface)
    write_csv(args.output/"fixture_ledger.csv",contacts)
    table=[]
    cumulative=0.
    for x in run["frames"]:
        cumulative+=x["credit_m2"]
        table.append(dict(capture=x["frame"],port=x["port"],pass_id=x["pass_id"],campaign=x["campaign"],
                          complete_s=x["complete_s"],head_x_mm=x["head_mm"][0],head_y_mm=x["head_mm"][1],
                          head_z_mm=x["head_mm"][2],coil_min_mm=x["coil_mm"][0],coil_max_mm=x["coil_mm"][1],
                          new_surface_m2=x["credit_m2"],cumulative_m2=cumulative,fixture_caps=len(x["fixture"])))
    write_csv(args.output/"capture_sequence.csv",table)
    (args.output/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k!="per_surface"},indent=2),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tank",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("cache",type=Path)
    p.add_argument("--expansion",type=Path,nargs="*",default=[])
    p.add_argument("--step",type=float,default=6.)
    p.add_argument("--grid",type=float,default=5.)
    consume(p.parse_args())
