from near_vertical import *
def cover(env):
    work=[('134,136,138',['r0_134,138','z0_134,136','k0_132,134','s_138','s_136']),
    ('132,136',['r0_134,138','z0_134,136','k0_132,134','s_138','s_136']),
    ('130,136',['r0_134,138','z0_134,136','k0_132,134']),
    ('136,138',['r0_134,138','z0_134,136','k0_132,134']),
    ('134,136,138',['s_138','s_136','k0_132,134'])]
    for v,(name,sources) in enumerate(work):
        kk=list(map(key,name.split(',')))
        for i,s in enumerate(sources):
            qs,src=load_views(s)
            for j in range(2 if len(qs)>1 else 1):
                init=graft(env,kk,s,'')
                z0=np.mean([a['root'][2] for a in src])
                if j:
                    init=[dict(r,root=np.r_[r['root'][:2],z0]) for r in init]
                y='edge'+str(v)+str(i)+str(j)
                if seek(env,kk,y,init,3,steps=21,ev=3,control=.002,soft=.002,tilt=.006):return
def rotate(env):
    for name in ['23,26','254,257','257,260','251,254','254,257,260','23,26,29']:
        kk=list(map(key,name.split(',')))
        if any((Z/'cases').glob('*_'+name+'.npz')):continue
        zpos=kk[0]<'A2-021'
        candidates=[('e5_260,263','z' if zpos else ''),('e0_26,29','' if zpos else 'z'),('tr2v1_245,248,251','z' if zpos else '')]
        done=False
        for j,(name,dims) in enumerate(candidates):
            st=graft(env,kk,name,dims)
            for i,yaw in enumerate(([6,-6,13,-13,21,-21] if zpos else [-6,6,-13,13,-21,21])):
                rot=matrix(yaw)
                pivot=np.mean([points(r)[49] for r in st],axis=0)
                q=[dict(r,base=rot@r['base'],root=pivot+rot@(r['root']-pivot)) for r in st]
                ref='yaw'+str(j)+str(i)
                if seek(env,kk,ref,q,2,ev=1,steps=17):
                    done=True;break
            if done:break
if __name__=='__main__':(rotate if sys.argv[1]=='T' else cover)(Scene())
