"""Constrained full-gravity inverse design for each loaded motion checkpoint."""

from pathlib import Path
import os, sys, time
from bay import scene, read, save, J, np
from cast import make_shapes, standard, bridge, Geometry, feed, optical_test, quick, spin, yaw
from rod_catalog import InspectionPlant, HEAD_COM_MM, FixedWinch, make_record
from scipy.linalg import solve
from scipy.optimize import minimize, root
from scipy.spatial.transform import Rotation
from control_turn import correct
from retrieval import sensitivity, nearest
from active_motion import head_nonlocal_gap
from aperture_motion import corners

L = Path(os.environ["L"])
OUT = Path(__file__).resolve().parent / "results"
OLD = OUT.parent.parent / "wing_oval_20261212" / "results"


def raw(k):
    return dict(np.load(sorted((J / "profiles").glob(k + "*.npz"))[0]))


def rec(plant, z, b, x):
    n, F, bends, q = make_record(plant, z)
    U = b @ F[-1]
    P = x + n @ b.T
    ext = (
        P[-1]
        + np.array([(l, h, w) for l in (0.0, 66.0) for h in (-12.0, 12.0) for w in (-16.0, 16.0)]) @ U.T
    )
    return np.vstack([P, ext]), bends


def change(B, delta):
    return Rotation.from_rotvec(delta * 0.01).as_matrix() @ B


def deriv(plant, z, f, b, H=None, orient=False):
    plant.orient(b)
    if H is None:
        H = plant.hessian(z, f.reshape(3, 4))
    G = plant.control_jacobian(z).T
    if orient:
        g0 = plant.evaluate(z, f.reshape(3, 4))[1]
        D = []
        for r in np.eye(3):
            plant.orient(change(b, 1.0e-4 * r))
            D.append((plant.evaluate(z, f.reshape(3, 4))[1] - g0) / 1.0e-4)
        plant.orient(b)
        G = np.c_[G, np.array(D).T]
    dz = solve(H, -G, assume_a="sym")
    return H, dz


def diff(plant, z, f, b, x, H=None, orient=False):
    H, D = deriv(plant, z, f, b, H, orient)
    p, m = rec(plant, z, b, x)
    eps = 1e-5
    o = np.vstack([np.zeros((12, 3)), np.eye(3)])
    Y = [rec(plant, z + eps * u, change(b, eps * o[j]), x) for j, u in enumerate(D.T)]
    dp = (np.array([i[0] for i in Y]) - p).transpose(1, 2, 0) / eps
    dm = (np.array([i[1] for i in Y]) - m).T / eps
    dp = np.concatenate([dp, np.tile(np.eye(3), (len(dp), 1, 1))], axis=2)
    dm = np.c_[dm, np.zeros((6, 3))]
    return p, m, dp, dm, H, D


def basic(plant, d, i, cap=29.8, m6=26.75, m5=107.0, orient=False):
    b = d["base"]
    x = d["root"][i]
    z = d["z"][i]
    f = d["tension"][i]
    a = time.monotonic()
    p, m, dp, dm, H, D = diff(plant, z, f, b, x, orient=orient)
    N = dp.shape[2]
    print("timing", round(time.monotonic() - a, 3), "peak", f.max().round(2), m[-2:].round(2))
    n = 15 if orient else 12
    lo = np.r_[2.6 - f, np.full(n - 12, -12.0), [-85.0] * 3]
    hi = np.r_[cap - f, np.full(n - 12, 12.0), [85.0] * 3]
    C = np.vstack([-dm[-2:]])
    v = m[-2:] - [m5, m6]
    mask = np.r_[[0.03] * 16, [0.16] * 22, [0.25] * 11, [1.0] * 9]
    R = dp * mask[:, None, None]
    W = np.vstack([R.reshape(-1, N), np.diag(np.r_[np.full(n, 0.2), [0.01] * 3])])
    HH = W.T @ W
    sol = minimize(
        lambda y: (0.5 * y @ HH @ y, HH @ y),
        np.clip(np.zeros(N), lo, hi),
        jac=True,
        method="SLSQP",
        bounds=list(zip(lo, hi)),
        constraints=[dict(type="ineq", fun=lambda y: C @ y - v, jac=lambda y: C)],
        options={"maxiter": 150, "ftol": 1.0e-9},
    )
    y = sol.x
    q = dp @ y
    print(
        i,
        orient,
        sol.success,
        "lin",
        np.linalg.norm(q, axis=1)[[0, 16, 24, 32, 40, 46, 49, 54, 57]].round(1),
        "bends",
        (m + dm @ y)[-2:].round(2),
        "df",
        y.round(2),
    )
    B = change(b, y[12:15]) if orient else b
    plant.orient(B)
    try:
        zh = correct(plant, z + D @ y[:n], f + y[:12], H)
        ph, mh = rec(plant, zh, B, x + y[-3:])
        print(
            "actual",
            np.linalg.norm(ph - p, axis=1)[[0, 16, 24, 32, 40, 46, 49, 54, 57]].round(1),
            mh[-2:].round(2),
        )
    except Exception as ex:
        print(str(ex))


if __name__ == "__main__":
    plant = InspectionPlant(HEAD_COM_MM)
    for k in sys.argv[1:]:
        d = raw(k)
        for i in [0, len(d["z"]) - 1]:
            for o in [False, True]:
                basic(plant, d, i, orient=o)
