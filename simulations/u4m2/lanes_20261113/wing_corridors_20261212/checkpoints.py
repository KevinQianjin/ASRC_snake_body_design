"""Archive partial circular trials and record diagnostic endpoints outside the certified set."""

from restore import J, R, scene, np, save
from assemble import table, read
from retrieval import InspectionPlant, HEAD_COM_MM, local
from refined import Refined
from aperture_motion import body_margin
import json


def run():
    w, gates, _ = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    records = []
    part = {}
    for f in sorted((J / "refinements").glob("*.json")):
        r = read(f)
        g = gates[r["port"]]
        name = r["label"]
        raw = J / "proposals" / (("partial_" if r["status"] != "proposal" else "") + name + ".npz")
        d = dict(np.load(raw))
        part[name] = {k: v.tolist() for k, v in d.items()}
        b = d["base"]
        plant.orient(b)
        a = b[:, 0]
        end, m, F = local(plant, d["z"][-1], g)
        nodes = end[:50] @ b.T + d["root"][-1]
        guard = Refined(g, a, d["support"])
        gaps = guard.static(w, nodes, b @ F)
        native = body_margin(w, nodes)
        start = d["depth"][-1 - r["iterations"]]
        assert abs(d["depth"][-1] - r["endpoint_depth_mm"]) < 1.0e-6
        records.append(
            dict(
                id=r["id"],
                label=name,
                port=g.label,
                start_depth_mm=start,
                end_depth_mm=d["depth"][-1],
                resumed_steps=r["iterations"],
                total_knot_count=len(d["z"]),
                final_M6_deg=m,
                endpoint_original_body_mm=native,
                endpoint_refined_body_with_rim_mm=gaps[0],
                endpoint_head_mm=gaps[1],
                endpoint_rear_mm=gaps[2],
                exit_body_projection_mm=r["endpoint_exit_gaps_mm"][0],
                exit_head_projection_mm=r["endpoint_exit_gaps_mm"][1],
                planner_status=r["status"],
                diagnostics=json.dumps(r["counts"], sort_keys=True),
                evidence="Exploratory only",
            )
        )
    table(R / "refined_trials.csv", records)
    save(R / "refined_paths.json.gz", part)
    print("Exploratory checkpoints", len(records))


if __name__ == "__main__":
    run()
