"""Compare a rejected final link with its re-solved two-edge replacement."""

from setup_study import np, R, J, scene, read_gz, save, digest
from common import inject, new_model
from port_study import NativeClearance
from steer import limiting_faces
from aim_windows import box_clear
from assemble import table
import json


def sample():
    w, ports, t = scene()
    (f,) = (J / "verified").glob("A1-064*.json")
    (rec,) = read_gz(J / "receipts" / (f.stem + ".json.gz"))
    r = rec["trace"]
    assert digest(r) == json.loads(f.read_text())["trace_sha256"]
    b = np.asarray(r["root_frame"])
    g = ports[r["entry_label"]]
    guard = NativeClearance(g, b[:, 0], np.asarray(r["support_mm"]))
    m = new_model(guard)
    m.plant.orient(b)
    edges = r["steering"][-2:]
    k = [edges[0]["knots"][0], edges[0]["knots"][-1], edges[1]["knots"][-1]]
    keys = [inject(m, b, q["z"], q["commands_mm"], q["scaled_tangent"])[0] for q in k]
    pts = np.array([q["root_mm"] for q in k])
    (row,) = (J / "terminal").glob("A1-064*json")
    detour = json.loads(row.read_text())["settings"][0]
    split = detour["interval_fraction"]
    np.testing.assert_allclose(
        pts[1], pts[0] * (1.0 - split) + pts[2] * split + detour["offset_mm"] * b[:, 0], atol=1.0e-7
    )

    def evaluate(i, j, u):
        state = m.get(keys[i], keys[j], float(u))[1]
        h = pts[i] * (1.0 - u) + pts[j] * u + state.nodes[-1] @ b.T
        F = b @ state.frames[-1]
        distance = float(limiting_faces(w, g, h, F)[2].min())
        passes = box_clear(w, g.probe, h, F, np.zeros(3), 5.0)
        assert (distance > 5.0) == bool(passes)
        return distance, int(passes)

    rows = []
    for v in np.linspace(0.0, 1.0, 33):
        old, ok = evaluate(0, 2, v)
        updated, valid = (
            evaluate(0, 1, v / split) if v <= split else evaluate(1, 2, (v - split) / (1.0 - split))
        )
        assert valid
        rows.append(
            dict(
                id="A1-064",
                command_fraction=v,
                original_box_margin_mm=old,
                original_5mm_pass=ok,
                staged_box_margin_mm=updated,
                staged_5mm_pass=valid,
                added_feed_mm=detour["offset_mm"] * min(v / split, (1.0 - v) / (1.0 - split)),
            )
        )
    table(R / "terminal_comparison.csv", rows)
    assert min(q["original_5mm_pass"] for q in rows) == 0
    info = dict(
        id="A1-064",
        fraction=split,
        feed_mm=detour["offset_mm"],
        original_min_mm=min(q["original_box_margin_mm"] for q in rows),
        original_below=sum(1 - q["original_5mm_pass"] for q in rows),
        staged_min_mm=min(q["staged_box_margin_mm"] for q in rows),
        staged_swept_probe_mm=min(e["gaps_mm"][1] for e in edges),
        samples=len(rows),
        scope="OBB inflation at equal fractions of the last command, with CAD allowance. Only the new two-edge trajectory has an accepted swept bound.",
    )
    save(R / "terminal_summary.json", info)
    print(info)


if __name__ == "__main__":
    sample()
