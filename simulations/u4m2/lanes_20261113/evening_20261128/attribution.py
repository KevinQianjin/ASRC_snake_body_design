"""Load-path attribution of the M6 crown and inner-ring gauge strains over the 500 g mission.

Reuses the 28 Nov closeout FE pipeline (crown_mesh.py) unchanged: same lattice cropping,
sleeve backbone, bond model, 15 linear load modes and 0.5/1.0 mm Sobol gauges.  It additionally
stores the per-mode gauge strain tensors so that each mission state's governing principal
strain can be split into end-rotation (bending/twist) and guide-station wrench parts.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
import time

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
CLOSEOUT = HERE.parent / "closeout_20261128"
sys.path.insert(0, str(CLOSEOUT))
import crown_mesh as cm  # noqa: E402

BS = cm.BS
PHASES = CLOSEOUT / "results/mission/phase_summary.csv"
SCREEN = 0.012          # 28 Nov candidate screen
ENDURANCE = (0.0098, 0.0118)   # PA12 endurance band used in earlier reports
GROUPS = {
    "end_rot_bend_x": [0], "end_rot_bend_y": [1], "end_rot_twist_z": [2],
    "station0_force": [3, 4, 5], "station0_moment": [6, 7, 8],
    "station1_force": [9, 10, 11], "station1_moment": [12, 13, 14],
}


def phases():
    rows = [line.split(",") for line in PHASES.read_text().splitlines()[1:]]
    return [(r[0], int(r[1]), int(r[2])) for r in rows]


def site_series(modes, loads):
    field = np.einsum("ijm,sm->sij", modes, loads)
    w, v = np.linalg.eigh(field)
    k = np.abs(w).argmax(1)
    s = np.arange(len(loads))
    return field, w[s, k], v[s, :, k]


def attribution(modes, load, direction):
    parts = {}
    for name, idx in GROUPS.items():
        partial = np.einsum("ijm,m->ij", modes[:, :, idx], load[idx])
        parts[name] = float(direction @ partial @ direction)
    return parts


def run(args):
    lattice, info = BS.lattice()
    if args.lattice:
        imported = trimesh.load_mesh(args.lattice)
        nodes = imported.vertices.copy()
        for cut in (BS.Z_LO, BS.Z_HI):
            nodes[abs(nodes[:, 2] - cut) < 1e-4, 2] = cut
        lattice = trimesh.Trimesh(vertices=nodes, faces=imported.faces, process=False)
        assert lattice.is_volume and lattice.body_count == 1
    start = time.monotonic()
    body = cm.build_body(lattice, info, args.quality, args.volume, args.edge, args.max_tets)
    U, residual, ei = cm.modal_solve(body)
    with np.load(cm.INPUTS) as samples:
        loads = np.c_[samples["end_rotvec"], samples["station_wrench"][:, 0], samples["station_wrench"][:, 1]]
    sites = cm.crown_centers()
    peaks, extra = cm.peak_regions(body, U, loads)
    sites.update({k.replace("at_element_peak_", "peak_"): v for k, v in extra.items()})
    for spec in args.extra_site or []:
        name, *xyz = spec.split(",")
        sites[name] = np.asarray(list(map(float, xyz)))
    metrics = cm.gauges(body, U, sites)
    phase_rows = phases()
    report, store = {}, {}
    for site, by_radius in metrics.items():
        report[site] = {}
        for radius, data in by_radius.items():
            modes = data["modes"]
            store[f"{site}|{radius}"] = modes
            _, principal, direction = site_series(modes, loads)
            mag = np.abs(principal)
            worst = int(mag.argmax())
            per_phase = {name: dict(max=float(mag[a:b + 1].max()), state=int(a + mag[a:b + 1].argmax()),
                                    states_above_screen=int((mag[a:b + 1] > SCREEN).sum()))
                         for name, a, b in phase_rows}
            parts = attribution(modes, loads[worst], direction[worst])
            # Strain if each group were removed (all other loads unchanged), at the worst state.
            removed = {}
            for name, idx in GROUPS.items():
                load = loads[worst].copy(); load[idx] = 0
                removed[name] = float(np.abs(np.linalg.eigvalsh(np.einsum("ijm,m->ij", modes, load))).max())
            rot_only = loads.copy(); rot_only[:, 3:] = 0
            wrench_only = loads.copy(); wrench_only[:, :3] = 0
            report[site][radius] = dict(
                center_mm=np.asarray(sites[site]).tolist(),
                mission_max=float(mag.max()), mission_max_state=worst,
                states_above_screen=int((mag > SCREEN).sum()),
                states_above_endurance_low=int((mag > ENDURANCE[0]).sum()),
                principal_sign_at_max=float(np.sign(principal[worst])),
                attribution_at_max_signed=parts,
                attribution_sum_check=float(sum(parts.values()) - principal[worst]),
                strain_with_group_removed_at_max=removed,
                rotation_only_mission_max=float(np.abs(site_series(modes, rot_only)[1]).max()),
                wrench_only_mission_max=float(np.abs(site_series(modes, wrench_only)[1]).max()),
                per_phase=per_phase,
            )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out.with_suffix(".npz"), **{k.replace("|", "__r"): v for k, v in store.items()})
    result = dict(
        source_revision=args.revision, mesh=body.mesh, requested_local_edge_mm=args.edge,
        lattice=str(args.lattice) if args.lattice else "archived BS.lattice()",
        input_hashes={p.name: sha256(Path(p).read_bytes()).hexdigest()
                      for p in (BS.BODY, cm.INPUTS, *([args.lattice] if args.lattice else []))},
        combined_EI_Nmm2=list(map(float, ei)), lattice_volume_mm3=float(lattice.volume),
        relative_residual=residual, element_center_peak_regions=peaks, load_groups=GROUPS,
        screen=SCREEN, endurance_band=ENDURANCE, sites=report,
        peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
        elapsed_s=time.monotonic() - start,
    )
    out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(out, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True)
    p.add_argument("--lattice", type=Path)
    p.add_argument("--quality", type=float, default=7.0)
    p.add_argument("--volume", type=float, default=0.85)
    p.add_argument("--edge", type=float, default=0.39)
    p.add_argument("--max-tets", type=int, default=208000)
    p.add_argument("--extra-site", action="append",
                   help="name,x,y,z: additional fixed 0.5/1.0 mm gauge centre in the FE frame")
    p.add_argument("--revision", default="fd6277f55587daf773956bc81ef6a64d92a54ae2")
    run(p.parse_args())
