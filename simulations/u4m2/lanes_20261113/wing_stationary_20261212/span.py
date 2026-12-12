from patches import *
def middle(env):
    options=['134,138','136,138','138,140','138,142','134,136,138','138,140,142']
    sources=[('s_138',''),('z0_134,136',''),('z1_140,142','z'),('z1_140,142',''),('z0_134,136','z'),('s_140',''),('k0_132,134',''),('s_136','')]
    for j,(name,flip) in enumerate(sources):
        for text in options[:4]:
            kk=list(map(key,text.split(',')))
            init=graft(env,kk,name,flip)
            if seek(env,kk,"r"+str(j),init,2,steps=18,ev=2):return
if __name__=="__main__":
    env=Scene()
    middle(env)
