"""Extra translation/yaw fixture envelope. Preserve one loaded shape in a gravity frame."""

from bay import J, OUT, scene, save, read, np
import ctypes as c, argparse, time
from aperture_motion import corners
from active_motion import head_nonlocal_gap
from collections import Counter
from aim_windows import optical
from rod_catalog import yaw_matrix
from scipy.spatial.transform import Rotation

I = c.c_int
P = c.c_void_p
D = c.c_double
lib = c.CDLL(str(J / "swept.so"))
for f, ret, types in [
    ("create_bay", P, [P, I]),
    ("query", None, [P, P, I, P]),
    ("search", I, [P, P, P, P, I, I, D, P, P]),
    ("proof", I, [P, P, P, P, P, I, D, P]),
    ("sweep", D, [P, P, P, I, D]),
    ("hits", I, [P, P, I, P, D]),
]:
    fn = getattr(lib, f)
    fn.restype = ret
    fn.argtypes = types


def ptr(a):
    return a.ctypes.data


def dbl(a):
    return np.ascontiguousarray(a, dtype=np.float64)


class Geometry:
    def __init__(self, w):
        tri = dbl(w.tri)
        self.geo = lib.create_bay(ptr(tri), len(tri))

    def distance(self, p):
        v = dbl(p).reshape(-1, 3)
        a = np.empty(len(v))
        lib.query(self.geo, ptr(v), len(v), ptr(a))
        return a

    def proof(self, shape, q, margin=5.0):
        q = dbl(q)
        assert q.shape[1] == 4 and len(q) > 1 and np.isfinite(q).all()
        gaps = np.zeros((len(q) - 1, 3))
        rc = lib.proof(self.geo, *map(ptr, shape), ptr(q), len(q), margin, ptr(gaps))
        return rc, gaps

    def densify(self, shape, q, margin=5.0):
        trac = dbl(q)
        for _ in range(12):
            rc, gaps = self.proof(shape, trac, margin)
            if rc == 0:
                return trac, gaps
            if rc < 0:
                break
            failed = []
            for k in range(len(trac) - 1):
                if self.proof(shape, trac[k : k + 2], margin)[0] != 0:
                    failed.append(k + 1)
            if len(failed) > 64:
                return None, None
            trac = np.insert(trac, failed, [(trac[i - 1] + trac[i]) / 2 for i in failed], axis=0)
        return None, None

    def find(self, shape, budget, seed, margin=5.0):
        out = np.zeros((512, 4))
        stat = np.zeros(3, dtype=np.int32)
        rc = lib.search(self.geo, *map(ptr, shape), seed, budget, margin, ptr(out), ptr(stat))
        if rc > 0:
            q, gaps = self.densify(shape, out[:rc], margin)
            if q is not None:
                return q, gaps, stat
        return None, None, stat


def make(w, g, t, d, rot=np.eye(3), offset=np.zeros(3)):
    b = rot @ d["base"]
    x = rot @ d["root"] + offset
    n = x + d["nodes"] @ b.T
    F = b @ d["frames"][-1]
    assert b[1, 0] > 0 and g.label == "oval"
    if head_nonlocal_gap(d["nodes"], d["frames"][-1]) < 0:
        return
    if not g.keeps_inboard(n[-1], F):
        return
    ids, coil = optical(w, g.probe, t["owner"], n[-1:], F[None], Counter())
    if len(ids) == 0:
        return
    shape = [dbl(np.vstack([x - 1020 * b[:, 0], n])), dbl(corners(g.probe, n[-1], F)), dbl(F.T)]
    assert [p.shape for p in shape] == [(51, 3), (8, 3), (3, 3)]
    return shape, coil[0]


def out_path(key):
    return J / "assisted" / (key + ".json")


def keep(key, src, rot, offset, q, gaps, coil, stat):
    save(
        out_path(key),
        dict(
            id=key,
            source=src,
            R=rot.tolist(),
            shift_mm=offset.tolist(),
            q=q.tolist(),
            gaps_mm=gaps.tolist(),
            coil_mm=coil.tolist(),
            iterations=stat.tolist(),
        ),
    )


def run():
    a = argparse.ArgumentParser()
    a.add_argument("--budget", type=int, default=180)
    a.add_argument("--watch", action="store_true")
    a.add_argument("--seed", type=int, default=700)
    a.add_argument("ids", nargs="*")
    opts = a.parse_args()
    w, ports, t = scene()
    g = ports["oval"]
    geom = Geometry(w)
    q = np.random.default_rng(8).uniform([-255, -60, -305], [258, 310, 279], size=(650, 3))
    err = np.max(abs(geom.distance(q) - w.point_gap(q)))
    print("BVH error", err)
    assert err < 1e-7
    (J / "assisted").mkdir(exist_ok=True)
    while True:
        fs = sorted((J / "holds").glob("*.npz"), key=lambda p: (int(p.stem[3:6]), p.stem))
        for file in fs:
            key = file.stem[:6]
            if opts.ids and key not in opts.ids:
                continue
            log = J / "logs" / (file.stem + f"_motion{opts.budget}_r{opts.seed}.json")
            if out_path(key).exists() or log.exists():
                continue
            d = dict(np.load(file))
            v = make(w, g, t[key], d)
            if v is None:
                save(log, dict(id=key, reason="self or optical"))
                continue
            shape, coil = v
            a = time.monotonic()
            q, gaps, stat = geom.find(shape, opts.budget, t[key]["owner"] + opts.seed)
            dt = time.monotonic() - a
            if q is not None:
                keep(key, file.stem, np.eye(3), np.zeros(3), q, gaps, coil, stat)
            save(
                log,
                dict(id=key, steps=len(q) if q is not None else 0, search=stat.tolist(), elapsed_s=dt),
            )
            print(key, len(q) if q is not None else 0, stat.tolist(), round(dt, 3), flush=True)
        if not opts.watch or len(list((J / "free").glob("*s0m1.json"))) >= 168:
            break
        time.sleep(4)


if __name__ == "__main__":
    run()
