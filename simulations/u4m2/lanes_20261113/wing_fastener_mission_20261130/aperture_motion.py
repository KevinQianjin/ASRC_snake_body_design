"""Bound loaded-body insertion and inboard motion through the measured Area 1 cutout."""

from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon

from aim_windows import box_margin
from wing_scene import HERE
sys.path.insert(0,str(HERE.parent/"active_fastener_aim_20261130"))
from active_motion import Edge,Knot,Rejected
from inspection_checks import CAD_DEFLECTION_MM, MIN_GAP_MM, REAR_EXPOSURE_LIMIT_MM, REAR_RADIUS_MM
from rod_catalog import BODY_RADIUS_MM, COIL_PLANE_MM
from sweep_bounds import clips_triangle, tube_bound


def corners(probe,head,frame):
    half = .5*probe.span
    local = np.array([(x,a*half[0],b*half[1]) for x in (0.,COIL_PLANE_MM)
                      for a in (-1.,1.) for b in (-1.,1.)])
    return local@frame.T+head


def clips_after(wing,shell,clearance=MIN_GAP_MM):
    """A no-intersection certificate for the whole translated head plus reserve."""
    plane = ConvexHull(shell).equations
    radius=clearance+CAD_DEFLECTION_MM+1e-8
    lo,hi=shell.min(axis=0)-radius,shell.max(axis=0)+radius
    near = wing.tri[np.all((wing.low_tri<=hi)&(wing.high_tri>=lo),axis=1)]
    signed=(near@plane[:,:3].T+plane[:,3]).min(axis=1)
    return not any(clips_triangle(t,plane,radius) for t in near[~np.any(signed>radius,axis=1)])


def body_margin(wing,nodes):
    """Replay the five-point segment bound, with a broad phase for exterior points."""
    segments=np.diff(nodes,axis=0)
    points=(nodes[:-1,None,:]+np.linspace(0.,1.,5)[None,:,None]*segments[:,None,:]).reshape(-1,3)
    padding=np.repeat(np.linalg.norm(segments,axis=1)/8.,5)+BODY_RADIUS_MM+CAD_DEFLECTION_MM
    distance=np.linalg.norm(points-np.clip(points,*wing.bounds),axis=1)
    possible=distance-padding<42.
    if np.any(possible):
        distance[possible]=wing.point_gap(points[possible])
    return float(min(42.,np.min(distance-padding)))


def segment_projection(nodes, limit, lower=None):
    """Extract centerline segments that can approach the portal plane."""
    a,b=nodes[:-1],nodes[1:]
    low,high=(np.minimum(a[:,0],b[:,0]),np.maximum(a[:,0],b[:,0]))
    keep=(low<=limit)&(high>=lower) if lower is not None else low<=limit
    a,b=a[keep],b[keep]
    if not len(a):
        return np.empty((0,2,3))
    difference=b-a
    small=abs(difference[:,0])<1e-12
    inverse=np.divide(1.,difference[:,0],out=np.zeros(len(a)),where=~small)
    end=(limit-a[:,0])*inverse
    start=(lower-a[:,0])*inverse if lower is not None else np.where(inverse>=0,-1.,2.)
    f0=np.clip(np.minimum(start,end),0.,1.)
    f1=np.clip(np.maximum(start,end),0.,1.)
    f1[small]=1.
    return np.stack((a+f0[:,None]*difference,a+f1[:,None]*difference),axis=1)


class Gate:
    """The source cutout is real. Its role as an in-service access port is conditional."""

    def __init__(self,wing,probe,marker=None):
        marker=marker or wing.evidence["aperture"]
        if marker is None:
            raise ValueError("No explicit oval source aperture could be found")
        self.wing,self.probe=wing,probe
        self.normal=np.asarray(marker["normal_world"],dtype=float)
        self.normal/=np.linalg.norm(self.normal)
        vertical=np.array([0.,1.,0.])-self.normal*self.normal[1]
        vertical/=np.linalg.norm(vertical)
        self.basis=np.column_stack((self.normal,vertical,np.cross(self.normal,vertical)))
        self.center=np.asarray(marker["center_mm"])@self.basis
        self.x=self.center[0]
        local=np.asarray(marker["outline_mm"])@self.basis
        self.shape=Polygon(local[:,1:])
        if not self.shape.is_valid:
            self.shape=self.shape.buffer(0.)
        if self.shape.geom_type!="Polygon" or self.shape.area<=0.:
            raise ValueError("The source cutout could not be reconstructed as a closed simple wire")
        self.bounds=np.asarray(self.shape.bounds).reshape(2,2)
        core=self.shape.convex_hull
        for inset in (0.,.10,.25,.50,1.,2.):
            inner=core.buffer(-inset)
            if self.shape.covers(inner):
                self.planes=ConvexHull(np.asarray(inner.exterior.coords)[:-1]).equations
                break
        else:
            raise ValueError("No verified convex subset of the source opening")
        self.inner_rims = tuple(Gate(wing, probe, rim) for rim in marker.get("inner_rims", ()))

    def line_offset(self,root,axis):
        return root+(self.x-root@self.normal)/(axis@self.normal)*axis

    def project(self,points,axis):
        return points[...,1:]+((self.x-points[...,0])/axis[0])[...,None]*axis[1:]

    def keeps_inboard(self,head,frame):
        return (corners(self.probe,head,frame)@self.normal).max()<=self.x-MIN_GAP_MM

    def head_ray(self,nodes,frame,axis):
        guard=corners(self.probe,nodes[-1],frame)
        for rim in (self, *self.inner_rims):
            local_axis = axis @ rim.basis
            margin = rim.projected_margin(rim.project(guard @ rim.basis, local_axis), local_axis)
            if margin - CAD_DEFLECTION_MM < MIN_GAP_MM:
                return False
        return True

    def projected_margin(self,points,axis):
        vectors=self.planes[:,:2]
        support=np.ones(len(vectors)) if axis is None else np.hypot((vectors@axis[1:])/axis[0],1.)
        return float((-(points@vectors.T+self.planes[:,2])/support).min())

    def crossing_envelope(self,nodes,axis=None,radius=BODY_RADIUS_MM):
        """Require the tube to clear the outer opening and each measured inner rim."""
        return min(rim.rim_envelope(nodes, axis, radius + CAD_DEFLECTION_MM) for rim in (self, *self.inner_rims))

    def rim_envelope(self,nodes,axis,radius):
        local=nodes@self.basis
        local_axis=axis@self.basis if axis is not None else None
        clips=segment_projection(local,self.x+radius+MIN_GAP_MM,
                                 None if axis is not None else self.x-radius-MIN_GAP_MM)
        projected=self.project(clips,local_axis) if axis is not None else clips[:,:,1:]
        if not len(projected):
            return 1000.
        return self.projected_margin(projected.reshape(-1,2),local_axis)-radius


class Clearance:
    def __init__(self, gate, axis, support):
        self.gate,self.axis,self.support=gate,axis,support
        self.probe=gate.probe

    def static(self,wing,nodes,frame):
        gate=self.gate
        if not gate.keeps_inboard(nodes[-1],frame):
            raise Rejected("head_outside_source_port_plane")
        length=(nodes[0]-self.support)@self.axis
        if length<0. or length>REAR_EXPOSURE_LIMIT_MM:
            raise Rejected("rear_carriage_access")
        portal=gate.crossing_envelope(nodes)
        if portal<MIN_GAP_MM:
            raise Rejected("rod_at_aperture_edge")
        guard=box_margin(wing,self.probe,nodes[-1],frame,np.zeros(3),maximum=42.)
        if guard is None:
            raise Rejected("probe_guard")
        body=min(body_margin(wing,nodes),portal)
        if body<MIN_GAP_MM:
            raise Rejected("body_guard")
        rear=self.rear_gap(wing,nodes[0])
        return body,guard,rear

    def rear_gap(self,wing,root):
        path=np.array([self.support,root])
        portal=self.gate.crossing_envelope(path,radius=REAR_RADIUS_MM)
        if portal<MIN_GAP_MM:
            raise Rejected("rear_at_aperture_edge")
        return min(tube_bound(wing,path,np.zeros(3),REAR_RADIUS_MM,"rear"),portal)

    def feed(self,wing,nodes,frame,delta):
        points=nodes+delta
        a,b=(nodes,points) if delta@self.axis>=0. else (points,nodes)
        if not all(self.gate.keeps_inboard(sample[-1],frame) for sample in (a,b)):
            raise Rejected("feed_leaves_inboard_region")
        body,rear=self.body_and_rear(wing,a,b)
        shell=np.vstack((corners(self.probe,a[-1],frame),corners(self.probe,b[-1],frame)))
        if not clips_after(wing,shell):
            raise Rejected("feed_head_swept_guard")
        return body,MIN_GAP_MM,rear

    def body_and_rear(self,wing,a,b):
        reach=float((b[0]-self.support)@self.axis)
        if reach<0. or reach>REAR_EXPOSURE_LIMIT_MM:
            raise Rejected("rear_carriage_access")
        portal=self.gate.crossing_envelope(b,self.axis)
        if portal<MIN_GAP_MM:
            raise Rejected("swept_aperture_tube")
        body=min(tube_bound(wing,a,b[0]-a[0],BODY_RADIUS_MM,"body"),portal)
        rear=self.rear_gap(wing,b[0])
        return body,rear

    def entry(self,model,view,base,root):
        wing,gate=self.gate.wing,self.gate
        key,pose=model.get(view,view,0.)
        nodes,frame=root+pose.nodes@base.T,base@pose.frames[-1]
        if not gate.keeps_inboard(nodes[-1],frame) or not gate.head_ray(nodes,frame,self.axis):
            raise Rejected("entry_head_projection")
        guard=corners(self.probe,nodes[-1],frame)
        nearest=min((nodes@gate.normal).min()-BODY_RADIUS_MM,(guard@gate.normal).min())
        travel=(gate.x+30.-nearest)/-(self.axis@gate.normal)
        exterior=root-travel*self.axis
        start=nodes-travel*self.axis
        if (exterior-self.support)@self.axis<0.:
            raise Rejected("exterior_travel")
        body,rear=self.body_and_rear(wing,start,nodes)
        if not clips_after(wing,np.vstack((guard,guard-travel*self.axis))):
            raise Rejected("entry_head_swept_guard")
        spring=model.check_tangent(key,pose)
        gaps=(body,MIN_GAP_MM,rear)
        return Edge((Knot(pose,exterior,gaps,spring),Knot(pose,root,gaps,spring)),gaps,0.,0.,2)
