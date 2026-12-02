"""Check the physical tendon-slot map, gravity equilibrium and tangent at three mirrored poses."""
import argparse
from pathlib import Path
import numpy as np

from port_study import get_baseline, save
from rod_catalog import FixedWinch, HEAD_COM_MM, InspectionPlant, make_record


def check(path):
    base=np.array(path["root_frame"])
    world=np.diag([1.,1.,-1.]);local=np.diag([1.,1.,-1.])
    assert np.array_equal(world@[0.,1.,0.],[0.,1.,0.])
    mirrored=world@base@local
    plant=InspectionPlant(HEAD_COM_MM);plant.orient(mirrored)
    drive=FixedWinch(plant).drive
    offsets=plant.base.offsets3
    permutation=np.linalg.norm((offsets@local)[:,:,None,:]-offsets[:,None,:,:],axis=-1).argmin(axis=2)
    np.testing.assert_array_equal(permutation,np.tile([0,3,2,1],(3,1)))
    trials=[]
    for name,k in (("entry",path["entry"]["knots"][-1]),("intermediate",path["steering"][4]["knots"][-1]),
                   ("acquisition",path["steering"][-1]["knots"][-1])):
        z=(np.asarray(k["z"]).reshape(-1,4)*[-1.,1.,-1.,1.]).ravel()
        f=np.take_along_axis(np.reshape(k["tensions_N"],(3,4)),permutation,axis=1)
        rest=np.take_along_axis(np.reshape(k["commands_mm"],(3,4)),permutation,axis=1)/1000.
        measured=drive.force(z,rest)
        nodes,_,_,_=make_record(plant,z)
        residual=plant.residual(plant.evaluate(z,measured)[1])
        stiffness=drive.stability(z,rest,measured)
        gap=np.max(abs(nodes@mirrored.T-(np.array(k["nodes_mm"])-k["root_mm"])@world.T))
        error=np.max(abs(measured-f))
        assert error<2e-6 and gap<2e-6 and residual<2e-7 and stiffness>0.
        np.testing.assert_allclose(stiffness,k["scaled_tangent"],rtol=3e-5,atol=1e-10)
        trials.append(dict(phase=name,tension_error_N=float(error),centerline_error_mm=float(gap),
                           equilibrium_residual_Nm=float(residual),scaled_tangent=float(stiffness)))
    return dict(parent=path["target_id"],local_rope_slot_permutations=permutation.tolist(),checks=trials)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path)
    a=p.parse_args();save(a.out,check(get_baseline()[1]["A1-065"]))
