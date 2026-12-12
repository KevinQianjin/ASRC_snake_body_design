"""Numerical lower bounds for transfer time within a fixed set of exposure visits.

The robot must move the root and the stationary support and change its frame.
The bound omits routing obstacles, heading interpolation, load and braking, so
it cannot be used as a mission duration. Half-turns are tested at endpoints only.
"""
from setback import *

def half(x):
    return dict(x,base=x['base']@np.diag([1.,-1.,-1.]),rest=np.roll(x['rest'].reshape(-1,4),2,axis=1).ravel())
def angle(a,b):
    return np.rad2deg(Rotation.from_matrix(a['base'].T@b['base']).magnitude())
def metrics(a,b):
    d0=np.linalg.norm(a['root']-b['root'])/30.
    d1=max(d0,np.linalg.norm(rear(a)-rear(b))/30.)
    d2=max(abs(a['rest']-b['rest']))/12.
    d3=angle(a,b)/10.
    return [d0,max(d0,d2,d3),max(d1,d2,d3),link_time(a,b)]
def evaluate(ends):
    n=sorted(ends)
    for a,b in ends.values():assert fn(a)==fn(b)
    pairs=[(x,y,ends[x][0],ends[y][0]) for x,y in itertools.combinations(n,2)]
    maps=[{}for _ in range(7)]
    for x,y,a,b in pairs:
        row=metrics(a,b)
        alt=metrics(a,half(b))
        for data,c in zip(maps,row+list(np.minimum(row,alt)[1:])):
            data[(x,0,y,0)]=c
    for tag,values in zip(['Root','Root plus frame','With rear','Current endpoints','Half-turn without rear','Half-turn with rear','Half-turn chord time'],maps):
        tour,info=physical_order(ends,values)
        print(tag,round(info['objective_s'],5),'s',flush=True)

def quantify(name):
    plan=read(Z/(name+'.json'))
    window=endpoint_options(plan,grid=8) if not name.endswith('tuned') else endpoint_options(plan,retimed=True)
    heights={t:120. for t in window}
    for h in [120.,200.,300.]:
        trial=relocate(window,{t:min(h,x[0]) for t,x in window.items()})
        print('Reference exposure floor (mm)',h,flush=True)
        evaluate(trial)
if __name__=='__main__':quantify(sys.argv[1])
