"""Locally refine poses around each fitted equilibrium and prove inserted connections."""

from window import *
from carry import find_port


def group(w, g, t, G, name, power=13, keys=None):
    cfg = read(L / "proposals" / (name + ".json"))
    s = (
        load_profile(name)
        if (L / "profiles" / (name + ".npz")).exists()
        else dict(np.load(L / "proposals" / (name + ".npz")))
    )
    if s["bend"][:, -1].max() > 27.0 or s["tension"].max() > 30.0:
        return
    np.savez_compressed(L / "profiles" / (name + ".npz"), **s)
    shape = shapes(g, s)[0]
    opts = {}
    if keys is None:
        keys = ["A2-%03d" % i for i in range(63, 30, -3)]
    guesses = {k: np.array(v) for k, v in zip(cfg["keys"], cfg["q"])}
    for i in keys:
        aims = []
        for k in sorted(guesses, key=lambda k: abs(int(k[-3:]) - int(i[-3:]))):
            shift = np.array(t[i]["center_mm"]) - t[k]["center_mm"]
            aims.append(guesses[k] + np.r_[shift, 0.0])
        ans = []
        for q in aims:
            v = qs(shape, q)
            if not quick(G, v):
                continue
            c = optical_test(w, g, t[i], v)
            if c is not None:
                ans.append(dict(rot_deg=np.rad2deg(q[3]), shift_mm=q[:3].tolist(), coil_mm=c.tolist()))
        if not ans and len(aims):
            ans = region(
                w, g, G, shape, t[i], aims[:3], power=power, angle=3.0, side=1.6, along=3.0, height=1.8
            )
        if ans:
            opts[i] = ans
            guesses[i] = Q(ans[0])
        print(name, i, len(ans))
        save(L / "grid" / (name + ".json"), opts)
        if len(opts) == 0 and i == "A2-057":
            return
    if opts:
        find_port(G, g, s, name, opts, budget=275)


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for case in sys.argv[1:]:
        group(w, g, t, G, case)
