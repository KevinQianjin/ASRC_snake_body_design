"""Build a single-opening continuous inspection checkpoint from replayed families."""

import base64, gzip, json, re
from shapely.geometry import Point, Polygon
from main_round import restricted, CASES, PORT, DEST, J, admit, read, read_gz, np, save
from limits import ROOT, digest, SOURCE
from evidence import audit, table
from train import precise
from prove_up import validation
from sorties import schedule
from continuous_replay import library, pack_stages, array, ROPE_NAMES
from aperture_motion import corners, BODY_RADIUS_MM, REAR_RADIUS_MM, CAD_DEFLECTION_MM
from active_motion import MESH_MOTION_RESERVE_MM


def screen(row, probe, mark):
    """Conservatively screen the swept body against the side port.

    The other bottom hole is excluded by the existing full-plane rim tests.
    Pure insertion translates along one segment. Enclose that translation
    with the hull of both endpoints. During turning add the verifier's fine
    step allowance, CAD reserve and interpolation margin to each bound.
    """
    tr = row["trace"]
    oval = Polygon(np.asarray(mark["outline_mm"])[:, 1:])
    assert oval.is_valid
    outer = mark["center_mm"][0]
    inner = min(e["center_mm"][0] for e in mark["inner_rims"])
    bottom = min(np.min(np.asarray(e["outline_mm"])[:, 1]) for e in [mark, *mark["inner_rims"]])

    def projected(frame):
        parts = np.array(frame)
        return np.stack([parts[:, :-1], parts[:, 1:]], axis=2)

    gap = np.inf
    maximum = -np.inf
    witness = None
    for ix, segment in enumerate([tr["entry"], *tr["steering"]]):
        knots = segment["knots"]
        n = np.array([q["nodes_mm"] for q in knots])
        a = np.array([corners(probe, k[-1], np.array(q["head_frame"])) for k, q in zip(n, knots)])
        rear = np.array([[tr["support_mm"], q["root_mm"]] for q in knots])
        margin = CAD_DEFLECTION_MM + (0.0 if ix == 0 else 4.5 / 2 + MESH_MOTION_RESERVE_MM)
        for z, r in [
            (projected(n), BODY_RADIUS_MM),
            (a[:, None, :, :], 0.0),
            (rear[:, None, :, :], REAR_RADIUS_MM),
        ]:
            if ix == 0:
                # The long entry is an exact translation. Bound sub-hulls separately
                # so high X outside the tank is never paired with the final height.
                assert len(z) == 2
                np.testing.assert_allclose(
                    n[1] - n[0], np.tile(n[1, 0] - n[0, 0], (len(n[0]), 1)), atol=2e-6
                )
                z = np.linspace(z[0], z[1], 1 + int(np.ceil(np.linalg.norm(n[1, 0] - n[0, 0]) / 5.0)))
            slab = np.concatenate([z[:-1], z[1:]], axis=2)
            use = np.max(slab[:, :, :, 1], axis=2) + r + margin >= bottom - 5.0
            if use.any():
                gap = min(gap, inner - slab[use][:, :, 0].max() - r - margin)
        for ki, box in enumerate(a):
            far = box[box[:, 0].argmax()]
            maximum = max(maximum, far[0] - outer)
            if far[0] > outer:
                for near in box:
                    if near[0] >= outer:
                        continue
                    hit = near + (far - near) * (outer - near[0]) / (far[0] - near[0])
                    if oval.contains(Point(hit[1:])) and (
                        witness is None or witness["beyond_mm"] < far[0] - outer
                    ):
                        witness = dict(
                            edge=ix,
                            knot=ki,
                            point_mm=hit.tolist(),
                            corner_mm=far.tolist(),
                            beyond_mm=far[0] - outer,
                        )
    return dict(
        id=tr["target_id"],
        port=PORT,
        trace_sha256=digest(tr),
        upper_bound_corner_x_minus_outer_mm=maximum,
        conservative_side_plane_gap_mm=gap,
        outer_side_crossing=witness,
        screened_clear=bool(gap >= 5.0),
    )


def compile_checked(groups):
    w, ports, t = restricted()
    summary = []
    results = {}
    series = []
    checks = []
    stops = []
    events = []
    segments = []
    for family in groups:
        bundle = read_gz(DEST / (family + ".json.gz"))
        views = {}
        for key in CASES[family]:
            item = bundle[key]
            admit(item, ports[PORT])
            check = read(DEST / (key + ".json"))
            assert check["port"] == PORT
            review = screen(item, ports[PORT].probe, w.evidence["aperture"])
            checks.append(review)
            print(
                "Side screen",
                review["id"],
                review["screened_clear"],
                review["upper_bound_corner_x_minus_outer_mm"],
                review["conservative_side_plane_gap_mm"],
            )
            if not review["screened_clear"]:
                continue
            context = (
                precise(True)
                if item.get("parent") or item.get("precise_anchor")
                else validation(np.inf, True)
            )
            with context:
                views[check["id"]] = audit(w, ports, item, check, key, True, events, [])
        if not views:
            continue
        n = len(results) + 1
        selected = [item for item in bundle.values() if item["trace"]["target_id"] in views]
        trip, arcs, samples = schedule(w, ports, selected, views, n)
        assert trip["entry"] == PORT
        summary.append(trip["result"])
        series.extend(samples)
        segments.extend(arcs)
        stops.extend(trip["events"])
        pack_stages(trip)
        results[f"Run {n}"] = trip
    save(DEST / "side_screen.json", checks)
    assert len({e["id"] for e in stops}) == len(stops) == len(events)
    assert len(stops) > 0
    separate = sum(r["separate_s"] for r in summary)
    elapsed = sum(r["return_s"] for r in summary)
    meta = dict(
        source=SOURCE,
        access=PORT,
        runs=summary,
        entries=len(summary),
        unique_targets=len(stops),
        separate_s=separate,
        combined_s=elapsed,
        saved_percent=100 * (1 - elapsed / separate),
    )
    save(DEST / "continuous.json", meta)
    for name, recs in [
        ("stops", stops),
        ("segments", segments),
        ("continuous_tensions", series),
        ("exposures", events),
    ]:
        table(DEST / (name + ".csv"), recs)
    print("Combined", len(stops), elapsed, meta["saved_percent"])
    return w, meta, checks, results, events


def export(groups):
    w, summary, checks, combo, events = compile_checked(groups)
    covered = {e["id"] for e in events}
    failed = {q["id"] for q in checks if q["outer_side_crossing"]}
    targets = []
    register = []
    for i, t in enumerate(w.records):
        k = t["id"]
        status = "verified" if k in covered else "open"
        note = (
            "Verified through the larger round hole in both directions."
            if k in covered
            else (
                "Open. Entered from below, but the probe crossed the side opening. Excluded."
                if k in failed
                else "Open. No full route credited under the single-opening condition in this checkpoint."
            )
        )
        register.append(dict(id=k, status=status, detail=note))
        targets.append(
            dict(
                id=k,
                center_mm=t["center_mm"],
                verification_points_mm=w.centers[5 * i : 5 * i + 5].tolist(),
                status=status,
                note=k + " · " + note,
            )
        )
    table(DEST / "fasteners.csv", register)
    mesh = np.c_[w.tri.reshape(-1, 3), np.repeat(w.mesh.face_normals, 3, axis=0)]
    files = {
        k: (DEST / k).read_text()
        for k in ["fasteners.csv", "stops.csv", "continuous_tensions.csv", "exposures.csv"]
    }
    data = dict(
        files=files,
        geometry=dict(vertex_data=array(mesh)),
        ports={PORT: read(J / "upward/ports.json")[PORT]},
        ropes=ROPE_NAMES,
        sections=[dict(section_mm=[24, 32], paths=combo)],
        targets=targets,
        summary=summary,
        coverage=dict(
            unique_by_deepest_level=dict(verified=len(covered), open=len(targets) - len(covered))
        ),
        scope="Three supplied source panels only. Head payload 500 g. No installed-wing verification or measured thermal detection. Motion timing excludes external setup. Clearance is a model bound. No actuator or material safety claim.",
    )
    raw = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    payload = base64.b64encode(gzip.compress(raw, compresslevel=5, mtime=0)).decode("ascii")
    html = (ROOT / "replay.html").read_text()
    html = html.replace("Continuous underside inspection", "Upward entry through the large circle")
    html = html.replace("Exploratory simulation.", "RIB-1 only · Ø87 mm through bore.").replace(
        "Below port", "View from below"
    )
    html = html.replace(
        "What changes when the bend limit is removed?", "One entry, multiple imaging stops"
    )
    html = html.replace(
        "Matched starting points, no upper tension limit. Each bar counts loaded camera poses. A complete simulated visit also requires a verified entry and return.",
        "The Ø97 mm mouth faces the ground. The snake enters from below, steers between targets and leaves through the same stepped bore. The smaller circle and side opening are excluded.",
    )
    html = html.replace(
        "Evidence for all 168 fasteners", "Single-opening checkpoint · 168 assigned fasteners"
    )
    html = (
        html[: html.index(" const scope=d.coverage;")]
        + """
 for(const [label,count] of [["Verified stops",summary.unique_targets],["Open in this checkpoint",168-summary.unique_targets]]){
    const card=elem("div");card.className="metric";card.innerHTML=label+"<b>"+count+" / 168</b>";$("comparison").append(card);
 }
 $("matched").textContent="Tilt is measured from vertical. Each exposure lasts 10 s after 1.5 s of settling. A separate scan with protrusion through the oval is excluded.";
 """
        + html[html.index("for(const [file,label]") :]
    )
    html = html.replace(
        '["bend_comparison.csv","Angle comparison"]', '["exposures.csv","Imaging checks"]'
    )
    html = html.replace("Continuous underside inspection", "Large round entry").replace(
        '+" entries<br>"', '+(ids.length===1?" entry":" entries")+"<br>"'
    )
    html = html.replace(
        "az:1.12,el:.12,center:[0,-205,-46],dist:Math.max(1825",
        "az:2.43,el:-.15,center:[36,-235,0],dist:Math.max(2060",
    )
    html = html.replace(
        '<button id="start">Entry</button>',
        '<button id="start">Entry</button><button id="bore">Bore crossing</button>',
    )
    html = html.replace(
        "↑ Up &nbsp; · &nbsp; Green after exposure",
        "Gold ring · Ø87 mm bore &nbsp; · &nbsp; Green after exposure",
    )
    html = html.replace(
        ' $("start").onclick=',
        """
 $("bore").onclick=()=>{
   const s=pass.stages[0],a=s.a.nodes_mm.at(-1),b=s.b.nodes_mm.at(-1);
   const center=d.ports[pass.entry].inner_rims.at(-1).center_mm;
   const fraction=(center[1]-a[1])/(b[1]-a[1]);
   lock=false; orbit={az:2.49,el:-.65,center,dist:440};
   seek(s.start_s+fraction*(s.end_s-s.start_s));
 };
 $("start").onclick=""",
    )
    html = html.replace(
        "az:1.12,el:-1.29,center:d.ports[pass.entry].center_mm,dist:660",
        "az:2.74,el:-1.25,center:d.ports[pass.entry].center_mm,dist:475",
    )
    html = html.replace('class="summary" id="total"', 'class="summary" id="total"')
    html = html.replace('Port "+evt.access.slice(-1)+", one entry', "RIB-1, one entry")
    html = html.replace(
        "The 30 N and 27° markers are for comparison.",
        "From below, then back through the same hole. Use Bore crossing to see the probe pass the inner rim.",
    )
    html = html.replace("__PAYLOAD__", payload).replace("__LIBRARY__", library())
    assert not re.search(r"<(?:script|link|iframe|img)[^>]+(?:src|href)=", html, re.I)
    stored = html.split('type="application/octet-stream">')[1].split("</script>")[0]
    assert gzip.decompress(base64.b64decode(stored)) == raw
    (DEST / "ASRC-large-round-entry.html").write_text(html)


if __name__ == "__main__":
    import sys

    export(sys.argv[1:] or list(CASES))
