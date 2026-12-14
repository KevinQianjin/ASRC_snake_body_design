"""Check the extracted active kit without a slicer or third-party packages."""
from collections import Counter
import csv, hashlib, json, re, sys, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
if not __debug__:
    raise SystemExit("Run without -O to enable the checks.")
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
ref=root/'Reference'
def rows(k):
    with (ref/'Lists'/(k+'.csv')).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))
def read(k):
    return json.loads((ref/'Checks'/(k+'.json')).read_text())
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def unique(k,col,n):
    rr=rows(k)
    assert len(rr)==len(set(r[col]for r in rr))==n,k
    return {r[col]:r for r in rr}
manifest=root/'SHA256SUMS.txt'
if manifest.is_file():
    for line in manifest.read_text().splitlines():
        h,f=line.split('  ',1)
        assert sha(root/f)==h,f
beds=unique('Plate_runs','plate',25)
parts=unique('Part_index','part_id',223)
trials={i for i,r in parts.items()if r['scope']=='Trial only'}
assert len(trials)==55
assert set((root/'Projects').rglob('*.3mf'))=={root/r['project']for r in beds.values()}
regs=read('plates')
assert set(beds)==set(regs)
for bed,p in beds.items():
    f=root/p['project']
    rec=regs[bed]
    objects=[r for r in parts.values()if r['plate']==bed]
    assert int(p['count'])==len(objects)==rec['first_layer']==len(rec['items'])
    assert not rec['support'] and rec['box_delta_mm']<1e-4
    assert f.name==rec['filename'] and sha(f)==p['sha256']==rec['sha256']
    with zipfile.ZipFile(f)as z:
        assert z.testzip() is None and not any('gcode'in i for i in z.namelist())
        model=ET.fromstring(z.read('Metadata/model_settings.config'))
        actual=[o.find('./metadata[@key="name"]').get('value')for o in model.findall('object')]
        assert sorted(actual)==sorted(i['Bambu_object']for i in objects)
    for j,(o,i)in enumerate(zip(objects,rec['items']),1):
        uid=bed+'-%02d'%j
        assert uid==i['id']==o['part_id'] and o['Bambu_object'].startswith(uid+'_')
        assert o['STL']==i['file'] and o['part']==i['part']
        assert (ref/'STL'/o['STL']).is_file()and o['project']==f.name and o['path']==p['project']
        assert i['max_vertex_error_mm']<1e-4
assert {r['STL']for r in parts.values()}==set(f.name for f in (ref/'STL').glob('*.stl'))
assert len({r['STL']for r in parts.values()})==49
options=unique('Size_decisions','option_ID',12)
witnesses=unique('Trial_checks','test_ID',100)
assert {v for r in witnesses.values()for v in r['printed_parts'].split(' / ')}==trials
places=unique('Installed_116','slot',116)
pins=unique('Pin_fit','pin',32)
hard=unique('Hardware_positions','position',300)
assert Counter(i['scope']for i in hard.values())=={'Unloaded trial':242,'HOLD':58}
unique('Trial_bags','ID',29)
unique('Line_gauges','gauge_id',12)
links=unique('Connection_checks','check',988)
for r in [*hard.values(),*links.values()]:
    txt=' '.join(r.values())
    assert not re.search(r'PL(?:09|12)-',txt)
    for uid in re.findall(r'PL\d\d(?:K\d)?-\d\d',txt):
        assert uid in parts,uid
assert len(rows('U_Joint_Checks'))==12
allmaps=read('placement')
active=set()
for n,b in enumerate(('124','128','132'),1):
    k=f'K{n}'
    choice=options['SEL-'+k]
    assert parts[choice['first_check']]['part']=='Q'+str(n)
    for vid in choice['confirm'].split(' / '):
        assert parts[vid]['part']==k and b in parts[vid]['STL']
    pair={choice['M5_or_group'],choice['M6_or_scope']}
    assert pair=={'PL09'+k,'PL12'+k}
    queue={t for t,r in beds.items()if r['scope']in ('Common','Reusable','Fit only')}|pair
    printed={i for i,r in parts.items()if r['plate']in queue}
    col=k+'_'+b
    ids={r[col]for r in places.values()}
    assert len(queue)==14 and len(printed)==136 and len(ids)==116
    assert ids=={i for i in printed if parts[i]['module']not in ('Tools','Ends')}
    assert Counter(parts[i]['module']for i in ids)=={'U1':18,'U2':18,'U3':18,'U4':18,'M5':22,'M6':22}
    active.update(ids)
    for rec in places.values():
        i=rec[col]
        assert parts[i]['STL']==rec[k+'_STL']==allmaps[i]['STL']
        assert parts[i]['module']==rec['module']==allmaps[i]['module']
    for bed in pair:
        for x in range(1,9):
            rec=parts[bed+'-%02d'%x]
            assert (rec['part']==k and b in rec['STL']) if x<5 else rec['part']=='B10'
    assert all(count==4 for count in Counter(v[col]for v in pins.values()).values())
    for i,v in pins.items():
        assert i in hard and hard[i]['sku']=='H04' and v[col] in hard[i]['mate_or_options']
        assert v[col] in ids and v['base_half'] in ids and v['head_half'] in ids
        assert parts[v['base_half']]['part']+parts[v['head_half']]['part']==('DE'if abs(int(v['Z_mm']))==24 else 'AB')
    print(k,'+'.join(sorted(pair)),len(queue),'plates',len(printed),'prints',len(ids),'installed')
assert set(allmaps)==active and len(active)==148
checks=read('Final_fit')
assert all(not r['hits']and r['max_overlap_mm3']<1e-4 for r in checks.values())
assert sum(r['pairs']for r in checks.values())==40228
assert len(read('U_pair_slice'))==24
for t in ('PL10','PL13','PL14','PL15'):
    tracks=sum(read('Toolpaths/neck_'+t).values(),[])
    assert len(tracks)==240 and all(r['tracks_merged_002']==1 for r in tracks)
    assert min(u[0]for g in read('Toolpaths/pinends_'+t).values()for u in g)>.12
print('OK. 25 projects, 223 objects, 55 separate test pieces, 32 pivots, 300 hardware positions.')
