"""Numerical checks for geometry and gravity derivatives used in proposal generation."""

from train_stations import *
from guards import *


def check(env, plant, j):
    job, d, stops = env.plan(j)
    b = d["base"]
    z = d["z"][0]
    x = d["root"][0]
    f = d["tension"][0]
    p, r, dp, dr, Hess, D = diff(plant, z, f, b, x, None, True)
    rnd = np.random.default_rng(900 + j)
    vec = rnd.normal(size=15)
    a = vec[:12]

    # Use a small perturbation with equilibrium correction on both sides.
    def displaced(v):
        b1 = change(b, vec[12:] * v)
        plant.orient(b1)
        z1 = correct(plant, z + (D @ vec) * v, f + a * v, Hess)
        return rec(plant, z1, b1, x)

    step = 5.0e-5
    p1, r1 = displaced(step)
    p2, r2 = displaced(-step)
    test1 = np.max(abs((p1 - p2) / (2 * step) - dp[:, :, :15] @ vec))
    test2 = np.max(abs((r1 - r2) / (2 * step) - dr[:, :15] @ vec))
    key = next(iter(stops))
    q = stops[key]
    R = off(q)
    y = p @ R.T + q[:3]
    v = rnd.normal(size=(3,))
    W = Rotation.from_rotvec(v * 1e-4).as_matrix()
    # Rotate a rigid tool about the tip, with known translational axes.
    k = rnd.normal(size=3)

    def test3d(t):
        return (
            (y - y[49]) @ Rotation.from_rotvec(t * v * 0.03).as_matrix().T
            + y[49]
            + k * t
        )

    delta = 1.0e-4
    dz = ((test3d(delta) - test3d(-delta)) / (2 * delta))[:, :, None]

    def g(z):
        return optics(env.w, env.g, env.t[key], z, dz, 0.0, 1.0e6)

    grad, ref = g(y)
    # Use a longer range for the first-hit checks due to single precision in ray casting.
    step3 = 0.001
    a0, b0 = g(test3d(step3))[1], g(test3d(-step3))[1]
    diffview = abs((a0 - b0) / (2 * step3) - grad[:, 0])
    head = box(env.G, y, 12.0)
    first = head[:, 0].argmin()
    gprobe = head[first, 1:] @ np.r_[dz[50:, :, 0].mean(axis=0), 0.03 * v]
    val = lambda h: box(env.G, test3d(h), 12.0)[:, 0].min()
    diffprobe = abs(gprobe - (val(delta) - val(-delta)) / (2 * delta))
    print(
        "Run",
        j,
        "max abs derivative differences",
        np.array([test1, test2, diffview[:18].max(), diffview[18:].max(), diffprobe]),
    )
    assert (
        test1 < 0.015
        and test2 < 0.015
        and diffview[18:].max() < 0.0001
        and diffprobe < 0.02
    )


if __name__ == "__main__":
    env = Scene()
    plant = InspectionPlant(HEAD_COM_MM)
    for j in (11, 4, 12, 14, 2, 7):
        check(env, plant, j)
