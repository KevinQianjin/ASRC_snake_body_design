from patches import *
def test_top(env):
    for group in ['23,26','245,248','251,254','254,257','248,251','245,248,251','251,254,257','23,26,29','257,260,263','245,248,251,254','257,260']:
        keys=list(map(key,group.split(',')))
        if any((Z/'cases').glob('*_'+group+'.npz')):continue
        for j,sample in enumerate(['e5_260,263','s_263','h0_212,215,218']):
            dz='z' if (keys[0]<'A2-020')==(j<2) else ''
            init=graft(env,keys,sample,dz)
            if seek(env,keys,"q"+str(j),init,2,ev=1,steps=20):break
def test_bottom(env):
    A=[('a_13,14,16',''),('k0_120,122,124',''),('k0_146,148,150','z'),('k0_160,162,164','z'),('m2_161,163,165,167','xz')]
    for name in ['136,138','138,142','134,136,138','136,140','138,140,142','132,134,136','132,134,136,138','126,128','124,126,128','144,146,148','142,144,146','154,156,158','141,143,145','143,145,147,149,151']:
        kk=list(map(key,name.split(',')))
        if any((Z/'cases').glob('*_'+name+'.npz')):continue
        for j,(src,flip) in enumerate(A):
            try:
                if kk[0]>='A1-141':flip='' if flip=='z' else 'z' if flip=='' else 'x'
                if int(kk[0][-3:])%2==1:flip=flip[1:] if 'x' in flip else 'x'+flip
                init=graft(env,kk,src,flip)
                if seek(env,kk,'q'+str(j),init,2,ev=2,steps=17):break
            except Exception:traceback.print_exc()
if __name__=='__main__':
    e=Scene()
    (test_top if sys.argv[1]=='T' else test_bottom)(e)
