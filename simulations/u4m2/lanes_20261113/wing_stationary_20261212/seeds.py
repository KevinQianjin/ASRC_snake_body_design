from patches import *
def center_to_east(env,ls):
    T=panels()['T2']
    for begin,n in ls:
        ks=T[begin:begin+n]
        if any((Z/'cases').glob('*_'+short(ks)+'.npz')):continue
        mid=begin+n*.5
        for j in [0,1,2,3,4,5,6]:
            dz='z' if mid>=10 else ''
            if j==0:
                source='a_22,25,28,211,214,217,220';flip='x'+dz
            if j==1:source='b_235,238,241,244,247,250,253,256,259,262';flip='x'+('' if dz else 'z')
            if j==2:source='22,25,28,211';flip='x'+dz
            if j==3:source='a_244,247,250,253,256,259,262';flip='x'+('' if dz else 'z')
            if j==4:source='a_223,226,229,232,235,238,241';flip='x'+dz
            if j==5:source='a_22,25,28,211,214,217,220';flip='x'+dz
            if j==6:source='e0_26,29';flip=dz
            k,v=load_views(source)
            h=np.mean([env.t[key]['center_mm'][2] for key in k])
            ix=np.arange(n)+int((len(k)-n)/2)
            if 'z' in flip:ix=ix[::-1]
            st=graft(env,ks,source,flip,idx=ix if j in [4,5,6] and len(ix)<=len(k) else None)
            sol=seek(env,ks,'u'+str(j),st,2,ev=1,steps=21,trust=27.)
            if sol:break
def search(env):
    center_to_east(env,[(14,4),(0,2),(17,2),(14,2),(16,2),(0,5),(10,6),(15,6),(4,6)])
if __name__=='__main__':search(Scene())
