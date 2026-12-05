"""Per-module frame bend envelope over the archived 3,405-state 500 g mission (baseline for the redistributed U bends)."""
import gzip, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from redistribute import plant, SRC  # noqa: E402
rod, _ = plant()
zs = np.load(SRC / "controller_states.npz")["motion_z"]
ph = [r["phase"] for r in json.load(gzip.open(SRC / "motion_trace.json.gz", "rt"))]
B = np.empty((len(zs), 6))
for s, z in enumerate(zs):
    F = rod.base.kinematic_metrics(z)[1]["frames"]
    B[s] = [np.degrees(np.arccos(np.clip((np.trace(F[8*k].T @ F[8*k+8]) - 1) / 2, -1, 1))) for k in range(6)]
out = dict(states=len(zs), max_frame_bend_deg=B.max(0).tolist(), argmax_state=B.argmax(0).tolist(),
           argmax_phase=[ph[i] for i in B.argmax(0)],
           max_by_phase={p: B[[i for i, q in enumerate(ph) if q == p]].max(0).round(2).tolist() for p in dict.fromkeys(ph)})
(HERE / "results/archive_module_bend_envelope.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=1))
