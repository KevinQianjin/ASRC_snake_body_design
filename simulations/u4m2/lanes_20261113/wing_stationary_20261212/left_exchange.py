"""Add the missing inner-row capture without shifting the oval or moving the fixture."""
from follow_stagger import *
def add_one(e,name):
    led='acrossfiberL20v25'
    mid='acrossfiberL25v31'
    tail='aligneddeepreftail166'
    tests={'lead':[
       (led,152,148,[142,144,150]),(led,152,150,[142,144,148,150]),
       (led,152,148,[142,144,146,148,150]),(led,152,144,[142,150]),(led,152,150,[142,150]),
       (led,152,144,[142,144,146,148,150])],
     'middle':[(mid,164,160,[152,154,162]),(mid,164,162,[152,154,156,158,160,162]),(mid,164,156,[152,154,160,162])],
     'tail':[(tail,164,168,[166,174,176]),(tail,164,166,[166,168,170,172,174,176]),(tail,164,172,[166,168,176])]}
    for i,job in enumerate(tests[name]):
        try:
            with budget(425):
                if approach(e,*job,'next'+name+str(i),retries=3,driver=i%2):return True
        except (AssertionError,ValueError,StopIteration,Cutoff,np.linalg.LinAlgError) as error:
            print('Abandon',name,i,repr(error)[:120],flush=True)
if __name__=='__main__':
    e=Scene()
    for n in sys.argv[1:]:
        if add_one(e,n):break
