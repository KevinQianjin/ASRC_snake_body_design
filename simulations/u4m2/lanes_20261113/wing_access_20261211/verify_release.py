"""Verify the evidence joins and optionally resolve saved routes from scratch."""

import csv
import json
import numpy as np
from common import R, prior, scene
from port_study import digest, read_gz
from publish_replay import timeline
from verify_route import verify
from itertools import pairwise
import argparse, base64, gzip, re


def read(name):
    return json.loads((R / name).read_text())


def table(name):
    with (R / name).open(newline="") as f:
        return list(csv.DictReader(f))


def check(only, full):
    data = read("coverage.json")
    items = read_gz(R / "receipts.json.gz")
    reports = read("checks.json")
    per_id = {x["id"]: x for x in reports}
    assert set(only) <= set(per_id)
    motion = prior()
    replay = next(R.glob("*.html")).read_text()
    raw = re.search(r'<script id="payload"[^>]*>([A-Za-z0-9+/=]+)</script>', replay)[1]
    browser = json.loads(gzip.decompress(base64.b64decode(raw)))
    section = next(s for s in browser["sections"] if s["section_mm"] == [24.0, 32.0])
    assert len(browser["targets"]) == 168 and len(section["local"]) == 168
    assert len(section["paths"]) == data["source_panel_round_trips"]
    assert len(set(r["id"] for r in table("fasteners.csv"))) == 168
    assert len(set((r["id"], r["port"]) for r in table("target_port_status.csv"))) == 504
    assert len(items) == len(per_id) == len(data["new"]) == len(table("new_routes.csv"))
    assert len(table("fixture_sensitivity.csv")) == 12 * len(items)
    assert len(set(x["id"] for x in table("new_timeline.csv"))) == len(items)
    w, ports, t = scene()
    for a in items:
        p = a["trace"]
        i = p["target_id"]
        meta = per_id[i]
        label = p["entry_label"]
        gate = ports[label]
        assert i not in motion and t[i]["owner"] == p["capture_owner"]
        assert digest(p) == a["trace_sha256"] == meta["trace_sha256"]
        assert meta["sections_checked"] == 3 and min(meta["lowest_spatial_rim_gaps_mm"]) >= 5.0
        assert len(meta["checked_edges"]) == 1 + len(p["steering"])
        edges = [p["entry"], *p["steering"]]
        for left, right in pairwise(edges):
            for field in ("z", "tensions_N", "root_mm", "commands_mm", "head_frame"):
                np.testing.assert_allclose(
                    left["knots"][-1][field], right["knots"][0][field], rtol=0, atol=1.0e-7
                )
        for e, r in zip(edges, meta["checked_edges"], strict=True):
            assert min(e["gaps_mm"]) >= 5.0
            assert len(e["knots"]) == r["forward_knots"] == r["reverse_knots"]
            np.testing.assert_allclose(e["gaps_mm"], r["lower_gaps_mm"], rtol=0, atol=1.0e-5)
            for k in e["knots"]:
                assert 2.5 <= min(k["tensions_N"]) <= max(k["tensions_N"]) <= 30.0
                assert len(k["commands_mm"]) == len(k["tensions_N"]) == 12
                assert (
                    k["scaled_tangent"] > 1e-7
                    and k["equilibrium_residual_Nm"] <= 2e-7
                    and k["bend_deg"][-1] <= 27.0
                )
        expected = timeline(w, gate.probe, p, gate)
        bundle = section["paths"][str(p["capture_owner"])]
        assert bundle["trace_sha256"] == digest(p)
        arch = bundle["packed_stages"]
        for stage, s in zip(expected["stages"], arch["intervals"], strict=True):
            assert stage["phase"] == arch["phases"][s[2]]
            assert [stage["start_s"], stage["end_s"]] == s[:2]
            assert arch["knots"][s[3]] == stage["a"] and arch["knots"][s[4]] == stage["b"]
            assert arch["margins"][s[5]] == stage["gaps_mm"]
        if full or i in only:
            proof = verify(w, ports, a)
            assert (
                proof["trace_sha256"] == meta["trace_sha256"]
                and proof["recorded_knots"] == meta["recorded_knots"]
            )
            np.testing.assert_allclose(
                proof["minimum_recorded_swept_gaps_mm"],
                meta["minimum_recorded_swept_gaps_mm"],
                atol=1e-5,
                rtol=0,
            )
            print("fresh independent replay", i)
        motion[i] = p
    assert len(motion) == data["source_panel_round_trips"]
    for i, p in motion.items():
        assert i == browser["targets"][p["capture_owner"]]["id"]
        assert section["paths"][str(p["capture_owner"])]["trace_sha256"] == digest(p)
    schedule = read("inspection_schedule.json")
    assert browser["inspection_schedule"] == schedule
    groups = {g["summary"]["id"]: g for g in browser["connected_passes"]}
    assert not set(data["static_only"]).intersection(motion)
    assert len(section.get("loaded_holds", {})) == len(data["static_only"])
    assert all(x["id"] in motion for x in table("operating_margins.csv"))
    seen = set()
    elapsed = 0.0
    for run in schedule["runs"]:
        seen.update(run["targets"])
        elapsed += run["duration_s"]
        if run["kind"] == "shared":
            s = groups[run["id"]]["summary"]
            assert run["targets"] == [e["id"] for e in s["events"]]
            assert s["duration_s"] == run["duration_s"]
        else:
            assert digest(motion[run["id"]]) == run["trace_sha256"]
    assert seen == set(motion) and abs(elapsed - schedule["selected_time_s"]) < 1.0e-6
    print(
        "reconciled",
        len(motion),
        "individual paths,",
        len(groups),
        "shared options,",
        len(items),
        "new receipts",
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--resolve", nargs="+", default=[])
    a.add_argument("--full", action="store_true")
    opt = a.parse_args()
    check(opt.resolve, opt.full)
