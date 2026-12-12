from trials import *
def series(env,groups,var="b",spare=.13,steps=36,**opts):
    for kk in groups:
        if any((Z/'trial').glob('*'+var+'_'+short(kk)+'.npz')):continue
        default=dict(steps=steps,spare=spare,view=.17,low=2.56,force=.05,angle=.08,stop_after=2)
        default.update(opts)
        group_test(env,kk,var,**default)
def runs():
    parts=panels()
    s=[]
    for g in 'LR':
        p=parts[g];n=0
        for m in [4,4,4,4,3,3,4,4,4,4]:
            s.append(p[n:n+m]);n+=m
    return s
def fullroof(m=9):
    p=panels()
    return [q for g in ["T0","T1","T2"] for q in [p[g][:m],p[g][21-m:]]]+[p[g] for g in ["E","W"]]
if __name__=="__main__":
    e=Scene()
    series(e,runs())
    series(e,[panels()['B'][:2]]+fullroof(10),steps=27)
