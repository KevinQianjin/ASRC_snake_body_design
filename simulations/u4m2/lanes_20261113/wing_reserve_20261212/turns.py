"""Vector rotation linearization and confidence-region cuts for compound bends."""

from scipy.spatial.transform import Rotation
import numpy as np


def rotations(plant, z, D):
    delta = 1.0e-5
    allz = np.vstack([z, z + delta * D.T])
    q = (allz / plant.scale).reshape(len(allz), 6, plant.sub, 4)
    v = q[:, -2:, :, [0, 2, 1]] * [1.0, -1.0, 1.0]
    R = (
        Rotation.from_rotvec(v.reshape(-1, 3))
        .as_matrix()
        .reshape(len(allz), 2, plant.sub, 3, 3)
    )
    a = R[:, :, 0]
    for j in range(1, plant.sub):
        a = a @ R[:, :, j]
    vec = (
        Rotation.from_matrix(a.reshape(-1, 3, 3)).as_rotvec().reshape(len(allz), 2, 3)
        * 180
        / np.pi
    )
    return vec[0], ((vec[1:] - vec[0]) / delta).transpose(1, 2, 0)


def supporting(plant, z, D, actual, limits, nvar):
    r, J = rotations(plant, z, D)
    np.testing.assert_allclose(
        np.linalg.norm(r, axis=1), actual[-2:], atol=2.0e-6, rtol=0.0
    )
    matrices, values = [], []
    for k, (q, deriv) in enumerate(zip(r, J)):
        o = q / np.linalg.norm(q)
        x = np.cross(o, np.eye(3)[abs(o).argmin()])
        x /= np.linalg.norm(x)
        y = np.cross(o, x)
        # A shell of cuts captures the changing bend axis during a large step.
        angles = np.arange(12) * np.pi / 6
        tang = x * np.cos(angles)[:, None] + y * np.sin(angles)[:, None]
        dirs = np.vstack(
            [o]
            + [
                o * np.cos(theta) + tang * np.sin(theta)
                for theta in (0.07, 0.17, 0.36, 0.70)
            ]
        )
        data = np.zeros((len(dirs), nvar))
        data[:, : D.shape[1]] = -dirs @ deriv
        matrices.append(data)
        values.append(limits[k] - dirs @ q)
    return np.vstack(matrices), np.concatenate(values)
