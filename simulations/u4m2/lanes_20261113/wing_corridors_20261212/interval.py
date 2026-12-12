"""Reproduce the specific refused A2-003 interval with the archived winch commands."""

from restore import R, read_gz, np, scene, save
from common import inject, new_model
from native_clearance import NativeClearance
from refined import Refined, refined_body
from unittest.mock import patch
from place_routes import FAILURES
import native_clearance


def detail(exc):
    frame = exc.__traceback__
    found = None
    while frame is not None:
        if frame.tb_frame.f_code.co_name == "split":
            found = frame.tb_frame.f_locals
        frame = frame.tb_next
    if found is None:
        return {}
    out = {}
    for key in (
        "lo",
        "mid",
        "hi",
        "level",
        "err",
        "head_dev",
        "move",
        "minimum",
        "lower",
        "nonlocal_gap",
    ):
        if key in found:
            out[key] = np.asarray(found[key]).tolist()
    return out


def one(w, d, guard, edge, reverse=False):
    m = new_model(guard)
    b = np.asarray(d["base"])
    m.plant.orient(b)
    i = len(d["z"]) - 1 - edge
    j = i - 1
    if reverse:
        i, j = j, i
    keys = []
    for k in (i, j):
        z = np.array(d["z"][k])
        r = np.array(d["rest"][k]).reshape(3, 4)
        f = m.winch.drive.force(z, r / 1000.0)
        stiff = m.winch.drive.stability(z, r / 1000.0, f)
        key, _ = inject(m, b, z, r, stiff)
        keys.append(key)
    out = dict(from_index=i, to_index=j, edge=edge, reverse=reverse)
    try:
        link = m.certify(w, *keys, b, np.array(d["root"][i]), np.array(d["root"][j]), fine=True)
        out.update(status="interval pass", knots=len(link.pieces), lower_mm=list(link.lower_gaps))
    except FAILURES as e:
        out.update(status=str(e), failure=detail(e))
    return out


if __name__ == "__main__":
    w, gs, t = scene()
    d = read_gz(R / "circular_candidate.json.gz")
    g = gs["rib-2"]
    a = np.array(d["base"])[:, 0]
    sup = np.array(d["support"])
    report = []
    for cls in (NativeClearance, Refined):
        guard = cls(g, a, sup)
        for reverse in [False, True]:
            with patch.object(native_clearance, "body_margin", refined_body):
                result = one(w, d, guard, 82, reverse)
            result["rear_evaluator"] = cls.__name__
            report.append(result)
            print(result)
            save(R / "interval_82.json", report)
