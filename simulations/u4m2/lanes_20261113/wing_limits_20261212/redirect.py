"""Reoptimize the entire exit with a constant new support inclination selected at capture."""

from refit_loads import *


def refamily(plant, G, w, g, tag, head=1.0, m5=105.0, skip=1, idx=None):
    k = tag[:6]
    v = dict(np.load(L / "holds" / (tag + ".npz")))
    d = inputs(k)
    if len(d["z"]) == 1:
        d = raw(k)
    dest = L / "profiles" / (tag + ".npz")
    b = v["base"]
    q = [{h: z[0] for h, z in v.items() if h not in ["base", "id"]}]
    H = None
    prev = None
    ix = list(range(skip, len(d["z"]) - 1, skip)) + [len(d["z"]) - 1]
    if idx:
        ix = idx
    for i in ix:
        if len(q) % 5 == 0:
            H = None
        geom = critical(G, w, [np.zeros(4)], clear=37.5, extra=0.35)
        r = None
        for retry in range(4):
            try:
                r, H = fit(
                    plant, d, i, b, 30.0, 27.0, m5, head, H, geom if retry < 2 else None, 3 + retry, prev
                )
                if r is not None:
                    break
            except ValueError as e:
                print("retry", k, i, str(e))
            H = None
        if r is None:
            raise ValueError("failed at " + str(i))
        prev = np.r_[r["tension"] - d["tension"][i], r["root"] - d["root"][i]]
        q.append(r)
        vec = stack(q, d, b)
        s = shapes(g, vec)
        v = s[-1]
        sc = bridge(G, v, v)[0]
        rc = bridge(G, s[-2], v)[0]
        print(
            tag,
            i,
            "static",
            sc,
            "sweep",
            rc,
            "bend",
            r["bend"][-2:].round(2),
            "N",
            round(r["tension"].max(), 3),
            "dx",
            prev[-3:].round(1),
        )
        if len(q) % 4 == 0:
            np.savez_compressed(L / "cache" / dest.name, **vec)
    end = feed(s[-1])
    print("end", k, bridge(G, s[-1], end)[0] if end else "short")
    np.savez_compressed(dest, **vec)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("tags", nargs="+")
    p.add_argument("--skip", type=int, default=1)
    p.add_argument("--m5", type=float, default=105.0)
    a = p.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    for k in a.tags:
        try:
            refamily(plant, G, w, g, k, skip=a.skip, m5=a.m5)
        except Exception:
            import traceback

            traceback.print_exc()
