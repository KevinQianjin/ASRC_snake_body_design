from shots import *
from refit_loads import standard
import aim_windows as aw


def measure(w, g, t, G, d):
    sh = shapes(g, d)[0]
    head = sh[0][-1]
    F = sh[2].T
    i = t["owner"]
    p = w.centers[5 * i : 5 * i + 5]
    v = (p - head) @ F
    t0 = v.mean(axis=0)
    A = F[:, 0]
    skirt = (aw.GRID * np.r_[0.0, g.probe.span] + aw.FRONT) @ F.T + head
    distance, _ = w.first_hit(skirt, skirt + 70.0 * A)
    flags = Counter()
    ix, c = optical(w, g.probe, t["owner"], head[None], F[None], flags)
    r, a = bridge(G, sh, sh)
    offset = np.array(
        [
            (x, y, z)
            for x in np.arange(-10.0, 10.1, 1.0)
            for y in np.arange(-5.0, 5.1, 1.0)
            for z in np.arange(-10.0, 10.1, 1.0)
        ]
    )
    ix, c = optical(
        w, g.probe, t["owner"], head + offset, np.broadcast_to(F, (len(offset), 3, 3)), Counter()
    )
    vf = Counter()
    sel = None
    for j in sorted(ix, key=lambda i: np.linalg.norm(offset[i]))[:80]:
        a1 = qs(sh, np.r_[offset[j], 0.0])
        rr, _ = bridge(G, a1, a1)
        vf[rr] += 1
        if rr == 0:
            sel = offset[j]
            break
    print(
        "T,rot",
        round(d["tension"][0].max(), 2),
        d["bend"][0][-2:].round(2),
        "A",
        A.round(3),
        "local",
        t0.round(2),
        "g",
        distance.min().round(1),
        distance.max().round(1),
        "hit",
        r,
        "flags",
        len(flags),
        "opt",
        len(ix),
        dict(vf),
        sel,
        flush=True,
    )


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    print(aw.FOCUS_MM, aw.INCIDENCE_DEG, g.probe, aw.TANGENTS, g.probe.effective, g.probe.aperture)
    import sys

    for k in sys.argv[1:]:
        print(k)
        measure(w, g, t[k], G, inputs(k))
        for f in sorted(
            list((L / "profiles").glob(k + "_*.npz")) + list((L / "holds").glob(k + "_*.npz"))
        ):
            if "mirror" in str(f):
                continue
            print(f.stem, end=" ")
            measure(w, g, t[k], G, dict(np.load(f)))
