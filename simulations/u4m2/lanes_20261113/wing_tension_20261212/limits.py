"""Per-run simulation limits. No actuator, hardware or parent file is changed."""
from restore import J,scene,save,np  # noqa: F401
from pathlib import Path
from contextlib import contextmanager, ExitStack
from unittest.mock import patch
import active_motion,rod_catalog,publish_replay,solve_routes
import verify_receipts
from port_study import digest,read_gz  # noqa: F401

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"results"
PRE=ROOT.parent/"wing_corridors_20261212"/"results"
SOURCE="17bffd992778b813bc5512098c68aeeea28f11ea"

@contextmanager
def limit(cap,free=None):
    modules=(active_motion,rod_catalog,publish_replay,solve_routes,verify_receipts)
    assert 30.<=cap<=40. or cap==np.inf
    assert rod_catalog.ROPE_FLOOR_N==2.5 and rod_catalog.M6_SCREEN_DEG==27.
    with ExitStack() as ctx:
        for m in modules:
            assert m.ROPE_PLANNER_CEILING_N==30.
            ctx.enter_context(patch.object(m,"ROPE_PLANNER_CEILING_N",float(cap)))
        if (FREE_BEND if free is None else free) and np.isposinf(cap):
            for m in (active_motion,rod_catalog,verify_receipts):
                assert m.M6_SCREEN_DEG==27.
                ctx.enter_context(patch.object(m,"M6_SCREEN_DEG",np.inf))
        yield
    assert all(m.M6_SCREEN_DEG==27. for m in (active_motion,rod_catalog,verify_receipts))
    assert all(m.ROPE_PLANNER_CEILING_N==30. for m in modules)


# Simulation only. Explicitly scoped to exploration processes and unlimited force runs.
from os import environ
FREE_BEND=environ.get("ASRC_FREE_M6")=="1"

def released():
    return np.isposinf(rod_catalog.M6_SCREEN_DEG)
