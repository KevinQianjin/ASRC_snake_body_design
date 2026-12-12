"""First-order screening only. Check how local changes in tension move the probe."""
from anchored import *
from scipy.optimize import linprog
from guards import frame
def run():
    env=Scene();p=InspectionPlant(HEAD_COM_MM)
    sources=loaded()
    out=[]
    for k in list(sources):
        r=sources[k];f=r['tension']
        P,m,dp,dm,H,D=diff(p,r['z'],f,r['base'],r['root'])
        df=dp[:,:,:12]
        C,x=supporting(p,r['z'],D,m,LIM[1:],12)
        g=body(env.G,P,df,.10,5.)
        v=probe(env.G,P,df,.10,5.)
        A=np.vstack([C,g[0],v[0]])
        b=np.r_[x,g[1],v[1]]
        J=df[49]+66*frame(df)[:,0]
        P0=P[49]+66*frame(P)[:,0]
        peers=[]
        for key,other in sources.items():
            if key[:2]!=k[:2] or np.linalg.norm(np.subtract(env.t[key]['center_mm'],env.t[k]['center_mm']))>200:continue
            M,sl=optics(env.w,env.g,env.t[key],P,df,.02,60.)
            res=linprog(np.zeros(12),-np.vstack([A,M]),np.r_[b,sl],bounds=list(zip(2.507-f,25.992-f)),method='highs')
            if res.success:peers.append(key)
        out.append(dict(id=k,potential=len(peers),neighbors=' '.join(peers),axis_x=r['base'][0,0],axis_y=r['base'][1,0],axis_z=r['base'][2,0]))
        print(k,len(peers),' '.join(peers),flush=True)
        if len(out)%10==0:csvout(Z/'trial'/'linear.csv',out)
    csvout(Z/'trial'/'linear.csv',out)
if __name__=='__main__':run()
