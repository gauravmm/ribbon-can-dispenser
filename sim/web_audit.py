"""Check for contact with the simplified centre web at stored poses, without integrating."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import mujoco as mj
import numpy as np
from recording import History

def probe(path):
    h=History(path)
    m,d=h.model,h.data
    web=m.geom("baseWeb1").id
    n=0
    for s in h.states:
        # mjSTATE_INTEGRATION begins with time and qpos.
        d.qpos[:]=s[1:m.nq+1]
        mj.mj_kinematics(m,d)
        mj.mj_camlight(m,d)
        mj.mj_fwdPosition(m,d)
        if web in d.contact.geom: n+=1
    return len(h.times), n
if __name__=="__main__":
    paths=[p.parent for p in Path("runs").glob("v9*/*/history.npz")]
    with ProcessPoolExecutor(10) as pool:
        r=list(pool.map(probe,paths))
    print(len(paths),np.sum(r,axis=0),[str(p) for p,(_,n) in zip(paths,r) if n])
