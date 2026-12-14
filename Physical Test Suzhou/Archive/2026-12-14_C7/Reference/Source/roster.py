"""One order, unique build IDs and one width decision across both modules."""
from pathlib import Path
import json, os, re, csv, hashlib,shutil,math
from collections import Counter
here=Path.cwd()
kit=Path(os.environ['P'])
ref7=kit/'Reference'
lst=ref7/'Lists'
chk=ref7/'Checks'
Z=Path(os.environ['Z'])
def dump(path,x):path.write_text(json.dumps(x,indent=2,ensure_ascii=True)+'\n')
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(n,header,rows):
    with (lst/(n+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header)
        for r in rows:
            assert len(r)==len(header),(n,r)
            w.writerow(r)
def get_table(name):
    with (lst/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.reader(f))
variants=['K1','K2','K3']
sizes=dict(K1='1.24',K2='1.28',K3='1.32')
choices=['PL'+p+k for p in ['09','12'] for k in variants]
trials=['C7-T01','C7-T02','PL03','JT01','JT02','JT03','C7-T03']
std=['PL04','PL05','PL06','PL07','PL16','PL08','PL09K2','PL15','PL10','PL11','PL12K2','PL13','PL14','PL17']
def run(k):return [p.replace('K2',k)for p in std]
allplates=trials+sum(([p[:-2]+k for k in ['K2','K1','K3']]if p in choices else [p]for p in std),[])
targets=dict(zip(std, 'U1 U2 U3 U4 Tools M5 M5 M5 M5 M6 M6 M6 M6 Ends'.split()))
def module(t):return targets.get(t[:-2]+'K2'if t in choices else t,'Test')
def folder(t):
    if t in trials:return '01_Test'
    b='02_Build/'
    if t in choices:return b+'03_Select_one_pair/'+t[-2:]+'_'+sizes[t[-2:]]+'mm'
    return b+{'U':'01_U','M':'02_M_common','T':'04_Tools','E':'05_Ends_fit_only'}[module(t)[0]]
def kind(t):
    if t in trials:return 'Trial only'
    if t in choices:return 'SELECT '+t[-2:]+' '+sizes[t[-2:]]+' mm'
    return {'U':'Common','M':'Common','T':'Reusable','E':'Fit only'}[module(t)[0]]
def ids(t,n):return t+'-%02d'%n
def fullrow(t,i):
    return jobs[t]['items'][i-1]
def pos(t,i):
    r=fullrow(t,i);k=r['part']
    if t=='C7-T01':return ['Q1 / 1.24','Q2 / 1.28 first','Q3 / 1.32','Inner, base','Inner, head','Outer, base','Outer, head','Root, C7','K2 / 1.28'][i-1]
    if t=='C7-T02':return ['Round, inner','Floor, inner','Round, outer','Floor, outer'][(i-1)//2]if i<9 else ('Root, C6 control'if i<12 else 'Root, C7')
    if t=='C7-T03':return ['J5 head / B23','J5 nut / B06','J6 head / B07','J6 nut / B08','J7 nut / B09','J7 head / N06'][i-1]
    if t=='PL03':return ['U near socket','U far socket','Near retainer','Far retainer'][i-1]
    if t=='JT01':return ['U near','U far','U4 far','U rib 45 deg'][i-1]if i<=4 else 'U ring R'+str(i-4)
    if t=='JT02':return ['M5 near','M5 far','M6 near','M6 far','K2 / 1.28 first','K3 / 1.32','Plain rib','Ring R1','Ring R2','Ring R3','Ring R4','K1 / 1.24'][i-1]
    if t=='JT03':return ['Base section','Head section'][i-1]
    if t=='PL16':return 'G'+str((i-1)//4+1)+' '+['+X','+Y','-X','-Y'][(i-1)%4] if i<=16 else ('W inner' if i==17 else 'V all stations')
    if t=='PL17':return 'Base mount'if i==1 else 'Head adapter'
    if t in choices:return (t[-2:]+' / '+sizes[t[-2:]]+' mm' if i<=4 else 'Plain')+' @ '+str(angles[i-1])+' deg'
    if t in ['PL15','PL10','PL13','PL14']:
        g=([2,1]if t in ['PL15','PL13']else [3,4])[(i-1)//2]
        return f"G{g} / {zs[g-1]:+d} / "+('base'if i%2 else 'head')
    if i<=2:return 'Base disk'if i==1 else {'B23':'Head disk, A','B07':'Head disk, B','B09':'Head disk, C'}.get(k,'Head disk')
    if k=='B04':return 'Rib at '+str(45+(i-3)*90)+' deg'
    if k in ['B05','B12']:return 'Ring R'+str(i-(6 if k=='B05'else 2))+' / '+('base'if i%2 else 'head')
    assert k=='B20'
    return ('Near' if i<15 else 'Far')+' tab / L0'+str((i-11)%4+1)
def secs(s):
    return sum(int(n)*{'h':3600,'m':60,'s':1}[u]for n,u in re.findall(r'(\d+)([hms])',s))
def clock(n):return f'{n//3600:02d}:{n//60%60:02d}:{n%60:02d}'
def stats(tags):return [len(tags),sum(len(jobs[t]['items'])for t in tags),round(sum(jobs[t]['grams']for t in tags),2),clock(sum(secs(jobs[t]['seconds_text'])for t in tags))]
angles=[-22.5,67.5,157.5,247.5,22.5,112.5,202.5,292.5]
zs=[-24,-12,12,24]
jobs={t:read(here/'records'/(t+'.json')) for t in allplates if (here/'records'/(t+'.json')).is_file()}
def feature(k):
    return {'A':'Inner lower','B':'Inner upper','D':'Outer lower','E':'Outer upper','K1':'K1 / 1.24','K2':'K2 / 1.28','K3':'K3 / 1.32','B10':'Plain B10','B19':'Blind B19','B23':'Anchor B23','B04':'U rib','B05':'U ring','B12':'M ring','B20':'Tab','S':'Spacer','V':'Holder V','W':'Holder W'}.get(k,k)
def rel(t):return 'Projects/'+folder(t)+'/'+jobs[t]['filename']
def variant(t,k):return t[:-2]+k if t in choices else t
def inventory():
    assert len(jobs)==25 and len(choices)==6 and len(allplates)==len(set(allplates))
    pr=[];pi=[];units=[];mp={};features=read(Path(os.environ['B'])/'Reference/Checks/placement.json')
    for t in allplates:
        job=jobs[t];f=here/'Projects'/job['filename']
        assert digest(f)==job['sha256']
        out=kit/rel(t);out.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(f,out)
        pr.append([t,kind(t),module(t),len(job['items']),job['grams'],clock(secs(job['seconds_text'])),rel(t),job['sha256']])
        for i,r in enumerate(job['items'],1):
            item=ids(t,i);assert r['id']==item and r['name'].startswith(item+'_')
            assert (ref7/'STL'/r['file']).is_file()
            pi.append([item,t,module(t),kind(t),r['part'],pos(t,i),job['filename'],r['name'],r['file'],*r['center_mm'],rel(t)])
    assert len(set(x[0]for x in pi))==len(pi)
    for t in std:
        if t in ('PL16','PL17'):continue
        for i,r in enumerate(jobs[t]['items'],1):
            n=int(t[2:4]);a=['01/C01-01','01/C01-02','02/C04-01','02/C04-02'][i-1]if t=='PL15'else next(h for h in features if h.startswith(f'{n:02}/')and h.endswith('-%02d'%i))
            p=features[a];assert p['module']==module(t)
            v={k:ids(variant(t,k),i)for k in variants}
            names={k:fullrow(variant(t,k),i)['file']for k in variants}
            for key,item in v.items():mp[item]=dict(module=p['module'],item=item,STL=names[key],feature=p['feature'],assembly_from_stl=p['assembly_from_stl'])
            units.append(['LOC%03d'%(1+len(units)),module(t),p['feature'],*v.values(),*names.values()])
    assert len(units)==116 and len(mp)==148
    assert [len(set(u[j]for u in units))for j in (3,4,5)]==[116]*3
    table('Plate_runs',['plate','scope','module','count','grams','hh_mm_ss','project','sha256'],pr)
    table('Part_index',['part_id','plate','module','scope','part','use','project','Bambu_object','STL','X_mm','Y_mm','path'],pi)
    table('Installed_116',['slot','module','use','K1_124','K2_128','K3_132','K1_STL','K2_STL','K3_STL'],units)
    dump(chk/'placement.json',mp)
    dump(chk/'plates.json',jobs)
    print('trial, build, full',stats(trials),stats(std),stats(trials+std),'objects',len(pi))
    for v in variants:print(v,stats(run(v)))
if __name__=='__main__':inventory()
