"""Checks for edge_contact.py: distance function, contact gradient vs finite-difference energy, Jacobian."""
import numpy as np
import edge_contact as EC

CN = EC.CN
rng = np.random.default_rng(0)


def test_distance():
    q = np.array([[3.0, 0, 0], [0, 4.0, 1.0], [3.0, 0, 3.0], [5.0, 0, 3.0]])
    d, _ = EC.ring_distance(q, 1.525, 0.0)
    assert np.allclose(d, [1.2, 0.2, np.hypot(1.2, 1.475), 1.475])
    d2, _ = EC.ring_distance(q, 1.525, 0.5)
    assert d2[0] == d[0] and d2[2] > d[2]   # wall unchanged, edge farther away with a fillet
    for re_ in (0.0, 0.5):
        p = rng.normal(size=(200, 3)) * [2, 2, 3]
        d, g = EC.ring_distance(p, 1.525, re_)
        e = 1e-7
        for c in range(3):
            dp = p.copy(); dp[:, c] += e
            fd = (EC.ring_distance(dp, 1.525, re_)[0] - d) / e
            ok = np.hypot(p[:, 0], p[:, 1]) < EC.R_BORE   # outside the solid
            assert np.allclose(fd[ok], g[ok, c], atol=1e-5)


def test_contact_gradient():
    Kl, rz, S = EC.load("M5")
    m = EC.EdgeContactModel(Kl, rz, h=1.0, r_edge=0.25)
    om = S["end_rotvec"][895]
    x = m.initial_guess(om)
    x[:m.n_body] = rng.normal(size=m.n_body) * 0.05
    R1 = CN.exp_so3(om)

    def energy(x):
        Rs, ps, _ = m.unpack_body(x[:m.n_body], R1)
        rn = m.rod_nodes(x, R1)
        return sum((m.w * 0.5 * m.k_l * np.minimum(gN, 0) ** 2).sum() for gN, _, _ in m.contact_terms(rn, Rs, ps))

    def cgrad(x):
        Rs, ps, _ = m.unpack_body(x[:m.n_body], R1)
        gb_c, gr_c = m.grad_rod_only(x, R1, Rs, ps, True)
        gb_0, gr_0 = m.grad_rod_only(x, R1, Rs, ps, False)
        return np.r_[gb_c - gb_0, gr_c - gr_0]
    assert energy(x) > 0, "test pose must be in contact"
    g = cgrad(x)
    idx = list(range(36)) + list(m.n_body + rng.choice(3 * m.nv, 40, replace=False))
    e = 1e-6
    for i in idx:
        xp, xm = x.copy(), x.copy(); xp[i] += e; xm[i] -= e
        fd = (energy(xp) - energy(xm)) / (2 * e)
        assert abs(fd - g[i]) < 1e-4 * max(1.0, abs(fd)), (i, fd, g[i])


def test_energy_gradient():
    """Full gradient (body + rod + contact) equals d(total potential)/dx (Armijo merit consistency)."""
    Kl, rz, S = EC.load("M5")
    m = EC.EdgeContactModel(Kl, rz, h=1.0, r_edge=0.0)
    om = S["end_rotvec"][895]; Wm, Wp = S["station_wrench"][895]
    x = m.initial_guess(om); x[:m.n_body] = rng.normal(size=m.n_body) * 0.05
    R1 = CN.exp_so3(om)
    g = m.grad(x, R1, Wm, Wp, True, False)
    e = 1e-5
    for i in list(range(m.n_body)) + list(m.n_body + rng.choice(3 * m.nv, 30, replace=False)):
        xp, xm = x.copy(), x.copy(); xp[i] += e; xm[i] -= e
        fd = (m.energy(xp, R1, Wm, Wp) - m.energy(xm, R1, Wm, Wp)) / (2 * e)
        assert abs(fd - g[i]) < 2e-3 * max(1.0, abs(fd)), (i, fd, g[i])


if __name__ == "__main__":
    test_distance(); test_contact_gradient(); test_energy_gradient(); print("all edge-contact checks passed")
