"""Distribute the independent rim evaluator over disjoint edge groups.

Use the original complete receipt test once. For each saved edge, rerun both
directions from its endpoint commands in the reference solver. No state is
shared with the planner. A cached or missing block cannot be counted.
"""

from restore import read_gz
from rear_bound import DenseGuard, whole_shaft
from unittest.mock import patch
from native_clearance import NativeClearance
from concurrent.futures import ProcessPoolExecutor
from validate_turn import recheck
import dense_proof as engine


def initialize():
    global saved
    engine.setup()
    saved = read_gz(engine.TRACE)["trace"]


def check_group(segment):
    lo, hi = segment
    entries = [saved["entry"], *saved["steering"]][lo:hi]
    sub = dict(saved, entry=entries[0], steering=entries[1:])
    with (
        patch.object(NativeClearance, "static", DenseGuard.static),
        patch.object(NativeClearance, "rear_gap", whole_shaft),
    ):
        verified = recheck(engine.w, engine.g, sub)
    assert len(verified) == hi - lo
    print("Independent block", lo, hi, "edges", len(verified), flush=True)
    return lo, verified


class IndependentGroups:
    def checked_states(self, base):
        # Let verify_receipts.trace instantiate a new model.
        return None

    def recheck(self, w, g, route):
        assert route == read_gz(engine.TRACE)["trace"]
        groups = [
            (54, 60),
            (60, 66),
            (66, 71),
            (40, 46),
            (46, 54),
            (30, 40),
            (71, 76),
            (76, 83),
            (15, 30),
            (0, 15),
            (83, 91),
            (91, 103),
        ]
        assert sorted(i for a, b in groups for i in range(a, b)) == list(
            range(1 + len(route["steering"]))
        )
        out = {}
        with ProcessPoolExecutor(max_workers=2, initializer=initialize) as pool:
            for lo, block in pool.map(check_group, groups, chunksize=1):
                for ix, row in enumerate(block, lo):
                    assert ix not in out
                    out[ix] = row
        assert len(out) == 1 + len(route["steering"])
        return [out[i] for i in range(len(out))]
