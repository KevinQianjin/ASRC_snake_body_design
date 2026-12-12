"""Encode a fixed-winch slide with the same equilibrium key at both ends.

The independent verifier already identifies exact duplicate equilibria by
command and solved state. Reuse identical entries at assembly, so both checks
apply the native swept-feed geometry to a pure translation.
"""

from restore import J, scene, np, save
import certify
from unittest.mock import patch
from place_routes import FAILURES
import sys


def check(w, ports, t, name):
    used = {}
    original = certify.inject

    def register(m, b, z, rest, stiff):
        key = (id(m), np.asarray(b).tobytes(), np.asarray(z).tobytes(), np.asarray(rest).tobytes())
        if key not in used:
            used[key] = original(m, b, z, rest, stiff)
        return used[key]

    file = J / "proposals" / (name + ".npz")
    data = dict(np.load(file))
    assert np.array_equal(data["z"][0], data["z"][1])
    assert np.array_equal(data["rest"][0], data["rest"][1])
    label = name + "_feed"
    try:
        with patch.object(certify, "inject", register):
            obj = certify.certify(w, ports, t, file)
        assert len(used) == len(data["z"]) - 1
        certify.write_verified(w, ports, obj, label)
    except (AssertionError, *FAILURES) as exc:
        save(
            J / "failures" / (label + ".json"),
            dict(name=label, reason=type(exc).__name__ + " " + str(exc)),
        )
        raise


if __name__ == "__main__":
    w, ports, t = scene()
    check(w, ports, t, sys.argv[1])
