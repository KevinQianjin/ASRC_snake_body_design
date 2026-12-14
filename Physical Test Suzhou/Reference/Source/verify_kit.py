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
assert manifest.is_file()
if manifest.is_file():
    for line in manifest.read_text().splitlines():
        h,f=line.split('  ',1)
        assert sha(root/f)==h,f
beds=unique('Plate_runs','plate',32)
parts=unique('Part_index','part_id',279)
trials={i for i,r in parts.items()if r['module']=='Test'}
assert len(trials)==87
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
assert len({r['STL']for r in parts.values()})==69

unique('Size_decisions','option_ID',15)
witnesses=unique('Trial_checks','test_ID',111)
covered=set()
for witness in witnesses.values():
    for part in witness['printed_parts'].split(' / '):
        for n in ['N1','N2','N3']:
            prefix,nums=part.replace('N*',n).rsplit('-',1)
            covered.update(prefix+'-'+num for num in nums.split('/'))
assert covered==trials
places=unique('Installed_116','slot',116)
pins=unique('Pin_fit','pin',32)
hard=unique('Hardware_positions','position',300)
unique('Trial_bags','ID',31)
unique('Line_gauges','gauge_id',12)
unique('Connection_checks','check',988)
maps=read('placement')
all_ids=set()
def seconds(t):
    h,m,s=map(int,t.split(':'))
    return h*3600+m*60+s
def totals(order,run,group):
    assert len(order)==int(run[group+'_plates'])==len(set(order))
    assert sum(int(beds[b]['count']) for b in order)==int(run[group+'_parts'])
    assert abs(sum(float(beds[b]['grams']) for b in order)-float(run[group+'_g']))<.001
    assert sum(seconds(beds[b]['hh_mm_ss']) for b in order)==seconds(run[group+'_hh_mm_ss'])
cases=rows('Run_options')
assert len(cases)==9 and {r['N']+r['K'] for r in cases}=={'N%dK%d'%(n,k) for n in (1,2,3) for k in (1,2,3)}
for run in cases:
    n,k=run['N'],run['K']
    order=[run['order_%02d'%i] for i in range(1,23)]
    assert order[:8]==['C8-T01','C7-T01','C7-T02','PL03','JT01','JT02'+n,'JT03','C7-T03']
    assert order[8:]==['PL04','PL05','PL06','PL07','PL16','PL08'+n,'PL09'+k,'PL15','PL10','PL11'+n,'PL12'+k,'PL13','PL14','PL17']
    totals(order[:8],run,'trial')
    totals(order[8:],run,'build')
    totals(order,run,'all')
    ids={i for i,v in parts.items() if v['plate'] in order}
    assert len(ids)==199 and len(ids & trials)==63
    fitted={i for i in ids if parts[i]['module'] not in ('Test','Tools','Ends')}
    assert Counter(parts[i]['module'] for i in fitted)=={'U1':18,'U2':18,'U3':18,'U4':18,'M5':22,'M6':22}
    slots=set()
    for row in places.values():
        col=(k if row['choice_1'].startswith(('PL09','PL12')) else n)[1]
        uid=row['choice_'+col]
        assert parts[uid]['STL']==row['STL_'+col]==maps[uid]['STL']
        assert parts[uid]['module']==row['module']==maps[uid]['module']
        slots.add(uid)
    assert slots==fitted
    all_ids.update(slots)
    for pin,row in pins.items():
        assert hard[pin]['sku']=='H04'
        assert row[{'K1':'K1_124','K2':'K2_128','K3':'K3_132'}[k]] in fitted
        assert {row['base_half'],row['head_half']} <= fitted
        assert parts[row['base_half']]['part']+parts[row['head_half']]['part']==('DE' if abs(int(row['Z_mm']))==24 else 'AB')
assert set(maps)==all_ids and len(all_ids)==172
straight,slide=read('M_straight_fit'),read('slide')
assert set(straight)==set(slide) and len(straight)==18
assert sum(r['pairs'] for r in straight.values())==105984
assert all(not r['hits'] and r['max_overlap_mm3']<1e-4 for r in straight.values())
assert all(r['lower_mesh_gap_mm']>0 and r['overlap_mm3']<1e-4 for r in slide.values())
print('Verified 32 projects, 279 objects, nine queues and archived straight-fit data.')
print('Each selection has 63 trial parts, 116 installed parts, 18 tools and two end samples.')
print('File validation only. Rod measurements, retention and physical fit are open.')
