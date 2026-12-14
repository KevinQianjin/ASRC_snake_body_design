from check_u import *
from studio_paths import extrusion
import hashlib
from shapely.geometry import Point
P=json.load(open(root/'Checks'/'plates.json'))
def run(plate):
    code='PL0'+str(plate)
    loc=Path('studio')/code
    arr=extrusion(str(loc.resolve()))
    arr=arr[(arr[:,5]>=.19)&(arr[:,5]<1.41)&(arr[:,4]>.01)]
    items=json.loads((Path('records')/(code+'.json')).read_text())['items']
    rows=[]
    for item in items[:2]:
        n=int(item['id'][-1])
        if (plate==4 and n==1) or (plate==7 and n==2):continue
        assert item['part']=='B19'
        for x,y in itertools.product([6.8,-6.8],[-19.6,19.6]):
            ctr=(np.array(item['transform'])@[x,y,0,1])[:2]
            a=arr[np.linalg.norm(arr[:,:2]-ctr,axis=1)<9]
            result=[]
            for iz in range(2,15):
                w=a[abs(a[:,5]-iz/10)<1e-4]
                b=w[w[:,6]==0]
                dist=sh.distance(sh.linestrings(b[:,:4].reshape(-1,2,2)),Point(*ctr))-b[:,4]/2
                r=float(dist.min()) if len(dist) else 99.
                for ux,uy,vx,vy,l,z,s,c,d,rad,theta,span,err in w[w[:,6]!=0]:
                    cx,cy=ctr
                    dp=(s*(math.atan2(cy-d,cx-c)-theta))%(2*math.pi)
                    da=min(math.hypot(ux-cx,uy-cy),math.hypot(vx-cx,vy-cy))
                    if dp<=span:da=min(da,abs(math.hypot(cx-c,cy-d)-rad))
                    r=min(r,da-l*.5)
                result.append((iz/10,r))
            assert all(1<r<2.5 for z,r in result)
            # Consider an ideal cone, infinite stiffness and layers with rectangular profiles.
            def seated(dia):
                return min((round(z-.1,3) if z>.21 else 0)+r-dia/2 for z,r in result if r<dia/2)
            rows.append(dict(id=code+'-0'+str(n),loc=[x,y],layer_top_and_radius=result,head_38=seated(3.8),head_40=seated(4.),head_42=seated(4.2)))
    print(code,len(rows),[round(min(q[k]for q in rows),5)for k in ['head_38','head_40','head_42']],[(round(z,2),round(r,4))for z,r in rows[0]['layer_top_and_radius']],flush=True)
    return rows
if __name__=='__main__':
 rows=sum((run(i) for i in (4,5,6,7)),[])
 Path('slice.json').write_text(json.dumps(rows,indent=2))
