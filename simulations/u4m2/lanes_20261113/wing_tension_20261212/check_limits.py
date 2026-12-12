"""Apply each acceptance gate to identical recorded commands without clipping."""
from limits import OUT,limit,read_gz,save,np
import rod_catalog,active_motion,verify_receipts
from rod_catalog import InspectionPlant,HEAD_COM_MM,equilibrium
from underside import read
import sys

def check():
    holds=read_gz(OUT/"starts.json.gz")["states"]
    trials=[]
    for name in ("A2-045_infN_unb0p2m1","A1-023_infN_unb0p2m1","A1-047_infN_unb0p1m1"):
        state=holds[name]
        angle=state["bend"][-1]
        assert angle>27.
        result=dict(case=name,angle_deg=angle,peak_N=max(state["tension"]))
        for key,cap,free in [("original",30.,False),("force_only",np.inf,False),("both_removed",np.inf,True)]:
            with limit(cap,free):
                for m in (rod_catalog,active_motion,verify_receipts):
                    assert m.M6_SCREEN_DEG==(np.inf if free else 27.)
                    assert m.ROPE_PLANNER_CEILING_N==cap
                    assert m.ROPE_FLOOR_N==2.5
                plant=InspectionPlant(HEAD_COM_MM)
                plant.orient(np.array(state["base"]))
                hold,reason=equilibrium(plant,np.array(state["z"]),np.array(state["rest"]).reshape(3,4)/1000.)
                result[key]=reason
                if free:
                    assert hold is not None and reason=="accepted"
                    np.testing.assert_allclose(state["z"],hold["z"],rtol=0.,atol=3.e-7)
                    np.testing.assert_allclose(state["tension"],hold["tension"],rtol=0.,atol=2.e-6)
                    assert abs(hold["bend"][-1]-angle)<1.e-5
                    assert hold["stiffness"]>1.e-7 and hold["residual"]<=2.e-7
                else:
                    assert hold is None and reason==("rope_force" if max(state["tension"])>cap else "m6_module_rotation")
            for m in (rod_catalog,active_motion,verify_receipts):
                assert m.M6_SCREEN_DEG==27. and m.ROPE_PLANNER_CEILING_N==30.
        trials.append(result)
        print(result)
    dest=OUT/"upward/gate_controls.json"
    if "--record" in sys.argv:save(dest,trials)
    else:assert read(dest)==trials
if __name__=="__main__":check()
