"""Independently reconstruct locked-winch states shared by gravity-equivalent CAD placements."""
from collections import OrderedDict
import numpy as np

from port_study import NativeClearance
from active_motion import Transitions
from rod_catalog import HEAD_COM_MM,root_frame
from solve_routes import angles_of,register
from validate_turn import ReferenceClearance


class Families:
    def __init__(self,maximum=5):
        self.maximum=maximum
        self.families=OrderedDict()
        self.physical=OrderedDict()

    def checked_states(self,base):
        signature=tuple(np.round(base[1],10))
        if signature not in self.physical:
            if len(self.physical)>=self.maximum:self.physical.popitem(last=False)
            clean={k:[] for k in ("pitch","roll","z","rest","stiffness")};clean["com_mm"]=HEAD_COM_MM
            self.physical[signature]=(base[1].copy(),(Transitions(clean),{},{}))
        old,values=self.physical[signature]
        np.testing.assert_allclose(old,base[1],rtol=0.,atol=1.1e-10)
        self.physical.move_to_end(signature)
        return values

    def recheck(self,wing,gate,route):
        base=np.asarray(route["root_frame"]);signature=tuple(np.round(base[1],10))
        if signature in self.families:
            self.families.move_to_end(signature)
        else:
            if len(self.families)>=self.maximum:self.families.popitem(last=False)
            angles=angles_of(base)
            blank={k:[] for k in ("pitch","roll","z","rest","stiffness")};blank["com_mm"]=HEAD_COM_MM
            self.families[signature]=(Transitions(blank),angles,{})
        model,angles,cache=self.families[signature]
        np.testing.assert_allclose(root_frame(angles[0],angles[2])[1],base[1],rtol=0.,atol=1.1e-10)
        # Only gravity-local equilibria and their stiffness can carry across placements.
        # Every world-space pose, swept surface, port, rear support and root stroke is tested again.
        check=ReferenceClearance(gate,base[:,0],np.array(route["support_mm"]))
        model.pose_clearance=check.static;model.feed_clearance=check.feed

        def endpoint(k):
            z=np.array(k["z"]);rest=np.array(k["commands_mm"])
            sig=z.tobytes(),rest.tobytes()
            if sig not in cache:cache[sig]=register(model,angles,z,rest.reshape(3,4)/1000.,k["scaled_tangent"])
            return cache[sig],np.array(k["root_mm"])

        audit=[]
        for edge in (route["entry"],*route["steering"]):
            a,x=endpoint(edge["knots"][0]);b,y=endpoint(edge["knots"][-1])
            fwd=model.certify(wing,a,b,base,x,y,fine=True)
            rev=model.certify(wing,b,a,base,y,x,fine=True)
            np.testing.assert_allclose(fwd.lower_gaps,edge["gaps_mm"],atol=1e-5,rtol=0.)
            np.testing.assert_allclose(rev.lower_gaps,fwd.lower_gaps,atol=1e-5,rtol=0.)
            if len(fwd.pieces)!=len(edge["knots"]) or len(rev.pieces)!=len(fwd.pieces):
                raise ValueError("Independent adaptive knot counts differ")
            for saved,one,two in zip(edge["knots"],fwd.pieces,reversed(rev.pieces),strict=True):
                for k in (one,two):
                    np.testing.assert_allclose(saved["z"],k.sample.z,atol=2e-7,rtol=0.)
                    np.testing.assert_allclose(saved["root_mm"],k.root,atol=1e-7,rtol=0.)
            audit.append(dict(forward_knots=len(fwd.pieces),reverse_knots=len(rev.pieces),lower_gaps_mm=list(fwd.lower_gaps)))
        return audit
