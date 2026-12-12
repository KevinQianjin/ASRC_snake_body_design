from near_vertical import *
def more(e,groups):
    for name in groups:
        ks=list(map(key,name.split(',')))
        if any((Z/'cases').glob('*_'+name+'.npz')):continue
        pos=ks[0]<'A2-032'
        for i,base in enumerate(['tr2v1_245,248,251','tr2v0_245,248,251','tr0v1_245,248,251','tr0v0_245,248,251']):
            r=graft(e,ks,base,'z' if pos else '','trial')
            if seek(e,ks,"w"+str(i),r,2,ev=1,steps=19,trust=32.,damping=.044):break
if __name__=='__main__':more(Scene(),sys.argv[1:])
