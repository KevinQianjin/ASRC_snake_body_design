"""Bound straight insertion independently of triangle-mesh distance traversal."""

import numpy as np
from scipy.spatial import ConvexHull

from active_motion import Edge, Knot, Rejected
from inspection_checks import (CAD_DEFLECTION_MM, HEAD_GUARD_CORNERS, MIN_GAP_MM, REAR_RADIUS_MM,
                               capsule_strip, exterior_shift, frame_root_axis, rear_end)
from rod_catalog import BODY_RADIUS_MM


def tube_bound(tank, nodes, move, radius, label):
    """Use the distance field's 1-Lipschitz bound on each swept centerline cell."""
    centers = .5*(nodes[:-1]+nodes[1:]+move)
    along = .5*np.diff(nodes,axis=0)
    across = np.broadcast_to(.5*move,along.shape).copy()
    low, high = tank.vertices.min(axis=0), tank.vertices.max(axis=0)
    reserve = radius + CAD_DEFLECTION_MM
    best = np.inf
    for _ in range(26):
        reach = np.maximum(np.linalg.norm(along+across,axis=1),np.linalg.norm(along-across,axis=1))
        distance = np.linalg.norm(centers-np.clip(centers,low,high),axis=1)
        near = distance < MIN_GAP_MM+reserve+reach
        distance[near] = tank.point_gap(centers[near])
        if np.any(near & (distance-reserve < MIN_GAP_MM)):
            raise Rejected(label+"_swept_point_violation")
        bound = distance-reserve-reach
        certified = bound >= MIN_GAP_MM
        if certified.any():
            best = min(best, float(bound[certified].min()))
        if certified.all():
            return best
        if len(centers) > 22000:
            break
        keep = ~certified
        centers, along, across = centers[keep],along[keep],across[keep]
        split_along = np.linalg.norm(along,axis=1) >= np.linalg.norm(across,axis=1)
        along[split_along] *= .5
        across[~split_along] *= .5
        half = np.where(split_along[:,None],along,across)
        centers = np.concatenate((centers-half,centers+half))
        along, across = np.tile(along,(2,1)), np.tile(across,(2,1))
    raise Rejected(label+"_swept_interval_open")


def clips_triangle(polygon, planes, clearance):
    for plane in planes:
        signed = polygon @ plane[:3] + plane[3] - clearance
        if np.all(signed > 1e-10):
            return False
        if np.all(signed <= 1e-10):
            continue
        clipped = []
        for i, now in enumerate(signed):
            before = signed[i-1]
            cut = (before > 1e-10) != (now > 1e-10)
            if cut:
                ratio = np.clip(before/(before-now),0.,1.)
                clipped.append(polygon[i-1]+ratio*(polygon[i]-polygon[i-1]))
            if now <= 1e-10:
                clipped.append(polygon[i])
        polygon = np.asarray(clipped)
    return True


def head_bound(tank, head, frame, move, refine=False):
    corners = HEAD_GUARD_CORNERS @ frame.T + head
    shell = np.concatenate((corners,corners+move))
    planes = ConvexHull(shell).equations
    tri = tank.mesh.triangles
    span = (42. if refine else MIN_GAP_MM)+CAD_DEFLECTION_MM+1e-8
    a, b = shell.min(axis=0), shell.max(axis=0)
    if not hasattr(tank,"triangle_bounds"):
        tank.triangle_bounds = tri.min(axis=1), tri.max(axis=1)
    lows, highs = tank.triangle_bounds
    keep = np.all((lows <= b+span) & (highs >= a-span),axis=1)
    nearby = tri[keep]
    low_signed = (nearby @ planes[:,:3].T + planes[:,3]).min(axis=1)

    def blocked(margin):
        # The offset half-spaces contain the true rounded clearance volume.
        possible = nearby[~np.any(low_signed>margin+1e-8,axis=1)]
        return any(clips_triangle(triangle,planes,margin+1e-8) for triangle in possible)

    low, high = MIN_GAP_MM,42.
    if blocked(low+CAD_DEFLECTION_MM):
        if blocked(0.):
            raise Rejected("head_swept_intersection")
        raise Rejected("head_swept_clearance_open")
    if refine:
        for _ in range(8):
            split = .5*(low+high)
            if blocked(split+CAD_DEFLECTION_MM):
                high = split
            else:
                low = split
    return low


def straight_clearance(tank, nodes, frame, axis, stroke):
    motion = stroke*axis
    exterior = nodes-motion
    body = tube_bound(tank,exterior,motion,BODY_RADIUS_MM,"body")
    head = head_bound(tank,exterior[-1],frame,motion)
    tube = np.array((rear_end(nodes[0],axis),nodes[0]))
    rear = tube_bound(tank,tube,np.zeros(3),REAR_RADIUS_MM,"rear")
    return body,head,rear


def verified_entry(tank, model, base, rail, index, offset):
    key, sample = model.get(index,index,0.)
    axis = base[:,0]
    root = rail + offset*axis
    world = root+sample.nodes@base.T
    frame = base@sample.frames[-1]
    stroke = exterior_shift(world,frame,axis)
    if stroke > 1500.:
        raise Rejected("feed_stroke")
    gaps = straight_clearance(tank,world,frame,axis,stroke)
    tangent = model.check_tangent(key,sample)
    knots = Knot(sample,root-stroke*axis,gaps,tangent), Knot(sample,root,gaps,tangent)
    return Edge(knots,gaps,0.,0.,2)


def bounded_feed(tank, nodes, frame, delta):
    axis = frame_root_axis(nodes)
    if np.linalg.norm(delta-(axis@delta)*axis)>1e-7:
        raise Rejected("non_axial_feed")
    root = nodes[0] + (delta if axis@delta>0. else 0.)
    return (tube_bound(tank,nodes,delta,BODY_RADIUS_MM,"body"),
            head_bound(tank,nodes[-1],frame,delta),
            tube_bound(tank,np.array((rear_end(root,axis),root)),np.zeros(3),REAR_RADIUS_MM,"rear"))


def bounded_pose(tank, nodes, frame):
    axis = frame_root_axis(nodes)
    root = nodes[0]
    return (capsule_strip(tank,nodes,np.zeros(3),BODY_RADIUS_MM),
            head_bound(tank,nodes[-1],frame,np.zeros(3),refine=True),
            tube_bound(tank,np.array((rear_end(root,axis),root)),np.zeros(3),REAR_RADIUS_MM,"rear"))
