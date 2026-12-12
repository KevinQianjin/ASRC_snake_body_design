"""Native fixed-winch verification of a round trip through the underside oval."""

import argparse, traceback, time
from unittest.mock import patch
from bay import J, OUT, scene, read, np, save, read_gz
from limits import digest
from train import precise
from verify_route import verify
from place_routes import FAILURES
import certify


def single_axis(file):
    p = dict(np.load(file))
    assert p["base"][1, 0] > 0.0 and p["support"][1] < -5 and str(p["port"]) == "oval"
    if len(p["z"]) > 1:
        return file
    # Divide a pure insertion into entry and final feed at the same load.
    a = p["base"][:, 0]
    for k in ("z", "rest", "tension", "root", "depth"):
        p[k] = np.repeat(p[k], 2, axis=0)
    p["root"][1] -= 10 * a
    p["depth"][1] -= 10
    file = J / "stage" / file.name
    np.savez_compressed(file, **p)
    return file


def get(w, ports, ts, name, independent=True):
    dst = J / "verified" / (name + ".json")
    fn = J / "receipts" / (name + ".json.gz")
    if dst.exists():
        return
    print("Case", name, flush=True)
    used = {}
    original = certify.inject

    def inject(m, b, z, rest, stiff):
        key = z.tobytes(), rest.tobytes()
        if key not in used:
            used[key] = original(m, b, z, rest, stiff)
        return used[key]

    with precise(True), patch.object(certify, "inject", inject):
        if not fn.exists():
            src = single_axis(J / "proposals" / (name + ".npz"))
            item = certify.certify(w, ports, ts, src)
            r = item["trace"]
            r["geometry_scope"] = (
                "Registered six-sided single-bay surrogate, three native inspection panels, downward oval only"
            )
            item.update(
                study="upward_oval_single_bay",
                released_bend=True,
                precise_anchor=True,
                trace_sha256=digest(r),
            )
            save(fn, [item])
            print("Saved", name, flush=True)
        if independent:
            row = read_gz(fn)[0]
            record = verify(w, ports, row)
            assert min(record["minimum_recorded_swept_gaps_mm"]) >= 5 and record["port"] == "oval"
            save(dst, record)
            print("Accepted", name, record["recorded_knots"], flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--first", action="store_true")
    a.add_argument("names", nargs="*")
    opts = a.parse_args()
    c = scene()
    paths = [
        f
        for f in (J / "proposals").glob("A*.npz")
        if not opts.names or any(f.stem.startswith(key) for key in opts.names)
    ]
    for path in sorted(paths, key=lambda p: (0 if "_line" in p.stem else 1, p.stem)):
        try:
            get(*c, path.stem, not opts.first)
        except (AssertionError, *FAILURES) as exc:
            traceback.print_exc()
            save(
                J / "failures" / (path.stem + ".json"),
                dict(case=path.stem, error=type(exc).__name__ + " " + str(exc)),
            )


if __name__ == "__main__":
    main()
