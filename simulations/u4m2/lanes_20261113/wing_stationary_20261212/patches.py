from clusters import *
def center(env):
    for tagset in ['135,137','139,141','137,139','141,143','133,135,137','134,136','138,140','140,142','138,142','136,138','162,164','164,166','162,164,166','160,162,164','139,141,143','137,141','136,140']:
        kk=list(map(key,tagset.split(',')))
        if any((Z/'cases').glob('*_'+tagset+'.npz')):continue
        R=env.t[kk[0]]['center_mm'][0]>0
        back=np.mean([env.t[k]['center_mm'][2] for k in kk])<-4.
        far=kk[-1]>='A1-060'
        cluster=[(k,None) for k in [kk[-1],kk[0]]]
        ext=[('m3_129,131,133,135','' if R else 'x'),('a_143,145,147,149','' if R else 'x'),('k0_132,134','x' if R else ''),('k1_144,146','x' if R else '')]
        if far:ext=[('a_166,168,170',''),('m2_161,163,165,167','x'),('g0_158,160,162','')]
        for j,(name,rev) in enumerate(cluster+ext):
            try:
                ref=loaded()[name] if rev is None else graft(env,kk,name,rev)
                if seek(env,kk,"z"+str(j),ref,1 if j in (0,2,3) else 2,ev=2,steps=15):break
            except Exception:traceback.print_exc()
def corners(env):
    for name in ['245,248','251,254','257,260','260,263','23,26','254,257','242,245','248,251','251,254,257','245,248,251','26,29','245,248,251,254']:
        kk=list(map(key,name.split(',')))
        if any((Z/'cases').glob('*_'+name+'.npz')):continue
        back=kk[0]>'A2-020'
        for j,x in enumerate(['h0_29,212','h0_233,236,239,242','h0_212,215,218','d_221,224,227,230',kk[0],kk[-1]]):
            if j in [0,2,3]:flip=back
            if j==1:flip=not back
            if j<4:init=graft(env,kk,x,'z' if flip else '')
            else:init=loaded()[x]
            if seek(env,kk,'e'+str(j),init,1 if j in (0,2,4) else 2,ev=1,steps=16):break
if __name__=='__main__':
    e=Scene()
    if sys.argv[1]=='T':corners(e)
    else:center(e)
