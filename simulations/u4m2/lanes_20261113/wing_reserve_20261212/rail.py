"""Search oblique straight releases and axial slide without changing the bay.

For one translation d per unit depth, intersect the projection of every test
sphere with the three recorded rim planes. For plane offset y the untruncated
support in direction n is n.x + y * n.d + r * hypot(1, n.d).
Restrict to motion after time zero. This gives a convex search polygon.
Only a separate complete CAD sweep can accept the resulting diagonal.
"""

from sequence import *
from guards import Scene
from scipy.stats import qmc
from scipy.spatial import ConvexHull
from scipy.optimize import minimize
import kinematics as kin


class Rim:
    def __init__(self, env, n=72):
        self.env = env
        a = env.w.evidence["aperture"]
        ang = np.arange(n) * 2 * np.pi / n
        self.normal = np.c_[np.sin(ang), np.cos(ang)]
        self.planes = []
        for q in [a] + a["inner_rims"]:
            u = np.asarray(q["outline_mm"])
            self.planes.append(
                (np.mean(u[:, 1]), (u[:, ::2] @ self.normal.T).max(axis=0))
            )

    def poly(self, s, slack=0.02):
        xy = np.vstack([s[0][1:], s[1]])
        R = np.r_[np.full(50, 37.0), np.full(8, 5.5)] + slack
        dat = []
        X = xy[:, ::2] @ self.normal.T
        rr = []
        for elevation, K in self.planes:
            yy = xy[:, 1] - elevation
            good = yy + R > 1.0e-8
            if not good.any():
                continue
            dat.append(K - X[good])
            rr.append(np.c_[yy[good], R[good]])
        C = np.vstack(dat)
        y, r = np.vstack(rr).T
        y = y[:, None]
        r = r[:, None]
        Q = np.maximum(r * r - y * y, 0.0)
        if np.any((y <= r) & (C < np.sqrt(Q) - 1.0e-7)):
            return None
        # f(h) = y*h + r*sqrt(1+h*h), increasing on the admissible branch.
        # Use a stable root near a nearly tangential sphere-plane contact.
        k = np.sqrt(np.maximum(C**2 + y**2 - r**2, 0.0))
        bot = y * y - r * r
        v1 = (C * y - r * k) / np.where(abs(bot) > 1.0e-11, bot, 1.0)
        v2 = (C * C - r * r) / np.where(
            abs(C * y + r * k) > 1.0e-11, C * y + r * k, 1.0
        )
        upper = np.where((C * y >= 0.0) | (abs(bot) < 1.0e-11), v2, v1).min(axis=0)
        nodes = np.array([[-3.0, -3.0], [3.0, -3.0], [3.0, 3.0], [-3.0, 3.0]])
        for normal, val in zip(self.normal, upper):
            a = nodes @ normal - val
            if a.max() <= 1.0e-10:
                continue
            if a.min() >= 0.0:
                return None
            out = []
            for j, x in enumerate(nodes):
                if (a[j - 1] > 0.0) != (a[j] > 0.0):
                    out.append(x + (nodes[j - 1] - x) * a[j] / (a[j] - a[j - 1]))
                if a[j] <= 0.0:
                    out.append(x)
            if len(out) < 3:
                return None
            nodes = np.array(out)
        return nodes


def closest(poly, goal):
    nxt = np.roll(poly, -1, axis=0)
    vec = nxt - poly
    if np.all(
        vec[:, 0] * (goal[1] - poly[:, 1])
        >= vec[:, 1] * (goal[0] - poly[:, 0]) - 1.0e-10
    ):
        return np.array(goal)
    t = np.clip(
        ((goal - poly) * vec).sum(axis=1)
        / np.maximum(1.0e-12, (vec * vec).sum(axis=1)),
        0.0,
        1.0,
    )
    val = poly + t[:, None] * vec
    return val[np.linalg.norm(val - goal, axis=1).argmin()]


def rays(rim, s, b, ntry=100, slack=0.045):
    p = rim.poly(s, slack)
    if p is None:
        return
    top = max(s[1][:, 1].max(), s[0][1:, 1].max() + 31.5)
    h = top + 31.08
    if h <= 0.0:
        return
    c = p.mean(axis=0)
    v = -b[::2] / b[1]
    spots = [closest(p, v * t) for t in [0.0, 1.0, 0.10, 0.25, 0.48, 0.60, 0.80]]
    dist = qmc.Sobol(2, seed=115).random_base2(7)
    edge = dist[:, 0] * len(p)
    ix = edge.astype(int)
    u = p[ix] + (edge - ix)[:, None] * (p[(ix + 1) % len(p)] - p[ix])
    u = c + np.sqrt(dist[:, 1:]) * (u - c)
    points = np.vstack([spots, c, p, 0.85 * p + 0.15 * c, u])
    a = h * np.c_[points[:, 0], -np.ones(len(points)), points[:, 1]]
    pos = a - (a @ b)[:, None] * b
    norm = np.linalg.norm(a, axis=1)
    side = np.linalg.norm(pos, axis=1)
    order = []
    for w in (0.0, 0.14, 0.45, 1.0, 3.0):
        order.append((norm + w * side).argsort())
    seen = set()
    for j in np.array(order).T.ravel():
        v = a[j]
        z = tuple(v.round(3))
        if z in seen:
            continue
        seen.add(z)
        yield v
        if len(seen) >= ntry:
            break


def ports(env, rim, job, depth=6, max_ok=4, budget=45, slack=0.06, debug=0):
    e = job["entry"]
    d = profile(e["source"])
    sh = locked_shapes(fake, d)
    top = e.get("access_count", len(sh)) - 1
    rootq = Q(e)
    for i in range(top, max(-1, top - depth - 1), -1):
        s = qs(sh[i], rootq)
        b = yaw(e["rot_deg"]) @ kin.base_at(d, i)[:, 0]
        trials = 0
        ok = 0
        # If an earlier release works, only the prefix of access states is needed.
        for delta in rays(rim, s, b, budget, slack):
            trial = deepcopy(job)
            v = trial["entry"]
            v.pop("q", None)
            v.update(
                mode="steer" if i else "axial",
                access_count=i + 1,
                slide=True,
                port_q=[[0.0] * 4, delta.tolist() + [0.0]],
            )
            trials += 1
            if (s[0][1] - s[0][0] + delta) @ b < 5.0:
                continue
            out = outside_pose(s, v)
            if bridge(env.G, s, out)[0]:
                continue
            ok += 1
            yield trial
            if ok >= max_ok:
                break
        if debug:
            print(job["name"], i, trials, ok, flush=True)


def movement(job):
    d = profile(job["entry"]["source"])
    q = point(job, d)
    n = job["entry"].get("access_count", len(d["z"]))
    v = np.vstack([kin.rear(kin.get(d, i, Q(job["entry"]))) for i in range(n)] + [q[0]])
    return np.linalg.norm(np.diff(v, axis=0), axis=1).sum() * 2


def variations(env, rim, job, depth=5, **kw):
    options = [job] + list(ports(env, rim, job, depth, **kw))
    score = np.array([[duration(t).sum(), movement(t)] for t in options])
    types = np.unique(np.round(score, 3), axis=0, return_index=True)[1]
    print(
        "RAILS",
        job["name"],
        len(types),
        np.round(score[0], 2),
        np.round(score.min(axis=0), 2),
        flush=True,
    )
    return [options[k] for k in sorted(types)]


if __name__ == "__main__":
    env = Scene()
    rim = Rim(env)
    for key in sys.argv[1:]:
        try:
            j = view(int(key) if key.isdigit() else key)
            bank = variations(env, rim, j, debug=True)
            save(H / "grid" / (j["name"] + ".json"), bank)
        except Exception:
            import traceback

            traceback.print_exc()
