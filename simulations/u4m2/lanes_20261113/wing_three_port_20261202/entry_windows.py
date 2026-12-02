"""Check thermal opportunities during certified constant-shape entry strokes at a bounded spacing."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from port_study import Wing, digest, gates, save
from aim_windows import optical
from enroute_windows import donors


def screen(cad, port_file, work, output, spacing):
    if spacing <= 0:
        raise ValueError("Sample spacing must be positive")
    scene = Wing(cad)
    ports = gates(scene, port_file)
    routes = donors(work)
    known = {r['target_id'] for r in routes.values()}
    skipped = []
    strokes = {}
    for route_hash, route in routes.items():
        entry = route['entry']
        begin, end = entry['knots'][0], entry['knots'][-1]
        if any(k['z'] != begin['z'] or k['commands_mm'] != begin['commands_mm'] for k in entry['knots']):
            skipped.append(route_hash)
            continue
        nodes = np.asarray(begin['nodes_mm'])
        delta = np.subtract(end['root_mm'], begin['root_mm'])
        np.testing.assert_allclose(nodes + delta, end['nodes_mm'], atol=1e-6, rtol=0)
        np.testing.assert_allclose(begin['head_frame'], end['head_frame'], atol=1e-9, rtol=0)
        assert min(entry['gaps_mm']) >= 5
        key = digest([route['entry_label'],begin['nodes_mm'][-1],end['nodes_mm'][-1],begin['head_frame']])
        if key not in strokes:
            strokes[key] = dict(port=route['entry_label'],head=nodes[-1],frame=begin['head_frame'],delta=delta,donors=[])
        strokes[key]['donors'].append(route_hash)

    checks = Counter()
    matches = []
    sources = []
    for label, gate in ports.items():
        heads, frames, origins = [], [], []
        for key, stroke in strokes.items():
            if stroke['port'] != label:
                continue
            length = float(np.linalg.norm(stroke['delta']))
            segments = max(1, int(np.ceil(length / spacing)))
            fractions = np.linspace(0., 1., segments + 1)
            heads.extend(stroke['head'] + t * stroke['delta'] for t in fractions)
            frames.extend([stroke['frame']] * len(fractions))
            origins.extend((key, float(t*length)) for t in fractions)
            sources.append(dict(hash=key, port=label, length_mm=length, samples=len(fractions),
                                maximum_step_mm=length/segments, verified_route_hashes=stroke['donors']))
        if not heads:
            continue
        heads, frames = np.asarray(heads), np.asarray(frames)
        for target in scene.records:
            checks['head_pose_target_pairs'] += len(heads)
            selected, coil = optical(scene, gate.probe, target['owner'], heads, frames, checks)
            for index, distances in zip(selected, coil, strict=True):
                if gate.keeps_inboard(heads[index], frames[index]):
                    key, distance = origins[index]
                    matches.append(dict(id=target['id'],port=label,stroke_hash=key,travel_mm=distance,
                                        head_mm=heads[index].tolist(),coil_mm=distances.tolist()))
    hits = sorted({r['id'] for r in matches})
    data = dict(scope='Thermal poses sampled on fixed-shape sections of independently verified entry strokes. No dwell or new route credit is assigned here.',
                spacing_mm=spacing, donors=len(routes), variable_shape_donors_skipped=sorted(skipped), strokes=sources,
                samples=sum(v['samples'] for v in sources), targets=len(scene.records), checks=dict(checks),
                matching_fasteners=hits, matches_without_prior_route=sorted(set(hits)-known), matches=matches)
    save(output,data)
    print(len(sources),'distinct entries;',data['samples'],'head poses;',checks['head_pose_target_pairs'],
          'target pairs;',len(hits),'matching fasteners;',len(data['matches_without_prior_route']),'new targets',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cad', 'ports', 'work', 'output'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--spacing', type=float, default=3.)
    args = parser.parse_args()
    screen(args.cad, args.ports, args.work, args.output, args.spacing)
