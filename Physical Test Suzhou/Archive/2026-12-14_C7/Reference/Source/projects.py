from c7 import *
import re,subprocess
from zipfile import ZipFile,ZIP_DEFLATED
import plates as pl
from xml.etree import ElementTree as ET
from scipy.spatial import cKDTree
studio=os.environ['BAMBU_STUDIO']
work=Path.cwd()
pl.OUT=work/'dev'
conf=ZipFile(next((ref.parent/'Projects').rglob('C01*.3mf'))).read('Metadata/project_settings.config')
pros=work/'Projects'
pros.mkdir(exist_ok=True)
dats=work/'records'
dats.mkdir(exist_ok=True)
sources={p.stem.split('_')[0]:p for p in (work/'Trial').glob('*.stl')}
def get(k):
    return sources[k] if k in sources else srcpath(k)
pl.name=lambda k:get(k).name
plates=json.loads((ref/'Checks/plates.json').read_text())
def layout(key,k=None):
    positions=[]
    for row in plates[key]['items']:
        part=row['part']
        tf=row['transform']
        a=round(math.degrees(math.atan2(tf[1][0],tf[0][0])))
        positions.append((k if part=='K2' and k else part,*row['center_mm'],a))
    return positions
station=[('A',41,106),('B',139,106),('D',41,40,22),('E',139,40,22)]
specs={
'PL10_M5_C7_G3_G4':station,
'PL09K2_M5_Bores_1.28mm':layout('K02','K2'),
'JT02_M_Joints_C7':[(k,x,27)for k,x in zip(['MN','MB','HN','HC'],[27.6,69.2,110.8,152.4])]+[(k,58,62.9+30.9*i)for i,k in enumerate(['K2','K3','B10'])]+[('B12',x,y)for y in [90,124]for x in [128,155]]+[('K1',58,155.6)],
'PL08_M5_C7_Disks_Rings':layout('P06'),
'PL11_M6_C7_Disks_Rings':layout('P08'),
'PL13_M6_C7_G2_G1':station,'PL14_M6_C7_G3_G4':station,'PL15_M5_C7_G2_G1':station,
'PL03_U_Leaf_Fit':layout('T01'),
'PL04_U1_Body':layout('T08'),'PL05_U2_Body':layout('T08'),'PL06_U3_Body':layout('T08'),'PL07_U4_Anchor_A':layout('T09'),
'JT01_U_Joints':[('UN',42,128),('UF',90,128),('UA',138,128),('B04',89,54)]+[('B05',x,88)for x in (47,75,103,131)],
'JT03_End_Faces':[('BA',58,90),('HA',122,90)],
'PL16_SVW_Assembly_Tools':[('S',x,y)for y in (96,73,50,27)for x in (29,69,109,149)]+[('W',49,134),('V',131,134)],
'PL17_Ends_Fit_Only':[('N01',50,90),('N06',130,90)],
'C7-T01_Pin_Guide':[('Q1',90,122),('Q2',90,97),('Q3',90,72),*station,('C7R',90,42),('K2',90,155)],
'C7-T02_Sections':[(k,x,y)for k,x in [('IO',57),('IU',79),('OO',101),('OU',123)]for y in [129,111]]+[(k,x,y)for k,y in [('C6R',86),('C7R',69)]for x in [57,90,123]],
'C7-T03_Stack':[('TB23',54,100),('TB06',54,78),('TB07',90,100),('TB08',90,78),('TB09',126,100),('TN06',126,78)]}
for p,m in [('PL09','M5'),('PL12','M6')]:
    for i,b in enumerate(['1.24','1.28','1.32'],1):
        specs[f'{p}K{i}_{m}_Bores_{b}mm']=layout('K02','K'+str(i))
def mat(t):
 r=np.eye(4);r[:3]=np.fromstring(t,sep=' ').reshape(4,3).T;return r
def run(code):
 t=tag=code.split('_')[0];dest=pros/(code+'.3mf')
 root=work/'studio'/t;root.mkdir(exist_ok=True,parents=True)
 for k,*_ in specs[code]:pl.STL[k]=get(k)
 turnmap={row[0]:row[3] for row in specs[code] if len(row)>3}
 for k,ang in turnmap.items():
  pf=pl.OUT/get(k).name
  tm.load_mesh(get(k)).apply_transform(Rot(ang)).export(pf)
  pl.STL[k]=pf
 pl.mesh.cache_clear()
 plate=pl.make(code,[r[:3]for r in specs[code]],min_gap_mm=3.8)
 for row in plate['items']:
  if row['part']in turnmap:row['transform']=(np.array(row['transform'])@Rot(turnmap[row['part']])).tolist()
 inp=pl.OUT/'Plates'/plate['filename']
 with (root/'export.log').open('w')as log:subprocess.run([studio,'--arrange','0','--orient','0','--export-3mf',inp.name,'--outputdir',str(root),str(inp)],stdout=log,stderr=log,check=True,timeout=120)
 with ZipFile(root/inp.name) as z,ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=6)as zz:
  for k in z.namelist():
   d=z.read(k)
   if k=='Metadata/project_settings.config':d=conf
   if k=='Metadata/model_settings.config':
    s=d.decode()
    for i in plate['items']:
     uid=tag+'-'+i['id'].split('-')[-1]
     i['name']=uid+'_'+Path(i['file']).stem.removeprefix('C7_').removeprefix('C6_')
     s,n=re.subn(r'key="name" value="'+i['id']+r'_[^"]*"',f'key="name" value="{i["name"]}"',s)
     assert n==2
     i['id']=uid
    d=s.replace('key="plater_name" value=""',f'key="plater_name" value="{tag} Suzhou"').replace(inp.name,dest.name).encode()
   if k=='3D/3dmodel.model':d=re.sub(r'<metadata name="Title">[^<]*</metadata>',f'<metadata name="Title">{dest.stem}</metadata>',d.decode()).encode()
   zz.writestr(k,d)
 with ZipFile(dest)as z:
  assert not z.testzip()and not any('gcode' in k for k in z.namelist())
  n={x.get('id'):x.find('./metadata[@key="name"]').get('value') for x in ET.fromstring(z.read('Metadata/model_settings.config')).findall('object')}
  r=ET.fromstring(z.read('3D/3dmodel.model'))
  ps={it['name']:it for it in plate['items']};assert set(n.values())==set(ps)
  tr={o.get('objectid'):mat(o.get('transform')) for o in r.findall('./{*}build/{*}item')}
  for o in r.findall('./{*}resources/{*}object'):
   id0=o.get('id');row=ps[n[id0]];ob=o.find('./{*}components/{*}component')
   fn=next(v for u,v in ob.attrib.items()if u.endswith('}path')).lstrip('/')
   text=z.read(fn).decode()
   v=np.fromstring(re.sub(r'[^\de+\-. ]',' ',re.sub('<vertex x="|y="|z="',' ',text.split('<vertices>')[1].split('</vertices>')[0])),sep=' ').reshape((-1,3))
   f=np.fromstring(re.sub(r'[^\d ]',' ',re.sub('<triangle v1="|v2="|v3="',' ',text.split('<triangles>')[1].split('</triangles>')[0])),sep=' ',dtype=np.int64).reshape((-1,3))
   obj=tm.Trimesh(v,f);assert obj.is_volume and obj.body_count==1
   u=tm.transform_points(obj.vertices,tr[id0]@mat(ob.get('transform')))
   v=tm.transform_points(tm.load_mesh(get(row['part'])).vertices,np.array(row['transform']))
   delta=max(cKDTree(u).query(v)[0].max(),cKDTree(v).query(u)[0].max())
   assert delta<1e-4;row['max_vertex_error_mm']=float(delta)
 with (root/'slice.log').open('w')as log:subprocess.run([studio,'--slice','0','--outputdir',str(root),str(dest)],stdout=log,stderr=log,check=True,timeout=180)
 data=json.loads((root/'result.json').read_text())
 p,=data['sliced_plates'];assert data['return_code']==0 and not p['warning_message'],p['warning_message']
 delta=0
 for obj,row in zip(sorted(p['objects'],key=lambda x:x['name']),plate['items'],strict=True):
  assert obj['name']==row['name'],obj['name']
  bbox=obj['bbox'];a=np.array([bbox[k] for k in 'xyz']);b=a+np.array([bbox[k]for k in ['width','depth','height']])
  delta=max(delta,float(abs(np.array([a,b])-row['bounds_mm']).max()))
 assert delta<.0001
 g=(root/'plate_1.gcode').read_text()
 first=set(re.findall(r'; OBJECT_ID: (\d+)',g.split('; CHANGE_LAYER')[1]))
 assert len(first)==len(plate['items']) and not 'FEATURE: Support' in g
 assert 'BambuStudio 02.08.02.61' in g and 'M109 S280' in g and 'M190 S80' in g
 dur=re.search('total estimated time: (.+)',g)[1]
 grams=float(re.search(r'total filament weight \[g\] : (.+)',g)[1])
 plate.update(filename=dest.name,seconds_text=dur,grams=grams,first_layer=len(first),support=False,box_delta_mm=delta,layers=g.count('; CHANGE_LAYER'),sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
 (dats/(t+'.json')).write_text(json.dumps(plate,indent=2,default=lambda x:x.tolist()))
 print(tag,len(first),grams,dur,flush=True)
if __name__=='__main__':
 for key in specs:
  tag=key.split('_')[0]
  if (len(sys.argv)==1 and not (dats/(tag+'.json')).exists()) or tag in sys.argv:
   print('Starting',key,flush=True)
   try:run(key)
   except Exception as error:
    import traceback
    traceback.print_exc()
    print('FAILED',tag,repr(error),flush=True)
 if len(sys.argv)==1:assert all((dats/(c.split('_')[0]+'.json')).is_file()for c in specs)
