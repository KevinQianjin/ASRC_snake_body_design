"""Candidate in-bay bridges that avoid repeated withdrawals through the oval."""

from refine_links import *
from sequence import view, profile
from kinematics import *
import kinematics as kin


def pose(src, key):
    if not isinstance(src, int) and (H / "holds" / (src + ".json")).exists():
        r = read(H / "holds" / (src + ".json"))
        assert key not in r["failed"]
        q = np.array(r["q"][r["keys"].index(key)])
        d = dict(np.load(H / "holds" / (src + ".npz")))
        return get(d, 0, q)
    job = view(src)
    d = profile(job["entry"]["source"])
    v = next(v for v in job["path"] if v.get("id") == key)
    return get(d, v.get("idx", 0), v["q"])


def pair(label):
    cases = {
        "joinB": ("p04_middle_e1", "A1-034", "p04_trio_e1", "A1-036"),
        "joinB2": ("p04_middle_e1", "A1-032", "p04_trio_e1", "A1-036"),
        "joinB3": ("p04_middle_e1", "A1-034", "p04_trio_e1", "A1-038"),
        "joinT": ("p12_dual_e1", "A2-021", "p12_next", "A2-024"),
        "joinT2": ("p12_pack_e1", "A2-042", "p12_head", "A2-039"),
        "corner": (8, "A1-079", 9, "A1-001"),
        "corner2": (8, "A1-080", 9, "A1-002"),
        "midT": ("p12_dual_e1", "A2-021", "p12_mid_e1", "A2-024"),
        "midT2": ("p12_pack_e1", "A2-042", "p12_mid_e1", "A2-039"),
        "centreT": ("p12_pack_e1", "A2-042", "p12_dual_e1", "A2-021"),
        "left": (1, "A2-031", 5, "A2-034"),
        "mid": ("p02_new_e1", "A2-029", 6, "A2-032"),
        "right": ("p10_rot_e1", "A1-041", "p11_slim_e1", "A1-043"),
    }
    u, i, v, j = cases[label]
    return pose(u, i), pose(v, j)


def stats(a, b):
    v, w = shape(a), shape(b)
    return dict(
        rear=np.linalg.norm(rear(a) - rear(b)),
        root=np.linalg.norm(a["root"] - b["root"]),
        head=np.linalg.norm(v[0][-1] - w[0][-1]),
        axis=np.rad2deg(np.linalg.norm(so3(a["base"], b["base"]))),
        angle=np.rad2deg(np.linalg.norm(so3(v[2], w[2]))),
        bend=np.max(abs(a["bend"] - b["bend"])),
        tension=np.max(abs(a["tension"] - b["tension"])),
        payout=np.max(abs(a["rest"] - b["rest"])),
        time=link_time(a, b),
    )


def info(env, p, k):
    a, b = pair(k)
    print(
        k,
        "link",
        np.round(list(stats(a, b).values()), 2),
        bridge(env.G, shape(a), shape(b))[0],
        flush=True,
    )
    for t in [0.25, 0.5, 0.75]:
        r = equilibrium(p, a, b, t, strong=False)
        s = shape(r)
        print(
            t,
            "limits",
            np.round([r["tension"].min(), r["tension"].max(), *r["bend"][-2:]], 3),
            "clear",
            distances(env.G, np.vstack([s[0][1:], s[1]])).round(3),
            "pass",
            check(r),
            flush=True,
        )


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for k in sys.argv[1:]:
        try:
            info(env, p, k)
        except Exception:
            traceback.print_exc()
