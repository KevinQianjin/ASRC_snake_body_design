"""Count unique candidate IDs after rejecting complete entries over each limit."""

import json, os, pathlib, numpy as np

A = pathlib.Path(__file__).resolve().parent.parent / "wing_oval_20261212"
L = pathlib.Path(os.environ["L"])


def count():
    keys = set()
    for j in json.load((A / "results/balanced/sweeps.json").open()):
        k = np.load(A / "results/states" / (j["entry"]["source"] + ".npz"))
        if (
            k["tension"].max() <= 30
            and k["bend"].reshape(-1, 6)[:, 5].max() <= 27
            and k["bend"].reshape(-1, 6)[:, 4].max() <= 105
        ):
            keys.update(v["id"] for v in j["path"] if "id" in v)
    print("baseline", len(keys))
    for f in sorted((L / "trees").glob("*json")):
        q = json.load(f.open())
        n = q["entry"]["source"]
        k = np.load(
            next(
                a / (n + ".npz")
                for a in [L / "profiles", A / "results/states"]
                if (a / (n + ".npz")).exists()
            )
        )
        if k["tension"].max() <= 30 and k["bend"][:, 5].max() <= 27 and k["bend"][:, 4].max() <= 105:
            keys.update(set(q["cloud"]) - {"root"})
    print(
        len(keys),
        [q["id"] for q in json.load((A / "results/bay/targets.json").open()) if q["id"] not in keys],
    )


if __name__ == "__main__":
    count()
