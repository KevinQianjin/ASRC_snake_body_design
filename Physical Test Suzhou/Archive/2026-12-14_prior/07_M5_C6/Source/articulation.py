"""A rigid local articulation screen only. Replays old fits, never elastic or force validation."""

from common_c6 import *
from scipy.spatial.transform import Rotation as RV

hist = (
    ROOT / "simulations/u4m2/lanes_20261113/m5_seat_bench_20261119/results/coupled_fine"
)


def place(z, q, dx):
    b = pivot.j.web_axes(z)
    t = np.eye(4)
    t[:3, :3] = b @ RV.from_quat(q).as_matrix() @ b.T
    t[:3, 3] = b @ dx
    return T(x=RP) @ t @ T(x=-RP)


def patch(z, i):
    o = loc(m("F" + str(i)), T(z=-z) @ np.linalg.inv(FLAT))
    tf = T(x=RP)
    tf[:3, :3] = pivot.j.web_axes(z)
    return o ^ loc(M.cube((11.6, 4.2, 3.6), center=True), tf)


def near(g, obj, limit=2.0):
    gap = g.min_gap(obj, limit)
    return float(gap), float(abs((obj ^ g).volume())) if gap < 1.0e-6 else 0.0


def main():
    a = HINGES[0]
    frame = []
    for k in "AB":
        # Restrict to the two cheeks actually facing the web.
        frame.append(
            loc(m(k), Rot(-a) @ guidepose(k, 0))
            ^ M.cube((23, 18, 8), center=True).translate((RP, 0, 0))
        )
    pin = tang_pin()
    tab = {(z, i): patch(z, i) for z in [-12, 12] for i in [1, 2, 3]}
    for obj in tab.values():
        assert obj.volume() > 50 and len(obj.decompose()) == 1
    rows = []
    for f in sorted(hist.glob("*.json")):
        data = json.loads(f.read_text())
        for item in data["last_sites"]:
            z = item["station"]
            q = item["fit_rotation_xyzw"]
            dx = item["cut_frame_in_pin_mm"]
            v = place(z, q, dx)
            ref = loc(tab[z, 1], v)
            record = dict(
                case=f.stem,
                z=z,
                web=item["rib_deg"],
                tilt_deg=item["contact"]["tilt_deg"],
                old_force_spn_N=item["contact"]["applied_force_spn_N"],
                A=near(frame[0], ref),
                B=near(frame[1], ref),
            )
            for i in [1, 2, 3]:
                record["F" + str(i)] = near(pin, loc(tab[z, i], v))
            rows.append(record)
    assert len(rows) == 48
    sums = {}
    for tag in ["A", "B", "F1", "F2", "F3"]:
        items = [o[tag] for o in rows]
        sums[tag] = {
            "min_gap_mm": min(x[0] for x in items),
            "max_overlap_mm3": max(x[1] for x in items),
            "hits": sum(x[1] > 1.0e-5 for x in items),
        }
    print(sums, "tilt", max(r["tilt_deg"] for r in rows), flush=True)
    save(
        "articulation",
        dict(
            summary=sums,
            definition="Each pair = [minimum gap in mm, interference in mm3]. Rigid 11.6 mm local coupon proxy. A/B use the smallest-hole rib outer surface common to all. Historical rotations and cut-frame offsets only. No new loads solved. Forces in historical local s,p,n frame.",
            samples=rows,
        ),
    )


if __name__ == "__main__":
    main()
