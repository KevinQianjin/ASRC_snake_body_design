"""Verify a C10 print folder using Python 3 and the standard library.
Usage: python 06_Validation/verify.py
Checks the distributed manifest. Save a copy before filling out the register.
"""
import json, csv, hashlib, zipfile, re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
r=Path(__file__).resolve().parents[1]
def rows(s):
 with (r/s).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text(encoding='utf-8'))
def check():
 manifest=(r/'SHA256SUMS.txt').read_text().splitlines()
 for line in manifest:
  fingerprint,key=line.split('  ',1)
  assert sha(r/key)==fingerprint,key
 plates=rows('Print_Queue.csv')
 index=rows('Part_Index.csv')
 items={p['ID']:p for p in index}
 assert len(items)==len(index)==178
 assert Counter(i['role'] for i in index)==dict(Body=116,Tool=18,Test=42,**{'End fit':2})
 assert len(plates)==22
 assert set(x['path']for x in plates)=={p.relative_to(r).as_posix()for d in ['01_Connection_Tests','02_Final_Print']for p in (r/d).rglob('*.3mf')}
 for a in plates:
  t=a['plate'];info=js(r/'06_Validation/Slices'/(t+'.json'))
  p=r/a['path'];f=sha(p)
  assert info['project']==a['path'] and f==a['sha256']==info['sha256']
  with zipfile.ZipFile(p)as z:
   assert z.testzip() is None
   n={o.find('./metadata[@key="name"]').get('value')for o in ET.fromstring(z.read('Metadata/model_settings.config')).findall('object')}
  assert n=={i['name'] for i in info['items']}=={q['object']for q in index if q['plate']==t}
  assert int(a['count'])==len(n)==info['first_layer'] and not info['support']and not info['warnings']
  for o in info['items']:
   assert items[o['id']]['STL']==o['file'] and (r/'05_CAD/STL'/o['file']).exists()
 poses=js(r/'03_Assembly/Placement.json')
 for p in rows('03_Assembly/Installed_116.csv'):
  assert poses[p['ID']]['STL']==p['STL']==items[p['ID']]['STL']
 assert set(poses)=={i['ID']for i in index if i['role']=='Body'}
 assert {i['ID'] for i in index if i['part']=='K5' and i['role']=='Body'}=={f'PL{t}K5-0{n}'for t in ['09','12']for n in range(1,5)}
 pp=rows('03_Assembly/Pins_32.csv')
 assert len({s['pin'] for s in pp})==len(pp)==32
 assert len({s['K5'] for s in pp})==8
 for s in pp:
  assert items[s['K5']]['part']=='K5'
  assert items[s['base_half']]['part']+items[s['head_half']]['part']==('AB' if abs(int(s['Z_mm']))==12 else 'DE')
  assert {int(q['Z_mm'])for q in pp if q['K5']==s['K5']}=={-24,-12,12,24}
 checked=rows('03_Assembly/Connections_988.csv')
 assert len(checked)==988 and sum(p['initial']=='HOLD'for p in checked)==142
 assert len(rows('04_Hardware/Positions_300.csv'))==300 and len(rows('01_Connection_Tests/Bench.csv'))==63
 v=js(r/'06_Validation/M_straight_and_local.json')
 assert sum(v[m]['pairs']for m in ['M5','M6'])==11776
 assert all(not a['hits']for a in [v['M5'],v['M6'],*v['local_Q5'].values()])
 assert len(rows('06_Validation/Bore_layers.csv'))==37*29 and len(rows('06_Validation/Rod_layers.csv'))==10*149
 assert all(float(a['CAD_throat_mm'])==1.48 for a in rows('06_Validation/Bore_summary.csv'))
 assert all(float(a['CAD_D_mm'])==2.30 for a in rows('06_Validation/Rod_summary.csv'))
 print('C10 files verified:',len(manifest),'hashes, 22 plates, 178 objects, 116 installed parts, 32 pin positions. Physical fit pending.')
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Run without -O to enable verification.')
 check()
