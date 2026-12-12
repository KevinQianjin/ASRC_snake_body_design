"""Read just the required members of the two existing evidence archives."""

import os, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def prepare(work):
    for directory, study, prefixes in (
        ("prev", "wing_large_turn_20261202", ("inputs/", "studies/gravity/exact_states.npz")),
        ("base", "wing_three_port_20261202", ("loaded_endpoints/",)),
    ):
        (archive,) = (ROOT / study / "results/delivery").glob("*Evidence.zip")
        with zipfile.ZipFile(archive) as z:
            for path in z.namelist():
                if path.startswith(prefixes) and not path.endswith("/"):
                    dst = (work / directory / path).resolve()
                    if not dst.is_relative_to(work / directory):
                        raise ValueError("Unsafe archive member")
                    dst.parent.mkdir(exist_ok=True, parents=True)
                    content = z.read(path)
                    if dst.exists():
                        if dst.read_bytes() != content:
                            raise FileExistsError(dst)
                    else:
                        dst.write_bytes(content)
    for d in ("logs", "receipts", "proposals", "holds", "leads", "verified", "failures", "stage"):
        (work / d).mkdir(exist_ok=True, parents=True)


if __name__ == "__main__":
    prepare(Path(os.environ["J"]).resolve())
