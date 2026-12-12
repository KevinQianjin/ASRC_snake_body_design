"""One row per target. Recover the actual exposure clock from the embedded replay."""

import base64, csv, gzip, json, re, sys
from pathlib import Path
from math import isclose

R = Path(__file__).resolve().parent / "results"


def table(name):
    with (R / name).open() as stream:
        return list(csv.DictReader(stream))


def close(a, b):
    assert isclose(float(a), float(b), rel_tol=0, abs_tol=1e-6), (a, b)


def build(check):
    match = re.search(
        rb'<script id="payload"[^>]*>([A-Za-z0-9+/=]+)</script>', next(R.glob("*.html")).read_bytes()
    )
    data = json.loads(gzip.decompress(base64.b64decode(match[1], validate=True)))
    plan = data["inspection_schedule"]
    assert plan == json.loads((R / "inspection_schedule.json").read_text())
    shared = {s["summary"]["id"]: s["summary"] for s in data["connected_passes"]}
    section = next(s for s in data["sections"] if s["section_mm"] == [24.0, 32.0])
    paths = {data["targets"][int(owner)]["id"]: v for owner, v in section["paths"].items()}
    positions = {v["id"]: v for v in table("fasteners.csv")}
    open_ids = {v["id"]: v for v in table("open_targets.csv")}
    accepted = set()
    result = []

    def register(k, fields):
        r = positions[k]
        result.append(
            dict(
                id=k,
                area=r["area"],
                new_this_search=int(r["new_pass"]),
                status=r["evidence"],
                native_x_mm=r["native_x_mm"],
                native_y_mm=r["native_y_mm"],
                native_z_mm=r["native_z_mm"],
                **fields,
                individual_sha256=r["receipt_sha256"],
                next_check=open_ids[k]["recommended_next_check"] if k in open_ids else "",
            )
        )

    offset = 0.0
    for n, run in enumerate(plan["runs"], 1):
        if run["kind"] == "shared":
            group = shared[run["id"]]
            events = group["events"]
            stamp = group.get("motion_sha256", "")
            close(group["duration_s"], run["duration_s"])
        else:
            k = run["id"]
            p = paths[k]
            close(p["duration_s"], run["duration_s"])
            stamp = p["trace_sha256"]
            assert stamp == run["trace_sha256"]
            events = [
                dict(
                    id=k,
                    trace_sha256=stamp,
                    capture_s=p["capture_s"],
                    exposure_start_s=p["capture_s"] - 10.0,
                    coil_mm=p["coil_mm"],
                )
            ]
        assert [e["id"] for e in events] == run["targets"]
        previous = 0.0
        for e in events:
            k = e["id"]
            assert k not in accepted and k in paths
            assert positions[k]["receipt_sha256"] == paths[k]["trace_sha256"]
            start, end = e["exposure_start_s"], e["capture_s"]
            assert start >= previous + 1.5 - 1.0e-7 and end <= run["duration_s"]
            close(end - start, 10.0)
            low, high = e["coil_mm"]
            assert 3.0 <= low <= high <= 28.0
            accepted.add(k)
            previous = end
            register(
                k,
                dict(
                    entry=n,
                    opening=run["port"],
                    entry_type=run["kind"],
                    clearance_method="refined body and swept shaft"
                    if run["port"] == "rib-2"
                    else "original",
                    exposure_start_in_entry_s=start,
                    capture_in_entry_s=end,
                    exposure_start_in_schedule_s=offset + start,
                    capture_in_schedule_s=offset + end,
                    returned_outside_in_schedule_s=offset + run["duration_s"],
                    standoff_min_mm=low,
                    standoff_max_mm=high,
                    scheduled_pass_id=run["id"],
                    event_trace_sha256=e["trace_sha256"],
                    scheduled_motion_sha256=stamp,
                ),
            )
        offset += run["duration_s"]
    close(offset, plan["selected_time_s"])
    assert accepted == set(paths) == set(positions) - set(open_ids)
    for k in sorted(open_ids):
        record = {key: "" for key in list(result[0])[7:-2]}
        register(k, record)
    assert len(result) == len(positions) == 168
    name = "mission_register.csv"
    if check:
        saved = table(name)
        for a, b in zip(saved, result, strict=True):
            assert a == {k: str(v) for k, v in b.items()}, b["id"]
    else:
        with (R / name).open("w", newline="") as stream:
            w = csv.DictWriter(stream, fieldnames=list(result[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(result)
    print("Clock and owner register", len(accepted), "scheduled", len(open_ids), "unresolved")


if __name__ == "__main__":
    build("--check" in sys.argv)
