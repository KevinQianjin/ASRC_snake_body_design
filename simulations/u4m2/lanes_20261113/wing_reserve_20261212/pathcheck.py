"""Exercise the connections between camera stations independently of the entrance."""

from refine_withdraw import *
from connect import path
from fast_port import distance
from guards import distances


def load_pass(env, label):
    meta = read(H / "optimized" / (label + ".json"))
    d = dict(np.load(H / "profiles" / (label + ".npz")))
    s = shapes(env.g, d)[0]
    q = {k: np.array(v) for k, v in meta["other"].items()}
    if not meta.get("travel_only"):
        assert not verify(env, d, q)[0]
    return s, q, meta, d


def check(env, label):
    G = env.G
    s, q, meta, d = load_pass(env, label)
    xyz = np.array([qs(s, v)[0][0] for v in q.values()])
    print(label, "spans", np.ptp(xyz, axis=0).round(2), "traces", len(q))
    t0 = time.monotonic()
    delta = 1 if list(q)[0].startswith("A1-") else -1
    keys = sorted(q, key=lambda i: env.t[i]["center_mm"][2])
    for k in keys:
        v = q[k]
        a = qs(s, v)
        gap = distances(G, np.vstack([a[0][1:], a[1]]))
        g = gap.copy()
        count = 0
        for val in [0.2, 0.5, 1.0, 2.5]:
            t = v.copy()
            t[1] += val * delta
            b = qs(s, t)
            gt = distances(G, np.vstack([b[0][1:], b[1]]))
            if min(gt) > 0:
                count += 1
                if gt.min() > g.min():
                    g = gt
        print(k, "xyz", v.round(3), "spare", gap.round(3), "lifted", g.round(3), count)
    for k, l in zip(keys, keys[1:]):
        a, b = q[k], q[l]
        t1 = time.monotonic()
        x = G.proof(s, [a, b])[0]
        print(k, l, "straight", x, round(time.monotonic() - t1, 3))
    print("Elapsed", time.monotonic() - t0)


if __name__ == "__main__":
    env = Scene()
    for label in sys.argv[1:]:
        check(env, label)
