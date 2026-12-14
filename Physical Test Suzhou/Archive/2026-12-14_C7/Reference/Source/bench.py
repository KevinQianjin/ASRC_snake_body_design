"""Cross-index all trial prints and their actual mates with test IDs."""
from roster import *
rows=[]
def add(parts,mate,check,result):
 assert parts and len(set(parts))==len(parts)
 rows.append(['BEN%03d'%(len(rows)+1),' / '.join(parts),mate,check,result,'','',''])
def group(t,num):return [ids(t,i)for i in num]
tt='C7-T01'
for j,k in enumerate(variants,1):
 q=ids(tt,j)
 fb=group('JT02',[[12],[5],[6]][j-1])
 if j==2:fb.append(ids(tt,9))
 for m in ['Inner','Outer']:
  sides=group(tt,[4,5] if m=='Inner'else[6,7])
  for i in range(1,5):
   add([q]+sides,'H04 + 2 H02/H03',m+' P'+str(i)+' pivot, '+k+' / '+sizes[k]+' mm','Seat both ends. Move by hand. No binding, split, play or escape')
 for v in fb:
  for i in range(1,5):
   add([v],'H04 at G'+str(i),k+' full blade hole '+str(i)+' from base','Pin enters without force. Check both projections and intact walls')
for i,v in enumerate(['inner','outer']):
 p=group(tt,[4,5]if i==0 else [6,7])
 for method in ['20 removals','100 gentle swings']:
  add(p,'Passing Q + H04 + H02/H03',method+' on one '+v+' pivot','Log cycles and play before and after. No wear, pin escape or crack')
 for j in [0,1]:
  n=1+4*i+2*j
  add(group('C7-T02',[n,n+1]),'H04 bare pin',v+' / '+('SEL-GB floor'if j else 'SEL-GA round'),'Seat and remove by hand. Round control cannot qualify a floor seat')
add(group(tt,[8])+group('C7-T02',range(9,15)),'Unloaded comparison','Inspect C6 and C7 necks','Log width and visible tracks for each ID. Reject disconnected walls')
for i in [1,2]:
 add(group('PL03',[i,i+2]),'Spare NT02 + H01 and H03','96 mm jig, both ends supported','Check recess, nut retention, engagement and reversible release')
for i in [1,2,3]:
 add(group('JT01',[i,4]),'U rib foot to seat','Two dry insertions','No gap, split or raised shoulder')
for i in range(5,9):
 add(group('JT01',[4,i]),'U ring R'+str(i-4),'Two dry insertions','No lifting, binding or separated track')
for i in [5,6,7,12]:
 for j in [1,2,3,4,8,9,10,11]:
  add(group('JT02',[i,j]),'M section or ring','Check matching foot or ring slots for blade '+ids('JT02',i),'Twice by hand. No rocking or cracking. Mark N/A for absent section geometry and repeat on actual part')
for n,(a,b) in enumerate([(31,11),(12,11),(12,11),(12,11),(13,21),(22,23),(24,32)],1):
 add([ids('JT0'+str(x//10),x%10)for x in (a,b)],'JNT'+str(n),'Check split specimen faces first','Gauge actual mating faces and passages too. No rocking or projection')
for j in range(3):
 add(group('C7-T03',[2*j+1,2*j+2]),'JNT'+str(5+j)+' / H05 + H03','Former bed faces together, screw head on '+['01','03','06'][j],'Record engagement, head and nut clearance. No torque or alignment dowels')
tested=set(i for q in rows for i in q[1].split(' / '))
assert tested=={a['id'] for t in trials for a in jobs[t]['items']}
table('Trial_checks',['test_ID','printed_parts','mate','check','acceptance_or_action','used_ID','observed','result'],rows)
print(len(rows),len(tested))
