from roll_family import *
def slowly(r,deg):
    p=points(r)
    frame0=frame(p)
    dr=deg/int(np.ceil(abs(deg)/8.))
    q=r
    for j in range(1,int(round(deg/dr))+1):
        try:q=roll_about_axis(q,dr)
        except (ValueError,np.linalg.LinAlgError):return None,1e7
        q,err=aim(q,p,steps=5)
        if q is None:return None,1e7
    return q,err
def solve(env,sets):
    for name in sets:
        kk=list(map(key,name.split(',')))
        if any((Z/'cases').glob('*_'+name+'.npz')):continue
        low='A1' in kk[0]
        for j,(sample,dims) in enumerate(([("s_136",""),("s_138",""),("z1_140,142","z")] if low else [('h0_233,236,239,242','z' if kk[0]<'A2-032' else ''),('e5_260,263','z' if kk[0]<'A2-032' else ''),('e0_26,29','' if kk[0]<'A2-032' else 'z')])):
            st=graft(env,kk,sample,dims)
            source=st[len(kk)//2];done=False
            for i,deg in enumerate(([8.,-8.,19.,-19.] if low else [90.,-90.,45.,-45.,24.,-24.])):
                try:
                    q,err=slowly(source,deg)
                    if q is None or err>16:continue
                    print('TURN',name,sample,deg,round(err,3),frame(points(q))[:,1].round(2),compact([q]).round(2),flush=True)
                    if seek(env,kk,'tr'+str(j)+'v'+str(i),q,2,steps=22,ev=2,trust=28.):
                        done=True;break
                except Exception:traceback.print_exc()
            if done:break
if __name__=='__main__':solve(Scene(),sys.argv[1:])
