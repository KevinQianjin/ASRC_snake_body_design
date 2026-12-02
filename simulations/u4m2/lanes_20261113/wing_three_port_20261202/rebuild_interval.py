"""Re-solve a specified edge with an empty equilibrium cache and preserve its parent receipt."""
import argparse
from pathlib import Path
import numpy as np

from port_study import NativeClearance, Wing, digest, gates, read_gz, save
from active_motion import Transitions
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of, encode_edge, register
from validate_turn import ReferenceClearance


def rebuild(scene, ports, source, dest, edge_index, subdivide):
    item, = read_gz(source)
    route = item['trace']
    parent = digest(route)
    assert parent == item['trace_sha256']
    edge = [route['entry'], *route['steering']][edge_index]
    base = np.asarray(route['root_frame'])
    gate = ports[route['entry_label']]
    guard = NativeClearance(gate,base[:,0],np.asarray(route['support_mm']))
    blank = {k: [] for k in ('pitch','roll','z','rest','stiffness')}
    blank['com_mm'] = HEAD_COM_MM
    model = Transitions(blank, pose_clearance=guard.static, feed_clearance=guard.feed)
    endpoints = []
    for k in (edge['knots'][0], edge['knots'][-1]):
        index = register(model,angles_of(base),np.asarray(k['z']),np.asarray(k['commands_mm']).reshape(3,4)/1000,k['scaled_tangent'])
        endpoints.append((index,np.asarray(k['root_mm'])))
    (a,x),(b,y) = endpoints
    forward = model.certify(scene,a,b,base,x,y,fine=True)
    backward = model.certify(scene,b,a,base,y,x,fine=True)
    np.testing.assert_allclose(forward.lower_gaps,backward.lower_gaps,atol=1e-5,rtol=0)
    assert min(forward.lower_gaps)>=5. and min(backward.lower_gaps)>=5.
    replacement = encode_edge(forward,base)
    assert len(replacement['knots']) == len(edge['knots'])
    for old, new in zip(edge['knots'], replacement['knots'], strict=True):
        np.testing.assert_allclose(old['commands_mm'],new['commands_mm'],atol=1e-9,rtol=0)
        np.testing.assert_allclose(old['root_mm'],new['root_mm'],atol=1e-7,rtol=0)
    changes = np.subtract(replacement['gaps_mm'],edge['gaps_mm']).tolist()
    target = route['target_id']
    if subdivide:
        reference = ReferenceClearance(gate,base[:,0],np.asarray(route['support_mm']))
        native_bounds = []
        ref_bounds = []
        records = []
        knots = edge['knots']
        for first, last in zip(knots,knots[1:]):
            ends = [register(model,angles_of(base),np.asarray(v['z']),np.asarray(v['commands_mm']).reshape(3,4)/1000,v['scaled_tangent']) for v in (first,last)]
            i,j = ends
            x,y = np.asarray(first['root_mm']),np.asarray(last['root_mm'])
            model.pose_clearance,model.feed_clearance = guard.static,guard.feed
            plan = model.certify(scene,i,j,base,x,y,fine=True)
            model.pose_clearance,model.feed_clearance = reference.static,reference.feed
            independent = model.certify(scene,i,j,base,x,y,fine=True)
            reverse = model.certify(scene,j,i,base,y,x,fine=True)
            np.testing.assert_allclose(plan.lower_gaps,independent.lower_gaps,atol=1e-5,rtol=0)
            np.testing.assert_allclose(reverse.lower_gaps,independent.lower_gaps,atol=1e-5,rtol=0)
            assert min(plan.lower_gaps) >= 5 and min(independent.lower_gaps) >= 5 and min(reverse.lower_gaps) >= 5
            records.append(dict(phase=edge['phase'],**encode_edge(plan,base)))
            native_bounds.append(list(plan.lower_gaps));ref_bounds.append(list(independent.lower_gaps))
        assert edge_index>0
        route['steering'][edge_index-1:edge_index] = records
    else:
        edge.update(replacement)
    route['cold_edge_parent_sha256'] = parent
    route['cold_edge_index'] = edge_index
    if subdivide:
        route['explicit_segment_waypoints'] = True
    key = target+'_'+parent[:12]
    save(dest/(key+'.receipt.json.gz'),[dict(study='cold_interval_reconstruction',trace_sha256=digest(route),trace=route)])
    row = dict(id=target,port=route['entry_label'],completed=True,parent_sha256=parent,
               segment=edge_index,change_in_swept_bounds_mm=changes,checks={'cold_solved_interval':1})
    if subdivide:row.update(native_bounds_mm=native_bounds,independent_bounds_mm=ref_bounds,explicit_segments=len(records))
    save(dest/(key+'.json'),row)
    print(key, 'swept bound correction (mm)', changes,flush=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('cad','ports','output'):p.add_argument(arg,type=Path)
    p.add_argument('--edge',type=int,required=True)
    p.add_argument('--subdivide',action='store_true',help='Retain the interior winch commands as explicit waypoints and compare both CAD clearance methods on each segment.')
    p.add_argument('sources',nargs='+',type=Path)
    args=p.parse_args();wing=Wing(args.cad);port_map=gates(wing,args.ports)
    for filename in args.sources:rebuild(wing,port_map,filename,args.output,args.edge,args.subdivide)
