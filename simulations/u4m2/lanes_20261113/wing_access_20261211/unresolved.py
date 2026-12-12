"""Make a compact per-fastener record of open evidence and actual search outcomes."""

import csv, gzip, json
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parent / "results"


def table(name):
    with (R / name).open(newline="") as f:
        return list(csv.DictReader(f))


def reasons(values):
    return " | ".join(f"{k} ({n})" for k, n in sorted(Counter(values).items()))


def next_test(row):
    row["id"]
    if row["evidence"] == "Loaded hold only":
        if row["opening"] == "rib-2":
            return "Track the full adapter through the inner rim with an independent continuous-distance check."
        return "Move the fixture and optimize intermediate winch lengths before attempting the outside sweep."
    if row["evidence"] == "Probe only":
        return "Find a new body placement with the same native ray owner and a clear exterior support."
    if row["area"] == "1" and float(row["native_y_mm"]) < -310:
        return "Vary probe roll and base direction jointly under full load. Check M6 and both rim crossings."
    return "Re-equilibrate the body at a different camera orientation and test all rim sections."


def main():
    records = table("fasteners.csv")
    ports = table("target_port_status.csv")
    with gzip.open(R / "search_records.json.gz", "rt") as f:
        logs = json.load(f)
    static = json.loads((R / "selected_static.json").read_text())
    out = []
    for row in records:
        i = row["id"]
        if row["evidence"] == "Verified round trip":
            continue
        pr = [r for r in ports if r["id"] == i]
        variants = [v for k in ["refit", "free"] for v in logs[k] if v["id"] == i]
        moves = [v for v in logs["logs"] if v["id"] == i]
        transfer = [v for v in logs["borrow"] if v["id"] == i]
        r = {k: row[k] for k in ["id", "area", "native_x_mm", "native_y_mm", "native_z_mm", "evidence"]}
        r.update({p["port"]: p["status"] for p in pr})
        r.update(
            hold_opening=row["opening"],
            minimum_static_bound_mm=min(static[i]["gaps_mm"]) if i in static else "",
            gravity_fit_outcomes=reasons(v["result"] for v in variants),
            path_transfer_placements=sum(v["counts"]["placements"] for v in transfer),
            backward_trials=len(moves),
            backward_outcomes=reasons(v["status"] for v in moves),
            search_rejections=reasons(
                k
                for v in moves
                for k, count in v["counts"].items()
                if k != "candidate"
                for _ in range(count)
            ),
            recommended_next_check=next_test(row),
        )
        out.append(r)
    assert len(out) == 168 - json.loads((R / "coverage.json").read_text())["source_panel_round_trips"]
    with (R / "open_targets.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    print(len(out), "unresolved targets")


if __name__ == "__main__":
    main()
