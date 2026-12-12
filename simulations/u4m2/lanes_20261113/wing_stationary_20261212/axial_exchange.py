"""Probe additional elevation centres from already reachable tilted mounts."""
from side_transfer import *

def relocate_target(e):
    wall='outer0near0roundwall7'
    anchors=[(251,wall,'end'),(248,wall,'end'),(254,wall,'end'),(230,'alignedfore12q11','paired'),(212,wall,'end'),(23,wall,'end'),(251,'extendleft12q11','paired'),(230,'extendleft12q11','paired'),(212,'alignedfore12q11','paired'),(23,'alignedfore12q11','paired'),(245,wall,'end'),(257,wall,'end')]
    resolved=set()
    for j,(warm,roll) in enumerate([(230,0),(239,0),(224,0),(230,2),(236,2)]):
        for i,(target,family,shape) in enumerate(anchors):
            if (target,family) in resolved:continue
            if j in (1,2,4) and i>3 and i<10:continue
            try:
                with budget(400):
                    if reach(e,family,target,'advaz7q13',shape,roll,'wallmove'+str(i)+'q'+str(j),key(str(warm))):
                        print('New upper target',family,target,flush=True)
                        resolved.add((target,family))
                        if family==wall and target in (251,212,23):return
            except (ValueError,AssertionError,np.linalg.LinAlgError,Cutoff,StopIteration) as err:
                print('Skip',i,j,repr(err)[:61],flush=True)
if __name__=='__main__':relocate_target(Scene())
