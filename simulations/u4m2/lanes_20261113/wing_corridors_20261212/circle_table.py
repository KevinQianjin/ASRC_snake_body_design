"""Export the selected round-port motion including the separate thermal dwells."""

from restore import R, np
from assemble import record, table, timeline


def export(w, g, paths, summary, replay):
    key = summary["motion_target"]
    route = paths[key]
    source = timeline(w, g.probe, route, g)
    events = summary["events"]
    plan = replay["source_replay"]
    phases = plan["intervals"]
    last = 0.0
    frames = []
    j = 0
    for start, end, phase, stage, hold in phases:
        assert abs(start - last) < 1.0e-8
        packet = source["stages"][stage]
        if hold is None:
            assert packet["phase"] == phase
            point = packet["a"]
            gaps = packet["gaps_mm"]
        else:
            assert phase in ("Settling", "Heating and imaging")
            point = packet["b"]
            gaps = plan["hold_margins_mm"][hold]
        target = ""
        if phase in ("Settling", "Heating and imaging"):
            event = events[j]
            target = event["id"]
            if phase == "Settling":
                assert abs(event["exposure_start_s"] - end) < 1.0e-8 and abs(end - start - 1.5) < 1.0e-8
            else:
                assert abs(event["capture_s"] - end) < 1.0e-8 and abs(end - start - 10) < 1.0e-8
                j += 1
                knot = paths[target]["steering"][-1]["knots"][-1]
                for name in ("commands_mm", "nodes_mm", "head_frame", "tensions_N"):
                    np.testing.assert_allclose(knot[name], point[name], atol=1.0e-7, rtol=0.0)
        record(frames, target, start, phase, point, gaps)
        last = end
    assert j == len(events) and abs(last - summary["duration_s"]) < 1.0e-8
    final = source["stages"][-1]
    record(frames, "", last, "Returned outside", final["b"], final["gaps_mm"])
    table(R / "circular_timeline.csv", frames)
