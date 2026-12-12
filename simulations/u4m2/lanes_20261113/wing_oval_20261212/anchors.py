"""Find full insertion paths for lower-panel sweeps, even with no camera at the endpoint."""

from curl import masters, scene, J, np, Geometry, quick, spin, check, yaw, save, feed, bridge
from bay import read


def key(name, side):
    return name + ("_R" if side > 0 else "_L")


def scan(G, name, stack, side):
    dest = J / "roots" / (key(name, side) + ".json")
    if dest.exists():
        return
    options = []
    for file in sorted((J / "curl").glob("*.json")):
        d = read(file)
        if d["source"] == name and (d["rot_deg"] > 90) == (side > 0):
            options.append((d["rot_deg"], np.array(d["shift_mm"])))
    turn = 180 if side > 0 else 0
    dx = 5.8 if side > 0 else 0
    for y in [0, 0.35, -0.35, 0.6, -0.6]:
        for z in [0, -12, 12, -24, 24, -38, 38, -50, 50]:
            for x in [0, 1, -1, 2, -2, 3, -3, 4, -4]:
                options.append((turn, np.array([dx + x, y, z])))
    rng = np.random.default_rng(76)
    for _ in range(850):
        a = rng.uniform(-4, 4)
        b = yaw(turn + a)
        c = stack[0][0][-1]
        options.append(
            (
                turn + a,
                np.array([dx, 0, 0]) + rng.uniform([-6, -0.9, -55], [6, 0.9, 55]) + (yaw(turn) - b) @ c,
            )
        )
    why = {}
    for ix, (ang, d) in enumerate(options):
        R = yaw(ang)
        s = spin(stack[0], R, d)
        if not quick(G, s):
            continue
        last = spin(stack[-1], R, d)
        exit = feed(last)
        if exit is None or bridge(G, last, exit)[0]:
            continue
        l = spin(stack[min(28, len(stack) - 1)], R, d)
        if not quick(G, l):
            continue
        ans = check(G, [spin(f, R, d) for f in stack])
        why[ans] = why.get(ans, 0) + 1
        if ans == "ok":
            print("root", name, side, ix, ang, d)
            save(dest, dict(source=name, side=side, rot_deg=ang, shift_mm=d.tolist()))
            return
    print("root failed", name, side, why)


if __name__ == "__main__":
    (J / "roots").mkdir(exist_ok=True)
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name, c, s in masters(w, g, t, G):
        for side in [-1, 1]:
            scan(G, name, s, side)
