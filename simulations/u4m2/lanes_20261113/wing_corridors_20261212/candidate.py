"""Attempt an additional exploratory 32-subdivision test without releasing a route.

The four-subdivision decision remains in the normal result. Keep every dense
experiment separate and always document the original failure.
"""

from restore import J, R, np, scene, save
from place_routes import FAILURES
from native_clearance import NativeClearance
from refined import refined_body
from unittest.mock import patch
import native_clearance, certify, traceback
from retrieval import InspectionPlant, HEAD_COM_MM, local
from aperture_motion import body_margin
from assemble import table
import sys


def attempt(w, ports, t, name):
    raw = J / "proposals" / (name + ".npz")
    data = dict(np.load(raw))
    b = data["base"]
    i = str(data["id"])
    g = ports[str(data["port"])]
    guard = NativeClearance(g, b[:, 0], data["support"])
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    counts = []
    out = dict(
        id=i, proposal=name, port=g.label, total=len(data["z"]), status="exploratory", credited=False
    )
    for j in reversed(range(len(data["z"]))):
        n, m, F = local(plant, data["z"][j], g)
        x = data["root"][j] + n[:50] @ b.T
        row = dict(
            index=j,
            depth_mm=data["depth"][j],
            M6_deg=m,
            original_body_mm=body_margin(w, x),
            refined_body_mm=refined_body(w, x),
        )
        for method, fn in [("original", body_margin), ("dense", refined_body)]:
            try:
                with patch.object(native_clearance, "body_margin", fn):
                    margins = guard.static(w, x, b @ F)
                row[method] = "pass" if min(margins) >= 5.0 else "subthreshold"
            except FAILURES as exc:
                row[method] = str(exc)
        counts.append(row)
    table(R / "circular_candidate.csv", counts)
    save(R / "circular_candidate.json.gz", {k: v.tolist() for k, v in data.items()})
    out.update(
        original_static_passes=sum(r["original"] == "pass" for r in counts),
        refined_static_passes=sum(r["dense"] == "pass" for r in counts),
        capture_extension_mm=float((data["root"][0] - data["support"]) @ b[:, 0]),
    )
    print(out)
    out["status"] = "static checks complete"
    save(R / "candidate_check.json", out)
    if out["refined_static_passes"] != len(counts):
        return
    try:
        # Tighten only the conservative segment integration in both evaluators.
        with patch.object(native_clearance, "body_margin", refined_body):
            obj = certify.certify(w, ports, t, raw)
            save(R / "exploratory_receipt.json.gz", obj)
            check = certify.verify(w, ports, obj)
            save(R / "exploratory_check.json", check)
            out["status"] = "independent refined-model replay passed"
    except (AssertionError, *FAILURES) as e:
        out["status"] = "refined replay rejected"
        out["reason"] = type(e).__name__ + " " + str(e)
        traceback.print_exc()
    save(R / "candidate_check.json", out)
    print(out)


if __name__ == "__main__":
    w, ports, t = scene()
    attempt(w, ports, t, sys.argv[1])
