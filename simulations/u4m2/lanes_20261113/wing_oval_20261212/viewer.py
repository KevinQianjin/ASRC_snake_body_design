"""Embed CAD, the audited trajectory, all twelve ropes and the CSVs in an offline player."""

import json, base64, gzip, hashlib, re
from pathlib import Path
from scipy.spatial.transform import Rotation
import numpy as np
from bay import OUT, read, read_gz
from audit import ROPE


def build():
    js = (OUT.parent / "view.js").read_text()
    scene = np.load(OUT / "bay/scene.npz")
    mesh = scene["vertices"][scene["faces"]]
    normals = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1), 1.0e-12)[:, None]
    merged = np.c_[mesh.reshape(-1, 3), np.repeat(normals, 3, axis=0)].astype("<f4")
    g = read(OUT / "bay/source_evidence.json")
    targets = [
        dict(
            id=t["id"],
            center_mm=t["center_mm"],
            verification_points_mm=scene["centers"][5 * i : 5 * i + 5].tolist(),
        )
        for i, t in enumerate(read(OUT / "bay/targets.json"))
    ]

    def series(path):
        groups = read_gz(path / "mission.json.gz")
        metrics = read(path / "metrics.json")
        files = {f: (path / f).read_text() for f in ["passes.csv", "captures.csv", "commands.csv"]}
        for k, r in groups.items():
            poses = []
            lookup = {}
            for e in r["stages"]:
                a, b = e["a"], e["b"]
                e["turn"] = (
                    Rotation.from_matrix(np.array(b["head_frame"]) @ np.array(a["head_frame"]).T)
                    .as_rotvec()
                    .tolist()
                )
                for field in ["a", "b"]:
                    raw = json.dumps(e[field], separators=(",", ":"))
                    if raw not in lookup:
                        lookup[raw] = len(poses)
                        poses.append(e[field])
                    e[field] = lookup[raw]
            r["poses"] = poses
        return dict(runs=groups, metrics=metrics, files=files)

    data = dict(
        targets=targets,
        choices=[series(OUT), series(OUT / "mixed"), series(OUT / "balanced")],
        ports={"oval": g["aperture"]},
        circles=read(OUT / "bay/excluded_circles.json"),
        geometry=dict(vertex_data=base64.b64encode(merged.tobytes()).decode()),
        ropes=ROPE,
    )
    raw = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    payload = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
    assert gzip.decompress(base64.b64decode(payload)) == raw
    html = (
        (OUT.parent / "viewer.html")
        .read_text()
        .replace("__ENGINE__", js)
        .replace("__PAYLOAD__", payload)
    )
    assert not re.search(r"<(?:script|link|img|iframe)[^>]+(?:src|href)=", html, re.I)
    (OUT / "ASRC-168-Oval-Replay.html").write_text(html, encoding="utf-8")
    print(
        "Offline", len(html), "bytes, targets", len(targets), len(data["choices"][0]["runs"]), "passes"
    )


if __name__ == "__main__":
    build()
