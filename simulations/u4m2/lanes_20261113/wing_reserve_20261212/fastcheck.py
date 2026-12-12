"""Compile conservative acceleration for candidate generation in scratch space."""

from pathlib import Path
import subprocess, os, shutil


def build(folder, expanded=False):
    here = Path(__file__).resolve().parent
    old = here.parent / "wing_oval_20261212"
    folder.mkdir(parents=True, exist_ok=True)
    header = (old / "bounds.hpp").read_text()
    mark = " // Each space-time"
    assert header.count(mark) == 1
    header = header.replace(mark, (here / "patch_filter.hpp").read_text() + mark)
    q = "    if(dist<limit||depth>=28)return false;"
    assert header.count(q) == 1
    header = header.replace(
        q,
        q
        + """
    if(depth<20 && hull(0,{lo(lo(a,b),lo(c,d)),hi(hi(a,b),hi(c,d))},a,b,c,d,limit+3.e-7)){
        gap=min(gap,1.e-7);
        return true;
    }""",
    )
    source = (old / "swept.cpp").read_text()
    if expanded:
        txt = "V u{pad,pad,pad};"
        assert txt in source
        source = source.replace(txt, "V u{pad*2.,pad*2.,pad*2.};")
    (folder / "bounds.hpp").write_text(header)
    (folder / "swept.cpp").write_text(source)
    subprocess.run(
        ["g++", "-O3", "-std=c++17", "-fPIC", "-shared", "swept.cpp", "-o", "swept.so"],
        cwd=folder,
        check=True,
    )


if __name__ == "__main__":
    root = Path(os.environ["L"])
    build(root / "fast")
    build(root / "expanded", True)
