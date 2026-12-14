"""Screen fit with and without free movement inside the printed two-part seats."""

from articulation import *


def main():
    # Test the same geometry at zero displacement, imported displacement with centred pin,
    # then one possible parallel offset. Offset shares error in proportion to radial play.
    frame = []
    for k in "AB":
        frame.append(
            loc(m(k), Rot(-HINGES[0]) @ guidepose(k, 0))
            ^ M.cube((14, 15, 7), center=True).translate((RP, 0, 0))
        )
    rows = []
    tab = {(z, i): patch(z, i) for z in [-12, 12] for i in [1, 2, 3]}
    for f in sorted(hist.glob("*.json")):
        data = json.loads(f.read_text())
        for item in data["last_sites"]:
            z = item["station"]
            q = item["fit_rotation_xyzw"]
            dx = item["cut_frame_in_pin_mm"]
            off = pivot.j.web_axes(z) @ np.array(dx)
            off[1] = 0
            full = place(z, q, dx)
            centred = place(z, q, np.zeros(3))
            pin = tang_pin()
            for i in [1, 2, 3]:
                leaf = tab[z, i]
                free = GROOVE - PIN_R
                record = dict(
                    case=f.stem,
                    z=z,
                    web=item["rib_deg"],
                    variant="F" + str(i),
                    off=np.linalg.norm(off),
                )
                record["rotation_only_pin_gap"] = near(pin, loc(leaf, centred), 0.25)[0]
                delta = off * min(
                    (free - 0.004) / max(1.0e-12, np.linalg.norm(off)),
                    free / (free + HOLES[i - 1] / 2 - PIN_R),
                )
                displaced = pin.translate(delta)
                record["pin_xz"] = delta[[0, 2]]
                record["pin_shift_mm"] = float(np.linalg.norm(delta))
                record["seat_gap_mm"] = min(near(g, displaced, 0.25)[0] for g in frame)
                record["pin_gap_mm"], record["pin_intersection_mm3"] = near(
                    displaced, loc(leaf, full), 0.25
                )
                rows.append(record)
    summary = {}
    for i in [1, 2, 3]:
        r = [s for s in rows if s["variant"] == "F" + str(i)]
        summary["F" + str(i)] = {
            **{
                tag: min(s[tag] for s in r)
                for tag in ["rotation_only_pin_gap", "seat_gap_mm", "pin_gap_mm"]
            },
            "max_move": max(s["pin_shift_mm"] for s in r),
            "intersections": sum(s["pin_intersection_mm3"] > 1e-5 for s in r),
        }
    print(summary)
    save(
        "play",
        dict(
            summary=summary,
            samples=rows,
            limitations="Rigid coupon at original cut-frame rotation with either zero offset or the old cut-centre offset. One parallel pin shift within nominal radial play tested at each site. No 3D print error, elastic equilibrium, friction or shared motion control.",
        ),
    )


if __name__ == "__main__":
    main()
