"""Check evidence identities, 168 targets, timed tendon rows, offline bundle and outgoing English content."""
import argparse
import base64
import csv
from hashlib import sha256
import gzip
import io
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

import numpy as np

from port_study import digest, get_baseline, read_gz

HAN_RANGES=((0x3400,0x4DBF),(0x4E00,0x9FFF),(0xF900,0xFAFF),(0x20000,0x2FA1F),(0x30000,0x3347F))
HAN=re.compile("["+"".join(chr(a)+"-"+chr(b) for a,b in HAN_RANGES)+"]")
ESCAPES=re.compile(r"\\(?:u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|u\{[0-9a-fA-F]+\})")


def plain(source,text):
    if HAN.search(text):raise ValueError("Unexpected script in "+source)
    if ESCAPES.search(text):
        def decode(match):
            return chr(int(match[0][2:].strip("{}"),16))
        portion=ESCAPES.sub(decode,text)
        # JSON may store supplementary-plane characters as two escaped surrogates.
        portion=portion.encode("utf-16-le","surrogatepass").decode("utf-16-le","replace")
        if HAN.search(portion):raise ValueError("Unexpected escaped script in "+source)


def compressed_text(name,raw):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz,io.TextIOWrapper(gz,encoding="utf-8") as stream:
        tail=""
        while chunk:=stream.read(256*1024):
            plain(name,tail+chunk);tail=chunk[-32:]


def inspect(name,raw):
    plain(name,name);suffix=Path(name).suffix
    if suffix==".gz":compressed_text(name,raw);return
    if suffix==".zip":
        with ZipFile(io.BytesIO(raw)) as z:
            if z.testzip() is not None:raise ValueError("ZIP integrity failed")
            for member in z.namelist():
                if not member.isascii():raise ValueError("Non-ASCII archive path")
                inspect(name+"/"+member,z.read(member))
        return
    if suffix==".npz":
        with np.load(io.BytesIO(raw),allow_pickle=False) as pack:
            for key in pack:
                plain(name,key)
                if pack[key].dtype.kind in "SU":plain(name,str(pack[key].tolist()))
                else:assert np.isfinite(pack[key]).all(),(name,key)
        return
    text=raw.decode("utf-8");plain(name,text)
    if suffix==".html":
        match=re.search(r'<script id="payload"[^>]*>([A-Za-z0-9+/=]+)</script>',text)
        if match:compressed_text(name+"#payload",base64.b64decode(match[1],validate=True))


def links(f):
    for dest in re.findall(r'\]\(([^)]+)\)',f.read_text()):
        parts=urlsplit(dest)
        if parts.scheme or not parts.path:continue
        path=f.parent/unquote(parts.path)
        if not path.exists():raise ValueError(str(f)+" has an unresolved relative link: "+dest)


def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))


def check_shared_passes(out, receipts, prior):
    sources={digest(v):v for v in prior.values()}
    sources.update({p["trace_sha256"]:p["trace"] for p in receipts})
    ledger={p["id"]:p for p in json.loads((out/"connected_pairs.json").read_text())}
    views=read_gz(out/"connected_replays.json.gz")
    assert len(views)==len(ledger) and {v["summary"]["id"] for v in views}==set(ledger)
    for v in views:
        summary=v["summary"]
        number=summary["exposures"]
        assert ledger[summary["id"]]==summary and summary["external_setups"]==1 and number>=2
        assert len(summary["events"])==len({e["id"] for e in summary["events"]})==number
        ref=v["view"].get("source_replay")
        if ref:
            original=sources[ref["motion_sha256"]]
            assert original["target_id"]==summary["motion_target"] and original["capture_owner"]==ref["owner"]
            steps=[(a,b,e["gaps_mm"]) for e in (original["entry"],*original["steering"])
                   for a,b in zip(e["knots"],e["knots"][1:])]
            end=steps[-1][1]
            original_steps=steps+[(end,end,end["gaps_mm"])]*2+[(b,a,g) for a,b,g in reversed(steps)]
            intervals=ref["intervals"]
            labels=[iv[2] for iv in intervals]
            assert [j for _,_,_,j,hold in intervals if hold is None]==list(range(len(original_steps)))
            force=[];gap=[]
            for _,_,_,j,hold in intervals:
                first,last,margin=original_steps[j]
                force.append((first if hold is None else last)["tensions_N"])
                gap.append(margin if hold is None else ref["hold_margins_mm"][hold])
            values=np.asarray(force);gaps=np.asarray(gap)
        else:
            pack=v["view"]["packed_stages"]
            intervals=pack["intervals"]
            labels=[pack["phases"][iv[2]] for iv in intervals]
            values=np.asarray([pack["knots"][iv[3]]["tensions_N"] for iv in intervals])
            gaps=np.asarray([pack["margins"][iv[5]] for iv in intervals])
        assert len(intervals)==summary["timed_intervals"]
        assert labels.count("Withdrawal")==1 or "Withdrawal with steering" in labels and labels[-1]=="Exterior positioning"
        times=np.asarray([[iv[0],iv[1]] for iv in intervals])
        assert times[0,0]==0. and np.all(times[:,1]>=times[:,0])
        np.testing.assert_allclose(times[1:,0],times[:-1,1],atol=1e-8,rtol=0.)
        assert abs(times[-1,1]-summary["duration_s"])<1e-8
        indices=[i for i,label in enumerate(labels) if label=="Heating and imaging"]
        for i,event in zip(indices,summary["events"],strict=True):
            original=sources[event["trace_sha256"]]
            assert original["target_id"]==event["id"] and original["capture_owner"]==event["owner"]
            assert original["entry_label"]==summary["port"] and labels[i-1]=="Settling"
            if "nine_coil_distances_mm" in event:
                d=event["nine_coil_distances_mm"]
                assert len(d)==9 and 3.<=min(d)<=max(d)<=28. and event["camera_and_heating_first_owner_rays"]==10
                np.testing.assert_allclose([min(d),max(d)],event["coil_mm"],atol=1e-6,rtol=0.)
            np.testing.assert_allclose([times[i-1,1]-times[i-1,0],times[i,1]-times[i,0],*times[i]],
                                       [1.5,10.,event["exposure_start_s"],event["capture_s"]],atol=1e-8,rtol=0.)
        assert values.shape==(len(intervals),12) and np.isfinite(values).all()
        assert values.min()>=2.5 and values.max()<=30. and gaps.min()>=5.
        np.testing.assert_allclose([values.min(),values.max()],summary["force_range_N"],atol=1e-8,rtol=0.)
        np.testing.assert_allclose(gaps.min(axis=0),summary["min_gaps_mm"],atol=1e-8,rtol=0.)
        np.testing.assert_allclose(summary["independent_round_trip_sum_s"]-summary["duration_s"],
                                   summary["duplicate_travel_avoided_s"],atol=1e-8,rtol=0.)
    return len(views)


def run(opts):
    study=opts.study;out=study/"results"
    cov=json.loads((out/"coverage.json").read_text())
    targets=read_csv(out/"target_register.csv");ports=read_csv(out/"target_port_status.csv")
    unique={v["id"] for v in targets};assert len(unique)==len(targets)==168
    assert len(ports)==len({(r["id"],r["port"]) for r in ports})==504
    assert {r["port"] for r in ports}=={"oval","rib-1","rib-2"}
    raw=read_gz(out/"route_receipts.json.gz")
    proofs={p["id"]:p for p in json.loads((out/"route_checks.json").read_text())}
    reg,prior=get_baseline()
    assert set(cov["new"])==set(proofs) and not set(prior)&set(proofs)
    assert set(reg)==unique and len(prior)+len(proofs)==cov["source_panel_round_trips"]
    assert {r["id"] for r in targets if r["source_panel_full_path"]=="passed"}==set(prior)|set(proofs)
    assert {r["id"] for r in ports if r["status"]=="Verified round trip"}==set(prior)|set(proofs)
    assert sum(r["source_aperture_passes"] for r in cov["areas"])==cov["source_panel_round_trips"]
    assert cov["installed_round_trips"]==0 and cov["registered_surface_coverage"] is None
    assert set(cov["static_only"]).isdisjoint(set(prior)|set(proofs))
    for item in raw:
        route=item["trace"];target=route["target_id"];v=proofs[target]
        assert v["trace_sha256"]==item["trace_sha256"]==digest(route)
        assert v["sections_checked"]==3 and min(v["minimum_recorded_swept_gaps_mm"])>=5.
        timeline=read_csv(out/"tensions"/(target+".csv"))
        channels=[key for key in timeline[0] if key.endswith("_N")];assert len(channels)==12
        starts=np.asarray([float(r["start_s"]) for r in timeline]);ends=np.asarray([float(r["end_s"]) for r in timeline])
        np.testing.assert_allclose(starts[1:],ends[:-1],atol=1e-9,rtol=0.)
        assert starts[0]==0 and np.all(ends>=starts) and timeline[-1]["phase"]=="Returned to parking"
        exposure=[r for r in timeline if r["phase"]=="Heating and imaging"];assert len(exposure)==1
        np.testing.assert_allclose([float(exposure[0]["end_s"])-float(exposure[0]["start_s"]),float(exposure[0]["end_s"]),ends[-1]],[10.,v["capture_after_s"],v["end_after_s"]],atol=2e-7,rtol=0.)
        force=np.asarray([[float(r[k]) for k in channels] for r in timeline])
        np.testing.assert_allclose([force.min(),force.max()],[v["force_min_N"],v["force_max_N"]],atol=3e-7,rtol=0.)
    alternate=read_gz(out/"alternate_receipts.json.gz")
    rejected = read_gz(out/"rejected_receipts.json.gz")
    errors = json.loads((out/"rejected_verification.json").read_text())
    assert {v["trace_sha256"] for v in rejected} == {v["sha256"] for v in errors}
    for item in alternate+read_gz(out/"pending_receipts.json.gz")+rejected:
        assert item["trace_sha256"]==digest(item["trace"])
    shared=check_shared_passes(out,raw+alternate,prior)
    caps=read_csv(out/"operating_margins.csv")
    stored={r["trace_sha256"]:r for r in caps}
    routes={digest(r):r for r in prior.values()}
    routes.update({p["trace_sha256"]:p["trace"] for p in raw+alternate})
    entry_record = out / "entry_optics.json"
    if entry_record.exists():
        entry = json.loads(entry_record.read_text())
        strokes = {s["hash"]: s for s in entry["strokes"]}
        donors = [h for s in strokes.values() for h in s["verified_route_hashes"]] + entry["variable_shape_donors_skipped"]
        assert len(set(donors)) == len(donors) == entry["donors"] and set(donors) <= routes.keys()
        samples = sum(s["samples"] for s in strokes.values())
        assert entry["targets"] == len(unique) and entry["samples"] == samples
        assert entry["checks"]["head_pose_target_pairs"] == samples * len(unique)
        for ident, stroke in strokes.items():
            assert 0 <= stroke["maximum_step_mm"] <= entry["spacing_mm"] + 1e-8
            for h in stroke["verified_route_hashes"]:
                route = routes[h]
                first, last = route["entry"]["knots"][0], route["entry"]["knots"][-1]
                assert digest([route["entry_label"],first["nodes_mm"][-1],last["nodes_mm"][-1],first["head_frame"]]) == ident
        assert set(entry["matching_fasteners"]) == {m["id"] for m in entry["matches"]}
        checked_targets = {routes[h]["target_id"] for h in donors}
        assert set(entry["matches_without_prior_route"]) == set(entry["matching_fasteners"]) - checked_targets
        for sample in entry["matches"]:
            assert sample["id"] in unique and 3. <= min(sample["coil_mm"]) <= max(sample["coil_mm"]) <= 28.
            assert sample["stroke_hash"] in strokes and 0. <= sample["travel_mm"] <= strokes[sample["stroke_hash"]]["length_mm"] + 1e-8
    assert len(caps)==len(stored)==len(routes) and set(stored)==set(routes)
    for checksum,r in routes.items():
        k=[v for seg in [r["entry"],*r["steering"]] for v in seg["knots"]]
        f=np.asarray([v["tensions_N"] for v in k]);b=max(v["bend_deg"][-1] for v in k)
        row=stored[checksum];assert row["id"]==r["target_id"]
        np.testing.assert_allclose([f.min(),f.max(),b],[float(row[c]) for c in ("min_N","max_N","M6_max_deg")],atol=1e-7)
    reserve=json.loads((out/"tension_reserve.json").read_text())
    for level in reserve["thresholds"]:
        computed={p["id"] for p in caps if float(p["min_N"])>=level["floor_N"] and float(p["max_N"])<=level["ceiling_N"]}
        assert len(computed)==level["fasteners"] and computed==set(level["ids"])
    plan=json.loads((out/"inspection_schedule.json").read_text())
    entries=plan["runs"]
    accepted_ids=set(prior)|set(proofs)
    assert {x for r in entries for x in r["targets"]}==accepted_ids
    assert len(entries)==plan["minimum_entries"]==plan["single_entries"]+plan["shared_entries"]
    assert len(accepted_ids)==plan["fasteners"] and plan["open_fasteners"]+plan["fasteners"]==168
    assert plan["repeated_exposures"]==sum(len(r["targets"]) for r in entries)-len(accepted_ids)
    assert abs(plan["entry_gap"])<1e-8 and abs(plan["time_gap"])<1e-8
    np.testing.assert_allclose([plan["entry_dual_bound"],plan["time_dual_bound_s"],sum(r["duration_s"] for r in entries)],
                               [plan["minimum_entries"],plan["selected_time_s"],plan["selected_time_s"]],atol=1e-6,rtol=0.)
    delivery=out/"delivery"
    for row in (delivery/"SHA256SUMS").read_text().splitlines():
        checksum,filename=row.split("  ");assert checksum==sha256((delivery/filename).read_bytes()).hexdigest()
    checked=set()
    for p in [*study.rglob("*"),*opts.extra]:
        if p.is_dir() or "__pycache__" in p.parts or p.suffix==".pyc" or p in checked:continue
        if not p.name.isascii():raise ValueError("Non-ASCII outgoing path")
        inspect(p.name,p.read_bytes())
        if p.suffix==".md":links(p)
        checked.add(p)
    print(json.dumps(dict(targets=len(targets),port_rows=len(ports),selected_traces=len(raw),complete_paths=cov["source_panel_round_trips"],
                          checked_files=len(checked),english_content=True,decoded_compressed_and_embedded_text=True,
                          publication_checksums=True,twelve_channel_timestamps_and_extrema=True,verified_shared_passes=shared,
                          minimum_source_entries=plan["minimum_entries"])))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("study",type=Path)
    p.add_argument("--extra",type=Path,nargs="*",default=[])
    run(p.parse_args())
