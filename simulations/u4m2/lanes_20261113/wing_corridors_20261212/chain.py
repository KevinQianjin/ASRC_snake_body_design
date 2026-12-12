"""Build a continuous succession of independent exposures along Area 2.

Share an edge only when the motion before that hold is identical down to the
full serialized state. Each acquisition keeps a standalone out-and-back path
and still needs an independent check before eligibility for shared scheduling.
"""

from extension import append, base, candidates, J, R, scene, read_gz, save, np, FAILURES, digest
import sys


def build(previous, keys):
    w, g, t = scene()
    root = base()
    a = np.asarray(root["root_frame"])[:, 0]
    src = (
        read_gz(J / "receipts" / (previous + "_refined.json.gz"))[0]["trace"]
        if previous != "A2-003"
        else root
    )
    end = lambda p: np.array(p["steering"][-1]["knots"][-1]["root_mm"])
    for key in keys:
        options = candidates().get(key, [])
        hist = []
        record = dict(
            id=key,
            shared_sha256=digest(root),
            preceding_sha256=digest(src),
            preceding_id=src["target_id"],
            trials=hist,
        )
        shift = (end(src) - end(root)) @ a
        for i in reversed(range(len(options))):
            step = [dict(s, shift=float(s["shift"] - shift)) for s in options[i]]
            try:
                row = append(w, g["rib-2"], t[key], step, src)
                edge = row["trace"]["steering"][-1]
                hist.append(
                    dict(
                        status="assembled",
                        index=i,
                        sha256=row["trace_sha256"],
                        knots=len(edge["knots"]),
                        gaps_mm=edge["gaps_mm"],
                        relative_feed_mm=step[-1]["shift"],
                    )
                )
                save(J / "receipts" / (key + "_refined.json.gz"), [row])
                print(src["target_id"], "to", key, hist[-1], flush=True)
                src = row["trace"]
                break
            except FAILURES as exc:
                hist.append(dict(status="rejected", index=i, reason=str(exc)))
                print(src["target_id"], "to", key, hist[-1], flush=True)
        save(R / (key + "_suffix.json"), record)
    return src["target_id"]


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2:])
