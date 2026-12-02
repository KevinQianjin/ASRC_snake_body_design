"""Refit a downward fold with bounded tensions and an actual fixed-winch solve at every gravity step."""
import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation

from port_study import Wing
from active_motion import Rejected
from gravity_turn import keeping_gravity
from rod_catalog import FixedWinch, equilibrium


def projected(plant,old,new,z,force):
    original=z.copy();forces=np.clip(force.ravel(),2.8,29.5)
    start=np.array(old[1]);end=np.array(new[1]);theta=np.arccos(np.clip(start@end,-1.,1.))
    axis=np.cross(start,end)
    if np.linalg.norm(axis)<1e-9:
        axis=np.cross(start,np.eye(3)[np.argmin(abs(start))])
    axis/=np.linalg.norm(axis)
    reached=0.;rest=None
    while theta-reached>1e-7 or rest is None:
        progressed=False
        for step in (14.,5.,1.4):
            angle=min(theta,reached+np.radians(step))
            up=Rotation.from_rotvec(axis*angle).apply(start)
            plant.orient(keeping_gravity(new,up));drive=FixedWinch(plant)
            f=forces.reshape(3,4);H=plant.hessian(z,f);G=plant.evaluate(z,f)[1]
            D=solve(H,-np.column_stack((plant.control_jacobian(z).T,G)),assume_a="sym")
            # Twist, bending and extension are generalized coordinates in the material frame.
            weights=np.tile([1.,1.,1.,6.],len(z)//4)
            matrix=np.vstack((weights[:,None]*D[:,:12],.002*np.eye(12)))
            rhs=np.r_[weights*(.55*(original-z)-D[:,-1]),np.zeros(12)]
            df=lsq_linear(matrix,rhs,bounds=(np.maximum(-8.,2.65-forces),np.minimum(8.,29.65-forces)),method="bvls",tol=2e-8).x
            desired=forces+df
            next_rest=drive.drive.inverse(z,desired.reshape(3,4));guess=z+D@np.r_[df,1.]
            for _ in range(5):
                try:candidate,residual,_=drive.solve(guess,next_rest)
                except (ValueError,RuntimeError,np.linalg.LinAlgError):break
                realized=drive.drive.force(candidate,next_rest)
                if realized.min()>=2.505 and realized.max()<=29.985 and residual<=2e-7:
                    z,forces,rest=candidate,realized.ravel(),next_rest
                    reached=angle;progressed=True;break
                clipped=np.clip(realized,3.1,29.1)
                next_rest=drive.drive.inverse(candidate,clipped);guess=candidate
            if progressed:break
        if not progressed:raise Rejected("downward_load_projection_stalled")
    plant.orient(new)
    state,why=equilibrium(plant,z,rest)
    if state is None:raise Rejected("downward_load_projection_"+why)
    return state
