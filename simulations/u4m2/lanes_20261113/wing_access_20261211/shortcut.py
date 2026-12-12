"""Try replacing a failed probe excursion with one shorter command transition.

Do not change either the full-load viewing pose or the initial insertion.
The exact original forward/reverse checks still apply to the whole trajectory.
"""

import numpy as np
from common import J, scene, new_model, inject
from port_study import NativeClearance, save
from place_routes import FAILURES
from active_motion import Rejected


def run():
    w, ports, targets = scene()
    gate = ports["oval"]
    record = []
    for name in ("A1-078_from_A1-078_near_A1-053_13_follow_-1_1_t", "A1-078_near_A1-053_13_follow_t"):
        path = dict(np.load(J / "proposals" / (name + ".npz")))
        b = path["base"]
        roots = path["root"]
        guard = NativeClearance(gate, b[:, 0], path["support"])
        m = new_model(guard)
        m.plant.orient(b)
        keys = {}

        def at(ix):
            if ix not in keys:
                rest = path["rest"][ix]
                f = path["tension"][ix]
                z = path["z"][ix]
                stiff = m.winch.drive.stability(z, rest.reshape(3, 4) / 1000.0, f.reshape(3, 4))
                keys[ix] = inject(m, b, z, rest, stiff)[0]
            return keys[ix]

        for i, j in (
            (16, 13),
            (17, 12),
            (16, 14),
            (15, 13),
            (18, 11),
            (20, 9),
            (21, 8),
            (19, 13),
            (16, 9),
            (15, 8),
            (19, 14),
            (22, 7),
            (24, 5),
            (25, 4),
            (26, 3),
            (27, 1),
        ):
            row = dict(source=name, start=i, end=j)
            record.append(row)
            try:
                a, d = at(i), at(j)
                for u in [0.5, 0.25, 0.75, 0.125, 0.375, 0.625, 0.875]:
                    _, s = m.get(a, d, u)
                    gap = guard.static(
                        w, (1 - u) * roots[i] + u * roots[j] + s.nodes @ b.T, b @ s.frames[-1]
                    )
                    if min(gap) < 5.07:
                        raise Rejected("low static bound")
                print("test", i, j)
                edge = m.certify(w, a, d, b, roots[i], roots[j], fine=True)
                indices = np.r_[np.arange(j + 1), np.arange(i, len(roots))]
                output = {
                    k: (v[indices] if k in ("z", "rest", "depth", "root", "tension") else v)
                    for k, v in path.items()
                }
                row.update(result="proposal", bounds=list(edge.lower_gaps))
                np.savez_compressed(J / "proposals/A1-078_shortcut.npz", **output)
                save(J / "shortcuts.json", record)
                print(row)
                return
            except FAILURES as exc:
                row["result"] = str(exc)
                print(i, j, str(exc))
    save(J / "shortcuts.json", record)


if __name__ == "__main__":
    run()
