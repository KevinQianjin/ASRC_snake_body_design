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
beds=unique('Plate_runs','plate',26)
parts=unique('Part_index','part_id',225)
trials={i for i,r in parts.items()if r['module']=='Test'}
assert len(trials)==57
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
assert len({r['STL']for r in parts.values()})==50

unique('Size_decisions','option_ID',13)
witnesses=unique('Trial_checks','test_ID',104)
covered=set()
for witness in witnesses.values():
    for part in witness['printed_parts'].split(' / '):
        prefix,nums=part.rsplit('-',1)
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
assert len(cases)==3 and {r['N']+r['K'] for r in cases}=={'N%dK%d'%(n,k) for n in (8,) for k in (1,2,3)}
for run in cases:
    n,k=run['N'],run['K']
    order=[run['order_%02d'%i] for i in range(1,23)]
    assert order[:8]==['C9-N8','C7-T01','C7-T02','PL03','JT01','JT02'+n,'JT03','C7-T03']
    assert order[8:]==['PL04','PL05','PL06','PL07','PL16','PL08'+n,'PL09'+k,'PL15','PL10','PL11'+n,'PL12'+k,'PL13','PL14','PL17']
    totals(order[:8],run,'trial')
    totals(order[8:],run,'build')
    totals(order,run,'all')
    ids={i for i,v in parts.items() if v['plate'] in order}
    assert len(ids)==193 and len(ids & trials)==57
    fitted={i for i in ids if parts[i]['module'] not in ('Test','Tools','Ends')}
    assert Counter(parts[i]['module'] for i in fitted)=={'U1':18,'U2':18,'U3':18,'U4':18,'M5':22,'M6':22}
    slots=set()
    for row in places.values():
        col=k[1]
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
assert set(maps)==all_ids and len(all_ids)==148
straight,slide=read('M_straight_fit'),read('slide')
assert set(straight)==set(slide) and len(straight)==6
assert sum(r['pairs'] for r in straight.values())==35328
assert all(not r['hits'] and r['max_overlap_mm3']<1e-4 for r in straight.values())
assert all(r['lower_mesh_gap_mm']>0 and r['overlap_mm3']<1e-4 for r in slide.values())

spec=read('N8_decision')
assert spec['selection']=='N8' and spec['socket']['nominal_bore_diameter']==2.3
assert spec['socket']['radius']==1.15 and spec['stock']['nominal_diameter']==1.8
assert sha(ref/'STL/C9_N8_Fit_2.30mm.stl')==spec['coupon_STL_sha256']
assert set(spec['projects'])=={'C9-N8','JT02N8','PL08N8','PL11N8'}
for tag,file in spec['projects'].items():
    assert beds[tag]['project']==file
    with zipfile.ZipFile(root/file) as z:
        p=json.loads(z.read('Metadata/project_settings.config'))
    assert p['initial_layer_flow_ratio']=='1.05' and p['initial_layer_line_width']=='0.44'
    assert p['xy_hole_compensation']=='0' and p['initial_layer_speed']==['10']
connections=unique('Connection_checks','check',988)
assert connections['J0985']['initial']=='HOLD' and spec['gates']['loaded_use'] is False
cad=read('cad')
assert len(cad)==9
for f,r in cad.items():
    assert r['connected_closed'] and r['bore_mm']==2.3
    assert (ref/'STEP'/(f+'.step')).exists() and (ref/'STL'/(f+'.stl')).exists()
    assert len(r['z_expected_min_max_diameter_mm'])==14
    assert all(max(abs(lo-d),abs(hi-d)) < .003 for z,d,lo,hi in r['z_expected_min_max_diameter_mm'])
for a in spec['assignments']:
    item=parts[a['disk']]
    assert item['part']==a['part'] and item['module']==a['module']
    assert Path(item['STL']).stem in cad
    assert connections[a['check']]['mate_or_choices']==a['disk']
    assert connections[a['check']]['part_or_choices']==a['rod']
def evidence(file):
    with (ref/'Checks'/(file+'.csv')).open() as f:
        return list(csv.DictReader(f))
layers=evidence('bore_layers')
est=evidence('bore_estimates')
assert len(est)==10 and len(layers)==1490
for r in est:
    v=[z for z in layers if z['ID']==r['ID']]
    assert len(v)==len(set(z['Z_mm'] for z in v))==149
    assert float(r['CAD_D_mm'])==2.30
    assert min(float(z['estimated_centered_free_D_mm']) for z in v)==float(r['min_centered_D_mm'])>2.24
assert {r['ID'] for r in est if r['ID'].startswith('PL')}=={a['disk'] for a in spec['assignments']}
assert len(rows('logic_synthetic'))==18 and all(x['expected_behavior']=='matched' for x in rows('logic_synthetic'))
print('Verified 26 projects, 225 objects, three queues and the N8 geometry and slice records.')
print('Each selection has 57 trial parts, 116 installed parts, 18 tools and two end samples.')
print('File validation only. Rod measurements, retention and physical fit remain open.')
