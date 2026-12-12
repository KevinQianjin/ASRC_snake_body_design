"""Check only the larger of the two native circular bores, approaching from below."""

from limits import J, OUT, np, save, read_gz, digest
from underside import scene, read, incidence
from confirm_train import validate
from train import precise
from prove_up import validation
from verify_route import verify
import sys

DEST = OUT / "large_round"
PORT = "rib-1"
CASES = {
    "upper": ["A1-047_infN_unb0p1m1_free", "A1-043_infN_reverse", "A1-039_infN_reverse"],
    "side": ["A2-016_infN_rank0p1m1_aim", "A2-019_infN_left", "A2-022_infN_left"],
}


def restricted():
    w, g, t = scene()
    marks = read(J / "upward/ports.json")
    diameters = {}
    for label, mark in marks.items():
        sizes = []
        for rim in [mark, *mark["inner_rims"]]:
            radii = np.linalg.norm(np.array(rim["outline_mm"]) - rim["center_mm"], axis=1)
            np.testing.assert_allclose(radii, radii.mean(), atol=0.00001, rtol=0.0)
            sizes.append(round(2 * radii.mean(), 5))
            np.testing.assert_allclose(rim["normal_world"], [0, -1, 0], atol=1e-8)
        diameters[label] = sizes
    assert diameters == {PORT: [97, 96, 87], "rib-2": [90, 89, 80]}
    assert max(diameters, key=lambda k: min(diameters[k])) == PORT
    assert len(t) == 168
    return w, {PORT: g[PORT]}, t


def admit(item, gate):
    r = item["trace"]
    assert digest(r) == item["trace_sha256"]
    if r["entry_label"] != PORT:
        raise ValueError("Use only the large round hole")
    axis = np.array(r["root_frame"])[:, 0]
    assert axis[1] > 0 and r["support_mm"][1] < -gate.x - 5.0
    start, end = r["entry"]["knots"][0], r["entry"]["knots"][-1]
    assert start["root_mm"][1] < end["root_mm"][1]
    assert np.max(np.asarray(start["nodes_mm"])[:, 1]) < -gate.x
    last = r["steering"][-1]["knots"][-1]
    assert np.array(last["nodes_mm"])[-1, 1] > -gate.inner_rims[-1].x
    return incidence(axis)


def run(group):
    names = CASES[group]
    w, g, t = restricted()
    items = {n: read_gz(J / "receipts" / (n + ".json.gz"))[0] for n in names}
    for n, item in items.items():
        print(n, "upward tilt", admit(item, g[PORT]), flush=True)
    first = names[0]
    with precise(True) if items[first].get("precise_anchor") else validation(np.inf, True):
        p = verify(w, g, items[first])
    assert p["port"] == PORT and min(p["minimum_recorded_swept_gaps_mm"]) >= 5.0
    assert p["force_min_N"] >= 2.5 and p["minimum_boundary_scaled_tangent"] > 1e-7
    assert all(e["forward_knots"] == e["reverse_knots"] for e in p["checked_edges"])
    print("Rechecked", p["id"], p["recorded_knots"], flush=True)
    save(J / "verified" / (first + ".json"), p)
    save(DEST / (first + ".json"), p)
    validate(w, g, t, names[1:])
    for n in names[1:]:
        q = read(J / "verified" / (n + ".json"))
        assert q["port"] == PORT and q["trace_sha256"] == items[n]["trace_sha256"]
        save(DEST / (n + ".json"), q)
    save(DEST / (group + ".json.gz"), items)


if __name__ == "__main__":
    for group in sys.argv[1:]:
        run(group)
