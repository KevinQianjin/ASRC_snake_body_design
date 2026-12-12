"""Assemble the 41-target continuation without touching prior evidence."""

import hashlib, json, sys
from collections import Counter
from html import escape
from restore import R, D, P, J, read_gz, save, baseline, scene
import aggregate as lib
from aggregate import read, rows, a
from approach_view import add_detail

BASE = "e576050a814f2c0535df78f380b8044976aa97e7"
HTML = "ASRC-Wing-Corridors-2026-12-12.html"
PRE = D / "results"
lib.R = a.R = R
lib.PRE = PRE
lib.baseline = baseline
lib.BASE = BASE
lib.HTML = HTML

from unittest.mock import patch


def install_refined():
    from dense_proof import TRACE, CHECK

    if not CHECK.exists():
        assert not (J / "verified/A2-003_refined.json").exists()
        return
    from common import digest

    item = read_gz(TRACE)
    c = read(CHECK)
    p = item["trace"]
    assert p["target_id"] == c["id"] == "A2-003" and p["entry_label"] == "rib-2"
    assert c["trace_sha256"] == item["trace_sha256"] == digest(p)
    assert len(c["checked_edges"]) == 1 + len(p["steering"]) == 103
    assert min(c["minimum_recorded_swept_gaps_mm"]) >= 5.0
    assert min(c["lowest_spatial_rim_gaps_mm"]) >= 5.0
    assert c["sections_checked"] == 3
    assert all(r["forward_knots"] == r["reverse_knots"] for r in c["checked_edges"])
    save(J / "receipts/A2-003_refined.json.gz", [item])
    save(J / "verified/A2-003_refined.json", c)


def receipts(w, ports, t):
    install_refined()
    items, checks, sources = a.save_checkpoint()
    paths = baseline()
    assert not set(sources) & paths.keys()
    paths.update({v["trace"]["target_id"]: v["trace"] for v in items})
    # Screen the oval additions, then insert a shared circular excursion
    # only for exactly equal prefixes with their own verified return paths.
    en = a.enroute(w, ports, [x for x in items if x["trace"]["entry_label"] == "oval"], t, paths)
    new_circle = sorted(
        (k for k, v in paths.items() if v["entry_label"] == "rib-2"),
        key=lambda k: len(paths[k]["steering"]),
    )
    for row in en:
        if row["id"] in new_circle:
            row["other_sources"] = []
    if len(new_circle) > 1:
        by_id = {r["id"]: r for r in en}
        end = new_circle[-1]
        longest = paths[end]
        for k in new_circle[:-1]:
            step = paths[k]
            n = len(step["steering"])
            for field in ("entry", "root_frame", "support_mm", "entry_label"):
                assert step[field] == longest[field]
            assert step["steering"] == longest["steering"][:n]
            last = step["steering"][-1]
            by_id[k]["other_sources"].append(
                dict(source=end, edge=n - 1, knot=len(last["knots"]) - 1, standoff_mm=step["coil_mm"])
            )
    save(R / "enroute.json.gz", en)
    from validate_turn import ReferenceClearance
    from rear_bound import DenseGuard, whole_shaft
    import enroute_sorties

    class RoundReference(ReferenceClearance):
        static = DenseGuard.static
        rear_gap = whole_shaft

    def reference(g, axis, ref):
        return (RoundReference if g.label == "rib-2" else ReferenceClearance)(g, axis, ref)

    with patch.object(enroute_sorties, "ReferenceClearance", reference):
        extra = a.pairings(w, ports, en, paths)
    if len(new_circle) > 1:
        circ = extra["_".join(new_circle)][0]
        assert [e["id"] for e in circ["events"]] == new_circle
        save(R / "circular_pass.json", circ)
        import circle_table

        circle_table.export(w, ports["rib-2"], paths, circ, extra["_".join(new_circle)][1])
    old = read(PRE / "shared_additions.json")
    saved = {v["summary"]["id"]: (v["summary"], v["view"]) for v in old}
    assert not set(extra) & saved.keys()
    extra.update(saved)
    save(R / "shared_additions.json", old + read(R / "shared_additions.json"))
    plan = a.stage(
        read_gz(P / "results/receipts.json.gz") + read_gz(PRE / "receipts.json.gz") + items,
        read(P / "results/checks.json") + read(PRE / "checks.json") + checks,
        extra,
    )
    assert plan["fasteners"] == len(paths)
    print("Schedule", len(paths), plan["minimum_entries"], plan["selected_time_s"])
    return items, checks, sources, paths


def continuation(index, search, sources):
    stats = rows(R / "window_screen.csv")
    table = []
    for row in index:
        i = row["id"]
        if row["previous_evidence"] == "Verified round trip":
            continue
        screen = [v for v in stats if v["id"] == i]
        assert len(screen) == 3
        trials = [v for v in search["logs"] if v["id"] == i]
        fits = [v for v in search["free"] if v["id"] == i]
        status = Counter(v["result"] for v in fits)
        shifts = [v for v in search["shifts"] if v["id"] == i]
        trims = [v for v in search["trims"] if v["id"] == i]
        rejected = [v for v in search["failures"] if v["name"].startswith(i)]
        assert fits
        table.append(
            dict(
                id=i,
                before=row["previous_evidence"],
                after=row["evidence"],
                opening=row["opening"],
                ranked_pose_tests=sum(int(v["rigid_tests"]) for v in screen),
                nonlinear_fits=len(fits),
                fit_results=" | ".join(f"{x} ({n})" for x, n in sorted(status.items())),
                camera_shift_trials=sum(v["counts"]["placements"] for v in shifts),
                full_path_placement_trials=sum(v["counts"]["placements"] for v in trims),
                withdrawal_attempts=len(trials),
                withdrawal_proposals=sum(v["status"] == "proposal" for v in trials),
                deepest_backward_endpoint_mm=max([0.0] + [-v["endpoint_depth_mm"] for v in trials])
                if trials
                else "",
                proposed_path_placements=sum(len(v["options"]) for v in trims),
                rejections=" | ".join(" ".join(v["reason"].split()) for v in rejected),
                accepted_source=sources.get(i, ""),
                trace_sha256=row["receipt_sha256"],
            )
        )
    assert len(table) == 41
    from outcomes import expand

    expand(table)
    a.table(R / "continuation.csv", table)
    a.table(
        R / "withdrawal_trials.csv",
        [
            dict(
                id=v["id"],
                trial=v["label"],
                port=v["port"],
                status=v["status"],
                iterations=v["iterations"],
                axial_end_mm=v["endpoint_depth_mm"],
                body_projection_mm=v["endpoint_exit_gaps_mm"][0],
                probe_projection_mm=v["endpoint_exit_gaps_mm"][1],
                diagnostics=json.dumps(v["counts"], sort_keys=True),
            )
            for v in search["logs"]
        ],
    )
    print("Continuation", len(table), len(search["logs"]), len(search["free"]))


def archive():
    search = lib.archive()
    search["refinements"] = [read(f) for f in sorted((J / "refinements").glob("*.json"))]
    for r in search["failures"]:
        if r["name"].startswith("partial_"):
            r["name"] = r["name"][8:]
    save(R / "search_records.json.gz", search)
    return search


def refresh():
    # Only update search metadata after late proposals with unchanged evidence.
    _, _, t = scene()
    items, checks, sources = a.selected()
    paths = baseline()
    paths.update({q["trace"]["target_id"]: q["trace"] for q in items})
    assert checks == read(R / "checks.json")
    rest = read(R / "selected_static.json")
    search = archive()
    index = lib.make_tables(t, paths, rest, sources, search)
    continuation(index, search, sources)
    render()


def collect():
    w, ports, t = scene()
    items, checks, sources, paths = receipts(w, ports, t)
    rest = a.holds(w, ports, t, paths)
    save(J / "stage/selected_static.json", rest)
    search = archive()
    index = lib.make_tables(t, paths, rest, sources, search)
    continuation(index, search, sources)
    report, frames = [], []
    for item, check in zip(items, checks, strict=True):
        a.stress_and_trace(w, ports, item, check, report, frames)
    for record in report:
        record["clearance_method"] = (
            "refined body and swept shaft" if record["access"] == "rib-2" else "original"
        )
    a.table(R / "new_routes.csv", report)
    a.table(R / "new_timeline.csv", frames)
    from rear_bound import OffsetGuard

    native = a.NativeClearance

    def guard(g, axis, s):
        return (OffsetGuard if g.label == "rib-2" else native)(g, axis, s)

    with patch.object(a, "NativeClearance", guard):
        tests = a.sensitivity(w, ports, items)
    cov = read(PRE / "coverage.json")
    lower = set(cov["lower_strip"]["verified"] + cov["lower_strip"]["open"])
    cov.update(
        previous=cov["source_panel_round_trips"],
        source_panel_round_trips=len(paths),
        new=list(sources),
        static_only=sorted(rest),
        entry_counts=dict(Counter(r["entry_label"] for r in paths.values())),
        lower_strip=dict(
            total=len(lower), verified=sorted(lower & paths.keys()), open=sorted(lower - paths.keys())
        ),
        evidence=dict(Counter(v["evidence"] for v in index)),
        new_route_checks=len(checks),
        new_trace_knots=sum(v["recorded_knots"] for v in checks),
        new_independent_states=sum(v["independently_reconstructed_states"] for v in checks),
        perturbations=len(tests),
        perturbations_passing=sum(v["status"] == "boundary pass" for v in tests),
    )
    cov["refined_method_ids"] = [r["id"] for r in report if r["clearance_method"] != "original"]
    cov["original_method_total"] = len(paths) - len(cov["refined_method_ids"])
    for ar in cov["areas"]:
        ar["source_aperture_passes"] = sum(t[i]["area"] == ar["area"] for i in paths)
    for directory in (R, J / "stage"):
        save(directory / "coverage.json", cov)
    runtime = read(PRE / "runtime.json")
    runtime.update(
        base=BASE,
        python=lib.platform.python_version(),
        packages={k: lib.metadata.version(k) for k in runtime["packages"]},
    )
    runtime["packages"]["clarabel"] = lib.metadata.version("clarabel")
    save(R / "runtime.json", runtime)
    print("Evidence", cov["evidence"], cov["areas"])
    render()


def review(text):
    entries = rows(R / "continuation.csv")
    routes = {q["id"]: q for q in rows(R / "new_routes.csv")}
    buttons = []
    for status, label in [
        ("Verified round trip", "Passed this search"),
        ("Loaded hold only", "Loaded pose only"),
        ("Geometric candidate", "Geometry only"),
        ("Probe only", "Local probe only"),
    ]:
        group = [r for r in entries if r["after"] == status]
        if not group:
            continue
        buttons.append(f"<h4>{label} · {len(group)}</h4><div>")
        for r in group:
            i = r["id"]
            suffix = ""
            if i in routes:
                q = routes[i]
                gap = min(float(q[k]) for k in ("body_mm", "head_mm", "rear_mm"))
                suffix = f" · {gap:.3f} mm"
            buttons.append(f'<button class="pick" data-goal="{escape(i)}">{escape(i)}{suffix}</button>')
        buttons.append("</div>")
    ui = (
        """<details id="continuation"><summary>41-target review · select a fastener</summary>
    <p>Values show the smallest recorded sweep bound across the robot, probe and rear support. The minimum requirement is 5 mm. Open targets have no certified return. Selecting one shows the available pose evidence.</p>"""
        + "".join(buttons)
        + "</details>"
    )
    code = """  for (const btn of document.querySelectorAll("#continuation .pick")){
     btn.onclick=()=>{$("area").value="0";options();select(data.targets.findIndex(t=>t.id===btn.dataset.goal));
        $("continuation").open=false;};
  }
"""
    style = """<style>
    #continuation{margin:12px 0;padding:13px 16px;background:#f2f7fa;color:#173548;border:1px solid #cedce3;border-radius:14px}
    #continuation summary{font-size:15px;cursor:pointer;font-weight:700}
    #continuation p{font-size:14px;max-width:90ch;line-height:1.55}
    #continuation h4{margin:12px 0 6px;font-size:13px}
    #continuation div{display:flex;flex-wrap:wrap;gap:6px}
    #continuation .pick{font-size:13px;background:white;border:1px solid #b8cbd6;border-radius:7px;color:#173548;padding:7px 9px}
    #continuation div:first-of-type .pick{color:white;background:#096654}
    #continuation .pick:hover{outline:2px solid #159d87}
    </style>"""
    assert text.count("  function runEntry(n){") == 1
    return (
        text.replace("</head>", style + "</head>", 1)
        .replace('<p id="error"', ui + '<p id="error"', 1)
        .replace("  function runEntry(n){", code + "  function runEntry(n){", 1)
    )


def render():
    lib.replay.R = R
    lib.replay.FILE = HTML
    lib.replay.render()
    page = R / HTML
    text = page.read_text().replace("11 December 2026", "12 December 2026")
    from trial_view import add

    page.write_text(add(review(add_detail(text, read_gz(PRE / "receipts.json.gz")))))
    validate()


def validate(full=False, only=()):
    verify = lib.verify_release.verify

    def dispatch(w, ports, item):
        if item["trace"]["entry_label"] != "rib-2":
            return verify(w, ports, item)
        from dense_proof import NativeClearance, DenseGuard, whole_shaft
        from parallel_check import IndependentGroups

        with (
            patch.object(NativeClearance, "static", DenseGuard.static),
            patch.object(NativeClearance, "rear_gap", whole_shaft),
        ):
            return verify(
                w, ports, item, IndependentGroups() if item["trace"]["target_id"] == "A2-003" else None
            )

    with patch.object(lib.verify_release, "verify", dispatch):
        lib.validate(full, only)
    for line in (PRE / "SHA256SUMS").read_text().splitlines():
        h, name = line.split(None, 1)
        assert hashlib.sha256((PRE / name).read_bytes()).hexdigest() == h, name
    print("Parent publication hashes OK")


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        refresh()
    elif "--render" in sys.argv:
        render()
    elif "--check" in sys.argv or "--resolve" in sys.argv:
        validate(full="--resolve" in sys.argv and len(sys.argv) == 2, only=sys.argv[2:])
    else:
        collect()
