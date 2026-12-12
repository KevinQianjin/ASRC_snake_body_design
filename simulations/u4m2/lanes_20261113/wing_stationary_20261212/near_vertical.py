from turn_seeds import *
def tilt(value,pressure=1.):
    def more(b,x,it):
        A=np.r_[left(b[:,0])[1],[0.,0.,0.]]
        return A[None],np.r_[(b[1,0]-value)*100.],np.r_[pressure]
    return more
def trial(env,group,skew,origin="tr0v0_245,248,251",source='trial',ev=1):
    kk=list(map(key,group.split(',')))
    flip='z' if (kk[0]<'A2-032')!=(load_views(origin,source)[0][0]<'A2-032') else ''
    init=graft(env,kk,origin,flip,source)
    v='y'+str(round(100*skew))+origin.split('_')[0]
    return seek(env,kk,v,init,1,ev=ev,steps=22,steer=tilt(skew),trust=25.,damping=.11)
def main(env):
    for group in sys.argv[1:]:
        for angle in [.64,.55,.72,.47]:
            if trial(env,group,angle):break
if __name__=='__main__':main(Scene())
