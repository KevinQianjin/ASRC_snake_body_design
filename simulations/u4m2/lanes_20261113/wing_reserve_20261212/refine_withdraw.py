"""Construct a loaded withdrawal from an exposure. The insertion reverses it.

A moving inclined carriage keeps the external shaft on the root axis.
A pass has one fixed tilt. Gravity is unchanged by rigid yaw about Y.
"""

from train_stations import *
from guards import distances
from connect import Q
from cast import feed, pos
from active_exit import try_exit


def around(q, origin):
    a = q[3] - origin[3]
    return np.r_[q[:3] - yaw(np.rad2deg(a)) @ origin[:3], a]


def pick_anchor(env, job, d, q, warm=""):
    if warm in q:
        return warm
    nearest = Q(job["entry"])
    root = off(nearest) @ d["root"][0] + nearest[:3]
    goal = off(nearest) @ (d["root"][0] + d["base"] @ d["nodes"][0, -1]) + nearest[:3]
    tip = d["root"][0] + d["base"] @ d["nodes"][0, -1]

    def weight(k):
        r = off(q[k])
        x = q[k][:3]
        return np.linalg.norm(r @ tip + x - goal) + 0.5 * np.linalg.norm(
            r @ d["root"][0] + x - root
        )

    return min(q, key=weight)


def world(d, q):
    R = off(q)
    return dict(d, base=R @ d["base"], root=d["root"] @ R.T + q[:3])


def context(env, plant, label, anchor=None, ref=0):
    meta = read(H / "holds" / (label + ".json"))
    j = meta["run"]
    d, q = start_from(env, j, label)
    assert good(d)
    job, old, _ = env.plan(ref or j)
    name = pick_anchor(env, job, old, q, anchor)
    assert name not in meta["failed"], name
    a = q[name]
    new = world(d, a)
    old = world(old, Q(job["entry"]))
    g = env.g
    s = shapes(g, new)[0]
    assert not bridge(env.G, s, s)[0]
    other = {k: around(v, a) for k, v in q.items() if k not in meta["failed"]}
    b = new["base"]
    plant.orient(b)
    one = rebuild(plant, new["z"][0], new["tension"][0], b, new["root"][0])
    base = np.array([np.vstack((v[0][1:], v[1])) for v in shapes(g, old)])
    return name, one, new, other, old, base


def stacked_row(rows, d):
    return stack(rows, d, d["base"])


def within(r):
    return (
        min(r["tension"]) >= 2.5
        and max(r["tension"]) <= 28.0
        and r["bend"][-2] <= 100.0
        and r["bend"][-1] <= 25.0
    )


def anchor_pose(g, r, d):
    return shapes(g, stacked_row([r], d))[0]


def direct(G, s, trial=None, axial=True):
    if axial:
        v = feed(s)
        if v is not None and bridge(G, s, v)[0] == 0:
            return "axial"
    if trial is not None:
        delta = np.asarray(trial)
        h = max(s[0][1:, 1].max() + 31.5, s[1][:, 1].max())
        if delta[1] < -1.0:
            a = delta * (-31.05 - h) / delta[1]
            if not bridge(G, s, pos(s, a))[0]:
                return a.tolist()
    u = try_exit(G, s, 200)
    if u is not None:
        return u.tolist()


def save_exit(env, label, tag, rows, d, other, name, out, meta=None):
    src = label + "_" + tag
    path = H / "profiles" / (src + ".npz")
    v = stacked_row(rows, d)
    assert good(v)
    sh = shapes(env.g, v)
    for i in range(1, len(sh)):
        code = bridge(env.G, sh[i - 1], sh[i])[0]
        assert code == 0, (i, code)
    e = dict(
        id=name,
        mode="steer" if len(rows) > 1 else "axial",
        source=src,
        rot_deg=0.0,
        shift_mm=[0.0, 0.0, 0.0],
    )
    if isinstance(out, str):
        end = feed(sh[-1])
    else:
        e["port_q"] = [[0.0] * 4, np.r_[np.array(out), 0.0].tolist()]
        if len(rows) == 1:
            e["q"] = e.pop("port_q")
            e["mode"] = "fixture"
        end = pos(sh[-1], np.array(out))
    assert max(end[0][1:, 1].max() + 31.5, end[1][:, 1].max()) <= -30.9999
    assert not bridge(env.G, sh[-1], end)[0]
    np.savez_compressed(path, **v)
    save(
        H / "optimized" / (src + ".json"),
        dict(
            label=label,
            anchor=name,
            entry=e,
            other={k: t.tolist() for k, t in other.items()},
            meta=meta,
        ),
    )
    print(
        "EXTERIOR",
        src,
        name,
        len(rows),
        out,
        "force/bends",
        np.round(quality(v), 4),
        flush=True,
    )
    return src


def grad(G, p, dp, plant, z, D, r, caps, bodygap, boxgap):
    A, v = supporting(plant, z, D, r, caps[1:], dp.shape[-1])
    B, u = body(G, p, dp, bodygap, 10.0)
    C, w = probe(G, p, dp, boxgap, 10.0)
    return (
        np.vstack([A, B, C]),
        np.r_[v, u, w],
        np.r_[np.full(len(v), 8.0), np.ones(len(u) + len(w))],
    )


def follow(
    env,
    plant,
    label,
    tag,
    anchor=None,
    skips=4.0,
    limit=64,
    caps=[27.83, 99.8, 24.76],
    low=2.60,
    gap=0.58,
    bias=0.0,
    advance=1.0,
    ref=0,
    debug=True,
    hard=None,
):
    name, first, d, q, old, base = context(env, plant, label, anchor, ref)
    b = d["base"]
    G = env.G
    sh = shapes(env.g, d)[0]
    seed = H / "cache" / (label + "_" + tag + ".npz")
    print(
        label,
        tag,
        "starting at",
        name,
        "axis",
        b[:, 0].round(3),
        "body and probe spares",
        distances(G, np.vstack([sh[0][1:], sh[1]])).round(3),
    )
    r = first
    p0 = np.vstack([sh[0][1:], sh[1]])
    rows = [r]
    previous = env.plan(ref or read(H / "holds" / (label + ".json"))["run"])[0]
    trial = previous["entry"].get("port_q", [[0] * 4, [0] * 4])[-1][:3]
    pshift = p0 - base[0]
    cap, m5, m6 = caps
    oldindex = 0.0
    linear = 0
    elapsed = time.monotonic()
    Hess = None
    bad = 0
    for step in range(limit + 1):
        out = direct(G, sh, trial)
        if out is not None:
            return save_exit(
                env,
                label,
                tag,
                rows,
                d,
                q,
                name,
                out,
                dict(caps=caps, low=low, reserve=gap, reference=ref),
            )
        if step >= limit:
            break
        if step % 3 == 0 or bad:
            Hess = None
        z = r["z"]
        f = r["tension"]
        x = r["root"]
        p, m, dp, dm, Hess, D = diff(plant, z, f, b, x, Hess)
        # Progress in the guide trajectory is adaptive. Extra knots continue
        # along the inclined axis when the historical exit is still obstructed.
        j = min(len(base) - 1, oldindex + skips)
        k = int(j)
        goal = (1.0 - (j - k)) * base[k] + (j - k) * base[min(len(base) - 1, k + 1)]
        u = j / max(1, len(base) - 1)
        goal = goal + pshift * max(0.0, 1 - u * advance)
        if j >= len(base) - 1 and oldindex >= len(base) - 1 - 0.01:
            linear += 1
            goal -= b[:, 0] * min(80.0, linear * 6.0)
            goal[-14:, 1] += bias
        elif bias:
            goal[-14:, 1] += bias * np.sin(u * np.pi)
        # The objective follows a known exit corridor. Loads and poses
        # are solved afresh, with a penalty on abrupt rope changes.
        mask = np.r_[[0.087] * 15, [0.12] * 19, [0.145] * 15, [0.20] * 9]
        reg = np.r_[np.full(12, 0.24), [0.1] * 3]
        W = np.vstack([(dp * mask[:, None, None]).reshape(-1, 15), np.diag(reg)])
        e = np.r_[((p - goal) * mask[:, None]).ravel(), np.zeros(15)]
        C, g, w = grad(G, p, dp, plant, z, D, m, caps, gap, gap)
        lo = np.r_[np.maximum(-5.5, low - f), [-22.0] * 3]
        hi = np.r_[np.minimum(5.5, cap - f), [22.0] * 3]
        y = bounded_fit(W, e, lo, hi, C, -g, 35 * w)
        dl = np.linalg.norm(dp @ y, axis=1).max()
        alpha = min(1.0, 13.0 / max(1.0e-8, dl))
        ok = False
        for trialstep in [1.0, 0.73, 0.49, 0.29, 0.16, 0.085, 0.035]:
            scale = trialstep * alpha
            stepv = y * scale
            ft = f + stepv[:12]
            zt = correct(plant, z + D @ stepv[:12], ft, Hess)
            if zt is None:
                continue
            try:
                new = rebuild(plant, zt, ft, b, x + stepv[12:])
            except AssertionError:
                continue
            if not within(new):
                continue
            if hard is not None and (
                max(ft) > hard[0]
                or new["bend"][-2] > hard[1]
                or new["bend"][-1] > hard[2]
            ):
                continue
            nextp = anchor_pose(env.g, new, d)
            # Keep the local predictor reliable even through sharp turns.
            err = np.max(
                np.linalg.norm(
                    np.vstack((nextp[0][1:], nextp[1])) - p - dp @ stepv, axis=1
                )
            )
            if err > 2.4 and scale > 0.1:
                continue
            rc = bridge(G, sh, nextp)[0]
            if rc != 0:
                continue
            ok = True
            break
        if not ok:
            bad += 1
            print(
                label,
                "blocked",
                step,
                "at",
                round(oldindex, 2),
                "local",
                distances(G, p).round(3),
            )
            if bad > 1:
                break
            continue
        bad = 0
        if dl * scale < 0.03 and linear > 2:
            break
        sh = nextp
        r = new
        rows.append(r)
        oldindex = min(len(base) - 1, oldindex + skips * max(0.22, scale))
        if step % 5 == 0 or step + 1 == limit:
            np.savez_compressed(seed, **stacked_row(rows, d))
        if debug:
            print(
                label,
                step,
                round(oldindex, 2),
                "step",
                round(scale, 2),
                "angles",
                new["bend"][-2:].round(2),
                "head",
                sh[0][-1].round(2),
                "max",
                round(ft.max(), 2),
                round(time.monotonic() - elapsed, 1),
            )
    np.savez_compressed(seed, **stacked_row(rows, d))
    print("No exit", label, tag, name, len(rows))
    return None


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("labels", nargs="+")
    parser.add_argument("--tag", default="e1")
    parser.add_argument("--anchor")
    parser.add_argument("--ref", type=int, default=0)
    parser.add_argument("--skip", type=float, default=4.0)
    parser.add_argument("--limit", type=int, default=52)
    parser.add_argument("--gap", type=float, default=0.6)
    parser.add_argument("--caps", nargs=3, type=float, default=[27.83, 99.8, 24.76])
    parser.add_argument("--low", type=float, default=2.6)
    parser.add_argument("--bias", type=float, default=0.0)
    parser.add_argument("--advance", type=float, default=1.0)
    a = parser.parse_args()
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for label in a.labels:
        try:
            follow(
                env,
                p,
                label,
                a.tag,
                a.anchor,
                a.skip,
                a.limit,
                a.caps,
                a.low,
                a.gap,
                a.bias,
                a.advance,
                a.ref,
            )
        except Exception:
            traceback.print_exc()


if __name__ == "__main__":
    cli()
