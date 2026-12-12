"""Screen a fixed support length then run full, independent verification."""

import sys
import traceback
from common import J, scene
from balance_support import balance
from certify import certify, write_verified
from place_routes import FAILURES
from port_study import save

if __name__ == "__main__":
    w, ports, t = scene()
    for name in sys.argv[1:]:
        try:
            balance(w, ports, name)
            label = name + "_s"
            item = certify(w, ports, t, J / "proposals" / (label + ".npz"))
            write_verified(w, ports, item, label)
        except (AssertionError, *FAILURES) as exc:
            traceback.print_exc()
            save(
                J / "failures" / (name + "_s.json"),
                dict(name=name + "_s", reason=type(exc).__name__ + " " + str(exc)),
            )
