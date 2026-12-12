"""Assemble a portable subset for rechecking the frozen routes, without scratch caches."""
import os,re,json,shutil,sys,hashlib,zipfile,datetime
from pathlib import Path
from importlib import metadata
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
Z=Path(os.environ.get("Z",HERE/'work'))
KIT=Z/'package'
F=KIT/HERE.relative_to(ROOT)
def copy_to_kit(p):
    to=KIT/p.relative_to(ROOT)
    to.parent.mkdir(exist_ok=True,parents=True)
    if p.name=='rope_materials.json':
        # The public evidence copy is English. Preserve all reference values.
        translations=iter(('1100-O annealed aluminium','C11000-O60 annealed copper','304 annealed stainless steel','PA6 solid reference, rope calibration outstanding'))
        text=re.sub('("label_zh": ")[^"]+(")',lambda m:m[1]+next(translations)+m[2],p.read_text())
        to.write_text(text,encoding='utf-8')
        return
    shutil.copy2(p,to)
def stage():
    files={ROOT/x for x in (Z/'paths').read_text().splitlines() if x and '__pycache__' not in x and not x.endswith(('.nbi','.nbc','.pyc','.so'))}
    files.update([HERE/'response.cpp',HERE/'recheck.py',HERE/'deliver.py',HERE/'fine_path.py',HERE/'journey.py'])
    files.update((HERE/'locked_geometry').glob('*.*'))
    U=HERE.parent/'wing_reserve_20261212'
    A=HERE.parent/'wing_oval_20261212'
    files.update([U/'margins.cpp',A/'bounds.hpp',A/'results/bay/excluded_circles.json',A/'requirements.txt'])
    files.update(HERE.glob('*.py'))
    files.update((HERE/'certified').glob('*.*'))
    for p in sorted(files):copy_to_kit(p)
    print('Staged',len(files),'files')
    (KIT/'verify.py').write_text('''"""Run a frozen schedule with the local engineering inputs."""
import sys,runpy,os,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
F=ROOT/"simulations/u4m2/lanes_20261113/wing_stationary_20261212"
if "--integrity" in sys.argv:
    lines=(ROOT/"SHA256SUMS.txt").read_text().splitlines()
    for line in lines:
        digest,name=line.split("  ",1)
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError(name)
    print("PASS |",len(lines),"checksums")
    sys.exit()
name=sys.argv[1] if len(sys.argv)>1 and not sys.argv[1].startswith("-") else "axial"
if len(sys.argv)>1 and sys.argv[1]==name:sys.argv.pop(1)
sys.argv.insert(1,str(ROOT/"routes"/name))
sys.path.insert(0,str(F))
runpy.run_path(str(F/"recheck.py"),run_name="__main__")
''')
    modules=['numpy','scipy','numba','cadquery','cadquery-ocp','manifold3d','python-fcl','libigl','trimesh','rtree','shapely','embreex','matplotlib','clarabel','vtk','openpyxl','reportlab','PyMuPDF','xlsxwriter']
    versions=[]
    for module in modules:
        try:versions.append(module+'=='+metadata.version(module))
        except metadata.PackageNotFoundError:print('unavailable',module)
    (KIT/'requirements.txt').write_text('\n'.join(versions)+'\n')
def route(name,path):
    dest=KIT/'routes'/name
    dest.mkdir(parents=True,exist_ok=True)
    for src in Path(path).glob('*'):
        if src.is_file():shutil.copy2(src,dest/src.name)
def archive(out):
    all_files=sorted(p for p in KIT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='SHA256SUMS.txt' and p.suffix not in {'.pyc','.so','.nbi','.nbc'})
    checks=KIT/'SHA256SUMS.txt'
    checks.write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(KIT).as_posix()+'\n' for p in all_files),encoding='ascii')
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as stream:
        for p in [checks,*all_files]:
            stream.write(p,'ASRC-168-Fixed-Mount/'+p.relative_to(KIT).as_posix())
    with zipfile.ZipFile(out) as z:assert z.testzip() is None
    print(out,len(all_files))
if __name__=='__main__':
    stage()
    for name,path in zip(('locked','axial','short','fast','balance'),sys.argv[1:]):route(name,path)
