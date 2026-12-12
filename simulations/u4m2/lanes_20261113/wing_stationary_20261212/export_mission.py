"""Build the site, Q&A and film data from the same immutable mission.

Run with an empty output directory. Published numbers remain in their original
units. The optional revision is the commit that contains the source CSV files.
"""
import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import struct

BASE = Path(__file__).resolve().parent
DATA = BASE / 'results'
RUN = DATA / 'axial'
CHANNELS = [a + '_' + b for a in 'ABC' for b in ('up', 'right', 'down', 'left')]
NAME = 'ASRC-168-Fixed-Mount'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(s):
    try:
        if s.isdigit() and str(int(s)) == s:
            return int(s)
        return float(s)
    except ValueError:
        return s


def convert(path):
    with path.open(newline='') as f:
        return [{k: number(v) for k, v in row.items()} for row in csv.DictReader(f)]


def build(out, revision):
    out.mkdir(exist_ok=True, parents=True)
    def save(name, obj):
        (out / name).write_text(json.dumps(obj, ensure_ascii=True, separators=(',', ':'), allow_nan=False) + '\n')
    def read(name):
        return json.loads((RUN / name).read_text())
    visits, targets, moves, commands, changes = [convert(RUN / (key+'.csv')) for key in
                                                ('visits', 'captures', 'segments', 'commands', 'transfers')]
    summary, cert = read('summary.json'), read('selection.json')
    assert len(targets) == len({r['id'] for r in targets}) == 168
    assert len(visits) == cert['witness_size'] == cert['trip_count'] == 19
    assert len(changes) == 18 and len(commands) == 824 and len(moves) == 787
    assert len(targets) == summary['unique_targets'] and summary['hits'] == 168
    assert summary['max_rear_mm'] < 1e-6 and summary['max_rotation_deg'] < 1e-6
    assert all(r['below_floor_bound_mm'] > 5.5 for r in changes)
    assert math.isclose(visits[-1]['fully_out_s'], summary['total_s'])
    assert [r['id'] for r in targets] == [k for v in visits for k in v['targets'].split()]
    for i,r in enumerate(targets,1):
        assert r['order']==i and commands[r['knot']]['exposure']==r['id']
        assert math.isclose(r['captured_s']-r['arrival_s'],11.5,abs_tol=1e-5)
        assert r['matched_camera_rays']==r['matched_heating_rays']==5 and r['front_grid_rays']==9
    for name in ['axial','locked','short','fast','balance']:
        assert len(set(r['id'] for r in convert(DATA/name/'captures.csv'))) == 168
    manifest={'version':'2026-12-12-fixed-19','revision':revision,
              'study':BASE.relative_to(BASE.parents[3]).as_posix(),
              'baseline':'U4+M2, 500 g head. Single underside oval. Simulation only.',
              'channels':CHANNELS, 'inputs':{p.relative_to(BASE).as_posix():digest(p) for p in sorted(DATA.rglob('*')) if p.is_file()}}
    dirs=['comparison','additional_guards','clock_scenarios','connected_groups']
    combined=dict(summary=summary,visits=visits,transfers=changes,captures=targets,
                  certificate={k:cert[k] for k in ('catalogue_count','trip_count','witness_size','single_visits')},
                  version=manifest['version'],study=manifest['study'],channels=CHANNELS,revision=revision,
                  **{name:convert(DATA/(name+'.csv')) for name in dirs})
    combined['reserves']=[r for r in convert(DATA/'pose_reserves.csv') if r['mode']=='A']
    assert all(t['id']==q['id'] for t,q in zip(targets,combined['reserves'],strict=True))
    save('mission.json',combined)
    save('commands.json',commands)
    save('segments.json',moves)
    # A float64 stream holds time plus 12 forces, 12 free lengths, six module
    # turns, shaft length and 3D lens position. Duplicate blocks preserve boundaries.
    fields=['elapsed_s']+[c+'_N' for c in CHANNELS]+[c+'_free_mm' for c in CHANNELS]+[
        x+'_deg' for x in ['U1','U2','U3','U4','M5','M6']]+['shaft_mm','lens_x_mm','lens_y_mm','lens_z_mm']
    low, high = 1e3, 0.
    timestamp = -1.
    chunk = struct.Struct('<'+'d'*len(fields))
    with gzip.open(RUN/'samples.csv.gz','rt') as reader,(out/'trace.bin').open('wb') as dst:
        for n,row in enumerate(csv.DictReader(reader),1):
            values=[float(row[k]) for k in fields]
            assert all(map(math.isfinite,values)) and values[0] >= timestamp-1.e-8
            low=min(low,*values[1:13])
            high=max(high,*values[1:13])
            timestamp=values[0]
            dst.write(chunk.pack(*values))
    assert n==summary['frames'] and math.isclose(timestamp,summary['total_s'])
    assert low>=2.5 and high<=26 and all(math.isclose(a,b) for a,b in zip([low,high],summary['peaks']))
    manifest.update(trace_columns=fields,trace_rows=n,encoding='float64 little endian',
                    derivatives={k:digest(out/k) for k in ('trace.bin','mission.json','commands.json','segments.json')})
    save('manifest.json',manifest)
    print('Verified',len(targets),'unique IDs,',len(visits),'locked visits,',n,'states and',n*12,'tensions')


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--revision',default='working-copy')
    a=p.parse_args()
    build(a.out,a.revision)
