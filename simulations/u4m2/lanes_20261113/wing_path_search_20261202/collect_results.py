"""Publish only independently reconstructed receipts and retain the per-target search ledger."""

import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def write(path, value):
    with path.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def serial_digest(path):
    text = json.dumps(path, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run(args):
    audits = {}
    for filename in args.verification:
        for proof in read(filename)["reconstructed"]:
            audits[proof["path_sha256"]] = proof
    targets = read(args.targets)
    target_ids = {row["id"] for row in targets}
    with args.local_register.open(encoding="utf-8", newline="") as stream:
        local = {row["id"]: row for row in csv.DictReader(stream)}
    if target_ids != set(local) or len(target_ids) != 168:
        raise ValueError("The local acquisition register must contain all of the same 168 target IDs")
    selected, pending = {}, set()
    for filename in args.receipts:
        for item in read(filename):
            p, digest = item["trace"], item["trace_sha256"]
            name = p["target_id"]
            if serial_digest(p) != digest or name not in target_ids:
                raise ValueError(f"Receipt digest or target ID is invalid: {name}")
            if digest not in audits:
                pending.add(name)
                continue
            if audits[digest]["id"] != name:
                raise ValueError(f"Verification target does not match its receipt: {name}")
            selected.setdefault(name, item)
    pending.difference_update(selected)
    source_trials, method_metrics = {}, {}
    for folder in args.studies:
        trial_file = folder / "route_attempts.json"
        rows = read(trial_file) if trial_file.is_file() else []
        raw = folder / "passes.json.gz"
        candidates = [path["target_id"] for path in read(raw)] if raw.is_file() else []
        source_trials[folder.name] = {row["id"]: row for row in rows}
        checks = Counter()
        for row in rows:
            checks.update(row["checks"])
        method_metrics[folder.name] = dict(
            completed_target_records=len(rows), saved_candidate_ids=candidates,
            reached_study_summary=(folder / "summary.json").is_file(), checks=dict(checks),
        )
    ledger, published_attempts = [], []
    by_area = []
    for area in range(1, 4):
        area_rows = [row for row in targets if row["area"] == area]
        area_names = [row["id"] for row in area_rows]
        by_area.append(dict(area=area, total=len(area_rows),
                            locally_acquirable=sum(local[name]["local_probe_sweep"] == "passed" for name in area_names),
                            full_routes=sum(name in selected for name in area_names),
                            original_full_routes=sum(name in args.baseline for name in area_names),
                            registered_routes=0))
        for row in area_rows:
            name = row["id"]
            guards = {}
            combined_checks = Counter()
            for method, trial in source_trials.items():
                outcome = trial.get(name)
                if outcome is not None:
                    guards[method] = outcome["checks"]
                    combined_checks.update(outcome["checks"])
            verified = selected.get(name)
            ledger.append(dict(
                target_id=name, area=area, annotated_faces=" ".join(str(n) for n in row["step_faces"]),
                local_probe_sweep=local[name]["local_probe_sweep"],
                original_round_trip="passed" if name in args.baseline else "open",
                source_panel_round_trip="passed" if verified else "open",
                source_model=verified["study"] if verified else "",
                independently_reconstructed_knots=audits[verified["trace_sha256"]]["recorded_knots"] if verified else "",
                receipt_sha256=verified["trace_sha256"] if verified else "",
                registered_wing_round_trip="open",
                search_stage_diagnostics=json.dumps(guards, sort_keys=True, separators=(",", ":")),
            ))
            published_attempts.append(dict(id=name, owner=row["owner"], area=area, checks=dict(combined_checks)))
    paths = [selected[name] for name in sorted(selected)]
    proof = [audits[item["trace_sha256"]] for item in paths]
    args.output.mkdir(parents=True, exist_ok=False)
    with gzip.open(args.output / "passes.json.gz", "wt", encoding="utf-8", compresslevel=3) as stream:
        json.dump([item["trace"] for item in paths], stream, separators=(",", ":"), allow_nan=False)
    with (args.output / "search_by_target.csv").open("w", encoding="utf-8", newline="") as stream:
        table = csv.DictWriter(stream, ledger[0].keys(), lineterminator="\n")
        table.writeheader()
        table.writerows(ledger)
    summary = dict(
        probe_section_mm=[24., 32.], head_payload_g=500, head_com_mm=28.,
        source_aperture_passes=len(paths), initial_verified_routes=len(args.baseline),
        local_probe_acquisitions=sum(row["locally_acquirable"] for row in by_area),
        installed_wing_routes=0, areas=by_area,
        newly_verified_ids=sorted(set(selected).difference(args.baseline)),
        pending_candidate_ids=sorted(pending), methods=method_metrics,
        reconstructed_knots=sum(item["recorded_knots"] for item in proof),
        force_range_N=[min(item["force_min_N"] for item in proof), max(item["force_max_N"] for item in proof)],
        minimum_swept_gaps_mm=[min(item["minimum_recorded_swept_gaps_mm"][i] for item in proof) for i in range(3)],
        maximum_M6_deg=max(item["max_M6_deg"] for item in proof),
    )
    write(args.output / "summary.json", summary)
    write(args.output / "route_attempts.json", published_attempts)
    write(args.output / "verified_routes.json", [
        {**audits[item["trace_sha256"]], "study": item["study"]} for item in paths
    ])
    print(f"{len(paths)} verified source-panel paths; {len(pending)} candidates awaiting verification", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("targets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--local-register", type=Path, required=True)
    parser.add_argument("--receipts", type=Path, nargs="+", required=True)
    parser.add_argument("--verification", type=Path, nargs="+", required=True)
    parser.add_argument("--baseline", nargs="+", required=True)
    parser.add_argument("--studies", type=Path, nargs="+", required=True)
    run(parser.parse_args())
