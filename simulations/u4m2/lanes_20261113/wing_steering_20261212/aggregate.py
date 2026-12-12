"""Create a dated result without writing to either parent publication."""

from collections import Counter
import csv, json, platform
import importlib.metadata as metadata
from setup_study import P, R, J, scene, baseline, read_gz, digest, save
from common import O
import assemble as a
from importlib.util import spec_from_file_location, module_from_spec


def release_module(name):
    spec = spec_from_file_location("access_" + name, P / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


replay = release_module("replay")
verify_release = release_module("verify_release")

BASE = "74bce9fad9ee13ec619ec242b9f0bba0c4276986"
PRE = P / "results"
HTML = "ASRC-Wing-Inspection-2026-12-12.html"


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def read(path):
    return json.loads(path.read_text())


def archive():
    kinds = (
        "branches",
        "links",
        "free",
        "borrow",
        "shifts",
        "trims",
        "terminal",
        "rails",
        "stroke",
        "logs",
        "failures",
    )
    result = {x: [read(f) for f in sorted((J / x).glob("*.json"))] for x in kinds}
    json.dumps(result, allow_nan=False)
    save(R / "search_records.json.gz", result)
    return result


def make_tables(t, paths, rest, sources, search):
    finder = read(O / "finder.json")
    previous = {r["id"]: r for r in rows(PRE / "fasteners.csv")}
    old = {(r["id"], r["port"]): r for r in rows(PRE / "target_port_status.csv")}
    index = []
    ports = []
    unresolved = []
    for row in finder:
        i = row["id"]
        q = previous[i]
        p = paths.get(i)
        h = rest.get(i)
        status = "Verified round trip" if p else "Loaded hold only" if h else q["evidence"]
        label = p["entry_label"] if p else h["entry"] if h else ""
        sha = digest(p) if p else ""
        if q["receipt_sha256"]:
            assert sha == q["receipt_sha256"]
        idx = dict(
            q,
            evidence=status,
            opening=label,
            new_pass=int(i in sources),
            receipt_sha256=sha,
            previous_evidence=q["evidence"],
        )
        index.append(idx)
        row["status"] = "full" if p else "static" if h else "local"
        states = {}
        for gate in row["ports"]:
            tag = gate["port"]
            now = old[i, tag]["status"]
            if label == tag:
                now = status
                gate.update(
                    receipt_sha256=sha,
                    frequent_rejection="" if p else "No independently checked full return",
                    longest_tested_withdrawal_mm=None,
                )
            gate["status"] = now
            states[tag] = now
            aimed = [s for s in search["free"] if s["id"] == i and s["port"] == tag]
            actions = [s for s in search["logs"] if s["id"] == i and s["port"] == tag]
            branches = [s for s in search["branches"] if s["id"] == i and s["port"] == tag]
            ports.append(
                dict(
                    id=i,
                    area=t[i]["area"],
                    port=tag,
                    status=now,
                    previous=old[i, tag]["status"],
                    fixed_fixture_attempts=len(branches),
                    camera_fits=len(aimed),
                    withdrawal_trials=len(actions),
                    receipt_sha256=sha if tag == label else "",
                )
            )
        if p:
            continue
        attempts = [v for v in search["logs"] if v["id"] == i]
        flags = Counter(str(v["result"]) for v in search["free"] if v["id"] == i)
        rejected = [s["reason"] for s in search["failures"] if s["name"].startswith(i)]
        if label == "rib-2":
            recommend = (
                "Plan bent-body passage at the three rim sections. Preserve the 5 mm sweep requirement."
            )
        elif h:
            recommend = "Connect the hold to a fully exterior fixture and verify the reverse path."
        elif status == "Geometric candidate":
            recommend = (
                "Recompute a gravity-consistent pose, probe box and projected shaft before entry."
            )
        else:
            recommend = "Establish a loaded body and shaft geometry for this local camera window."
        unresolved.append(
            dict(
                id=i,
                area=q["area"],
                native_x_mm=q["native_x_mm"],
                native_y_mm=q["native_y_mm"],
                native_z_mm=q["native_z_mm"],
                evidence=status,
                **states,
                hold_opening=label,
                minimum_static_bound_mm=min(h["gaps_mm"]) if h else "",
                current_camera_fit_outcomes=" | ".join(f"{x} ({n})" for x, n in sorted(flags.items())),
                backward_trials=len(attempts),
                withdrawal_status=" | ".join(v["status"] for v in attempts),
                rejected_candidates=" | ".join(rejected),
                recommended_next_check=recommend,
            )
        )
    assert len(ports) == 504 and len(index) == 168 and len(unresolved) == 168 - len(paths)
    a.table(R / "fasteners.csv", index)
    a.table(R / "target_port_status.csv", ports)
    a.table(R / "open_targets.csv", unresolved)
    save(J / "stage/finder.json", finder)
    return index


def receipts(w, ports, t):
    items, checks, sources = a.save_checkpoint()
    paths = baseline()
    assert len(sources) > 0 and not set(sources) & set(paths)
    for item in items:
        paths[item["trace"]["target_id"]] = item["trace"]
    en = a.enroute(w, ports, items, t, paths)
    new = a.pairings(w, ports, en, paths)
    old = read(PRE / "shared_additions.json")
    extra = {v["summary"]["id"]: (v["summary"], v["view"]) for v in old}
    assert not set(extra) & set(new)
    extra.update(new)
    save(R / "shared_additions.json", old + read(R / "shared_additions.json"))
    plan = a.stage(read_gz(PRE / "receipts.json.gz") + items, read(PRE / "checks.json") + checks, extra)
    assert plan["fasteners"] == len(paths)
    print("Schedule", plan["minimum_entries"], plan["selected_time_s"], len(new), "added shared options")
    return items, checks, sources, paths


def aggregate():
    R.mkdir(exist_ok=True)
    a.R = R
    w, ports, t = scene()
    items, checks, sources, paths = receipts(w, ports, t)
    rest = a.holds(w, ports, t, paths)
    save(J / "stage/selected_static.json", rest)
    search = archive()
    index = make_tables(t, paths, rest, sources, search)
    placement_table = []
    for d in search["borrow"]:
        if not d["source"].startswith("screen_"):
            continue
        c = d["counts"]
        placement_table.append(
            dict(
                id=d["id"],
                source=d["source"][7:],
                placements=c["placements"],
                optical_pass=c.get("all_five_native_owner_passes", 0),
                box_pass=c.get("guarded_capture", 0),
                capture_rim_pass=c.get("capture_rim", 0),
                proposal_count=len(d["candidates"]),
                independent_route=int(d["id"] in paths),
            )
        )
    assert len(placement_table) == 51
    assert {r["id"] for r in placement_table} | {"A1-073", "A1-064", "A2-001"} == {
        r["id"] for r in rows(PRE / "open_targets.csv")
    }
    a.table(R / "transfer_screen.csv", placement_table)
    report = []
    frames = []
    for item, check in zip(items, checks, strict=True):
        a.stress_and_trace(w, ports, item, check, report, frames)
    a.table(R / "new_routes.csv", report)
    a.table(R / "new_timeline.csv", frames)
    tests = a.sensitivity(w, ports, items)
    lower = {i for i, r in t.items() if r["area"] == 1 and r["center_mm"][1] < -310.0}
    previous = read(PRE / "coverage.json")
    cov = dict(
        previous,
        previous=previous["source_panel_round_trips"],
        source_panel_round_trips=len(paths),
        new=list(sources),
        static_only=sorted(rest),
        areas=[
            dict(
                area=i,
                local_holds=sum(r["area"] == i for r in t.values()),
                source_aperture_passes=sum(t[key]["area"] == i for key in paths),
            )
            for i in (1, 2, 3)
        ],
        entry_counts=dict(Counter(r["entry_label"] for r in paths.values())),
        lower_strip=dict(
            total=len(lower), verified=sorted(lower & set(paths)), open=sorted(lower - set(paths))
        ),
        evidence=dict(Counter(row["evidence"] for row in index)),
        new_route_checks=len(checks),
        new_trace_knots=sum(v["recorded_knots"] for v in checks),
        new_independent_states=sum(v["independently_reconstructed_states"] for v in checks),
        perturbations=len(tests),
        perturbations_passing=sum(v["status"] == "boundary pass" for v in tests),
    )
    for f in (R / "coverage.json", J / "stage/coverage.json"):
        save(f, cov)
    print("Evidence", cov["evidence"], cov["areas"])
    runtime = read(PRE / "runtime.json")
    runtime.update(
        base=BASE,
        python=platform.python_version(),
        packages={k: metadata.version(k) for k in runtime["packages"]},
    )
    save(R / "runtime.json", runtime)
    render()


def render():
    replay.R = R
    replay.FILE = HTML
    replay.render()
    page = R / HTML
    text = page.read_text().replace("11 December 2026", "12 December 2026")
    from approach_view import add_detail

    text = add_detail(text, read_gz(R / "receipts.json.gz"))
    page.write_text(text)
    validate()


def validate(full=False, only=()):
    verify_release.R = R
    verify_release.prior = baseline
    verify_release.check(only, full)
    plan = read(R / "inspection_schedule.json")
    assert len(set(i for r in plan["runs"] for i in r["targets"])) == plan["fasteners"]
    assert plan["repeated_exposures"] == plan["exposures"] - plan["fasteners"]
    for src in [P / "results", O]:
        if (src / "SHA256SUMS").exists():
            import hashlib

            for line in (src / "SHA256SUMS").read_text().splitlines():
                h, file = line.split(None, 1)
                assert hashlib.sha256((src / file).read_bytes()).hexdigest() == h, file


if __name__ == "__main__":
    import sys

    if "--check" in sys.argv or "--resolve" in sys.argv:
        validate(full="--resolve" in sys.argv and len(sys.argv) == 2, only=sys.argv[2:])
    else:
        aggregate()
