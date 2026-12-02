"""Shared input, addressable native openings and reproducible route identities."""
from dataclasses import dataclass
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
LANES = HERE.parent
sys.path.insert(0, str(LANES / "wing_large_turn_20261202"))
from native_clearance import Gate, NativeClearance, Wing
from aim_windows import Probe
from wing_scene import encode

BASELINE = LANES / "wing_large_turn_20261202" / "results"
REGISTER = BASELINE / "ASRC-Wing-Large-Turn-Register.csv"
RECEIPTS = (LANES / "wing_path_search_20261202" / "results" / "ASRC-Wing-168-Path-Receipts.json.gz",
            BASELINE / "selected-receipts.json.gz")


def gates(wing, side_file):
    markers = {"oval": wing.evidence["aperture"], **json.loads(side_file.read_text())}
    result = {label: Gate(wing, Probe(24., 32.), marker) for label, marker in markers.items()}
    if set(result) != {"oval", "rib-1", "rib-2"} or any(len(g.inner_rims) != 2 for g in result.values()):
        raise ValueError("Expected three native planes for each of the three cutouts")
    return result


def read_gz(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, allow_nan=False, separators=(",", ":")).encode()
    if path.suffix == ".gz":
        data = gzip.compress(data, compresslevel=5, mtime=0)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def digest(route):
    content = json.dumps(route, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(content.encode()).hexdigest()


def get_baseline():
    with REGISTER.open(newline="") as f:
        rows = {r["id"]: r for r in csv.DictReader(f)}
    parents = {}
    for path in RECEIPTS:
        for item in read_gz(path):
            record = item["trace"]
            key = record["target_id"]
            if key in parents or digest(record) != item["trace_sha256"] or rows[key]["source_path_sha256"] != item["trace_sha256"]:
                raise ValueError("Unmatched baseline receipt for " + key)
            parents[key] = record
    if len(rows) != 168 or len(parents) != 60:
        raise ValueError("Unexpected baseline coverage")
    return rows, parents
