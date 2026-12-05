"""Checks for redistribute.py: archived equilibrium is a fixed point; the analytic fixed-winch sensitivity
dz/dR and dT/dR match central finite differences of re-equilibrated states."""
import sys, unittest
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import redistribute as RD  # noqa: E402


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rod, _ = RD.plant(); cls.drive = RD.FeedbackDrive(cls.rod, 1., 1.)
        d = np.load(RD.SRC / "controller_states.npz")
        cls.z = d["motion_z"][1843]; cls.R = d["motion_rest_m"][1843]; cls.T = d["motion_tensions_N"][1843]

    def test_archived_fixed_point(self):
        z, r, it = RD.equilibrate(self.rod, self.drive, self.z, self.R)
        self.assertIsNotNone(z); self.assertLess(r, 1e-9)
        self.assertLess(np.abs(z - self.z).max(), 1e-8)
        self.assertLess(np.abs(self.drive.force(z, self.R).ravel() - self.T.ravel()).max(), 1e-6)

    def test_sensitivity_fd(self):
        f0, G, dT, dZ, T = RD.sensitivities(self.rod, self.drive, self.z, self.R)
        for i in (0, 5, 10):
            h = 2e-6; e = np.zeros(12); e[i] = h
            zp = RD.equilibrate(self.rod, self.drive, self.z, self.R + e.reshape(3, 4))[0]
            zm = RD.equilibrate(self.rod, self.drive, self.z, self.R - e.reshape(3, 4))[0]
            fd = (zp - zm) / (2 * h)
            self.assertLess(np.abs(fd - dZ[:, i]).max() / max(np.abs(dZ[:, i]).max(), 1e-9), 2e-3)
            tfd = (self.drive.force(zp, self.R + e.reshape(3, 4)) - self.drive.force(zm, self.R - e.reshape(3, 4))).ravel() / (2 * h)
            self.assertLess(np.abs(tfd - dT[:, i]).max() / np.abs(dT[:, i]).max(), 2e-3)
            ffd = (RD.feats(self.rod, zp) - RD.feats(self.rod, zm)) / (2 * h)
            self.assertLess(np.abs(ffd - G[:, i]).max() / max(np.abs(G[:, i]).max(), 1e-9), 5e-3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
