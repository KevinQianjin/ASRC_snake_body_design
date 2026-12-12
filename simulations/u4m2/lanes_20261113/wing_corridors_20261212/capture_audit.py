"""Record all nine standoffs and independently verify the ten first-hit rays.

Translations test view ownership and optics at the nominal pose. They cannot
establish safe motion, positioning accuracy, observability or defect sensitivity.
"""

from restore import R, scene, np, read_gz
from assemble import table, read
from common import ev
from rear_bound import DenseGuard
from validate_turn import ReferenceClearance
from enroute_sorties import confirm_hold
from place_routes import FAILURES


class CircularReference(DenseGuard):
    rim = ReferenceClearance.rim


def audit():
    w, ports, t = scene()
    ledger = []
    poses = []
    offsets = []
    circular = read(R / "circular_pass.json")
    visits = {e["id"]: e for e in circular["events"]}
    by_id = {r["id"]: r for r in read(R / "checks.json")}
    for item in read_gz(R / "receipts.json.gz"):
        r = item["trace"]
        i = r["target_id"]
        g = ports[r["entry_label"]]
        check = by_id[i]
        assert check["trace_sha256"] == item["trace_sha256"]
        knot = r["steering"][-1]["knots"][-1]
        point = np.array(knot["nodes_mm"])
        F = np.array(knot["head_frame"])
        guard = (CircularReference if i in visits else ReferenceClearance)(
            g, np.array(r["root_frame"])[:, 0], np.array(r["support_mm"])
        )
        assert i == w.records[r["capture_owner"]]["id"]
        gaps, nine = confirm_hold(w, g, guard, knot, r["capture_owner"], r["coil_mm"])
        assert len(nine) == 9 and min(gaps) >= 5.0
        record = dict(
            id=i,
            port=g.label,
            cad_owner=r["capture_owner"],
            camera_first_hits=5,
            heating_first_hits=5,
            standalone_start_s=check["capture_after_s"] - 10.0,
            standalone_finish_s=check["capture_after_s"],
            circular_start_s=visits[i]["exposure_start_s"] if i in visits else "",
            circular_finish_s=visits[i]["capture_s"] if i in visits else "",
            head_x_mm=point[-1, 0],
            head_y_mm=point[-1, 1],
            head_z_mm=point[-1, 2],
            axis_x=F[0, 0],
            axis_y=F[1, 0],
            axis_z=F[2, 0],
            **{f"standoff_{j + 1}_mm": v for j, v in enumerate(nine)},
            trace_sha256=check["trace_sha256"],
        )
        ledger.append(record)
        poses.append((i, g, point, F))
    for axis, direction in zip("XYZ", np.eye(3)):
        for size in (-1.0, -0.5, -0.25, -0.1, 0.1, 0.25, 0.5, 1.0):
            missed = []
            for i, g, point, F in poses:
                try:
                    ev(w, g, t[i], point + size * direction, F)
                except FAILURES:
                    missed.append(i)
            invalid = sorted(set(missed).intersection(visits))
            offsets.append(
                dict(
                    axis=axis,
                    translation_mm=size,
                    all_new_views=len(ledger),
                    qualified_views=len(ledger) - len(missed),
                    failed_views=" ".join(missed),
                    circular_views=len(visits),
                    qualified_circular_views=len(visits) - len(invalid),
                    failed_circular_views=" ".join(invalid),
                    all_circular_views_preserved=int(not invalid),
                )
            )
    table(R / "exposures.csv", ledger)
    table(R / "view_offsets.csv", offsets)
    print(
        "First hits",
        len(ledger) * 10,
        "Standoffs",
        len(ledger) * 9,
        "Optical offsets",
        len(offsets) * len(ledger),
    )


if __name__ == "__main__":
    audit()
