"""Build an empty English C9 N8 register using the released CSVs."""
import csv, sys, re
from pathlib import Path
kit=Path(__file__).resolve().parents[2]
def get_table(n):
 with (kit/'Reference'/'Lists'/(n+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.reader(f))
def secs(v):
 h,m,s=map(int,v.split(':'))
 return h*3600+m*60+s

import xlsxwriter,openpyxl,zipfile
from xlsxwriter.utility import xl_col_to_name as col
fn=Path(sys.argv[1]) if len(sys.argv)>1 else Path('Build_register.xlsx')
if fn.exists():raise FileExistsError('Choose a new output path to protect measurement records.')
b=xlsxwriter.Workbook(fn,{'strings_to_formulas':False,'strings_to_urls':False})
b.set_properties({'title':'ASRC Suzhou | C9 N8 build register','author':'ASRC'})
def fmt(bg,fg='#16354A',size=10,bold=False,center=False,num=None):
 q={'font_name':'Calibri','font_color':fg,'bg_color':bg,'font_size':size,'bold':bold,'align':'center'if center else 'left','valign':'vcenter','text_wrap':True,'bottom':1,'bottom_color':'#D6E5ED'}
 if not center:q['indent']=1
 if num:q['num_format']=num
 return b.add_format(q)
navy=fmt('#112E45','#FFFFFF',15,True);title=fmt('#007768','#FFFFFF',10,True,True)
info=fmt('#E6F3EF','#005952');edit=fmt('#E6F2FF','#1452A0',10,True,True);out=fmt('#D9F4E8','#005647',10,True,True)
alert=fmt('#FFF0D9','#983C13',10,True,True)
grey=[fmt('#FFFFFF'),fmt('#F3F7FA')]
def base(name,w,hint):
 s=b.add_worksheet(name)
 s.set_tab_color('#007768' if name in ['Select','Queue','Stock']else '#356985')
 s.set_paper(9);s.set_landscape();s.fit_to_pages(1,0);s.hide_gridlines(2);s.repeat_rows(0,2);s.freeze_panes(3,1)
 s.set_margins(.22,.22,.32,.47);s.set_footer('&LASRC    /    Suzhou     +     C9 N8&R&P / &N',{'margin':.17})
 s.set_zoom(85)
 for j,x in enumerate(w):s.set_column(j,j,x)
 s.merge_range(0,0,0,len(w)-1,'ASRC     /     SUZHOU     +     C9 N8       •       '+name,navy)
 s.merge_range(1,0,1,len(w)-1,hint,info)
 for r in [0,1,2]:s.set_row(r,33)
 return s
main=base('Select',[28,21,29,30,32],'First enter both NT05 rods on Rods. B5 is fixed at N8. Enter the verified pin code in B4. Blue cells accept input. All choices are for unloaded fit checks only.')
main.write_row(2,0,['Fit check','Choice','M5 project','M6 project','CAD diameter'],title)
for n,label,prefix,spec,plates in [(4,'Blade pin bore','K',['1.24','1.28','1.32'],['PL09','PL12'])]:
 opts=[prefix+str(i)for i in range(1,4)]
 main.write('A'+str(n),label,grey[n%2]);main.write('B'+str(n),'HOLD',edit);main.set_row(n-1,28)
 main.data_validation('B'+str(n),{'validate':'list','source':['HOLD',*opts],'ignore_blank':False,'error_title':'Use a listed option','error_message':'Select HOLD or a confirmed candidate.'})
 for colid,t in enumerate(plates,2):
  gate='OR(B4="K1",B4="K2",B4="K3")' if n==4 else 'E6="Print disks"'
  main.write_formula(n-1,colid,f'=IF({gate},"{t}"&B{n},"HOLD")',out,'HOLD')
 f='"HOLD"'
 for tag,diam in zip(opts,spec):f=f'IF(B{n}="{tag}","{diam} mm",{f})'
 main.write_formula(n-1,4,'='+f,out,'HOLD')
valid='AND(COUNT(Rods!B4:H5)=14,MIN(Rods!B4:H5)>0,MIN(Rods!B4:G5)>1.3,MAX(Rods!B4:G5)<2,COUNTIF(Rods!M4:M5,"Pass")=2)'
main.write('A5','Straight rod socket',grey[1])
main.write('B5','N8',out)
main.data_validation('B5',{'validate':'list','source':['N8'],'ignore_blank':False,'error_message':'N8 is the only released drawing size.'})
main.write('E5','2.30 mm',out)
main.set_row(4,28)
for key,name in [('C5','PL08N8'),('D5','PL11N8')]:
 main.write_formula(key,f'=IF(E6="Print disks","{name}","HOLD")',out,'HOLD')
def trial(two):
 def measured(i):
  return f'COUNTIFS(Bench!$A$4:$A$107,"NIT{i:03d}",Bench!$H$4:$H$107,"Pass")=1'
 cases=(12,13) if two else (14,15)
 return 'AND(B5="N8",'+','.join(measured(i) for i in cases)+')'
main.write('A6','Rod fit',title);main.write_url('B6','internal:Rods!A1',info,'Open Rods')
main.write_formula('C6',f'=IF(NOT({valid}),"Check rods",IF({trial(True)},"Coupons passed","Check coupons"))',out,'Check rods')
main.write_formula('D6','=IF(C6="Coupons passed","JT02"&B5,"HOLD")',out,'HOLD')
main.write_formula('E6',f'=IF(C6<>"Coupons passed","HOLD",IF({trial(False)},"Print disks","Check sections"))',out,'HOLD')
main.set_row(5,32)
for i,msg in enumerate([
 '1    Measure both rods. Enter all 14 readings and both manual decisions in Rods. Confirm Ø1.80 × 96 mm stock. A reading at or below 1.30 or at or above 2.00 mm blocks selection as a mix-up check. No supply tolerance is assumed.',
 '2    N8 fixes the CAD bore at 2.30 mm for both bodies. Use C9-N8-01/02 with both rods from both ends. Run 20 removals per coupon. Reject force, rocking, scoring, cracking or whitening.',
 '3    Record NIT012 and NIT013 on Bench. Once both pass, use JT02N8-01/02 with M5-R and 03/04 with M6-R. Fixture the outside faces 96 mm apart with sleeves inward.',
 '4    Log NIT014 and NIT015 separately. Print PL08N8 and PL11N8 only after both paired checks. Verify the four full disks again. J0985 remains on hold.',
 '5    Check H04 on both C7-T01 guide pairs, retained floors and all four blade holes. Start at K2. Confirm a single K for both modules in B4. N8 never selects a pin size.',
 '6    Use Queue for filenames. Review PL16 and PL17 before printing. Stock calculates the shortfall. Recheck all connections. Start with a fresh register for a new batch. Rod retention J0985 remains on hold.'],6):
 main.merge_range(i,0,i,4,msg,grey[i%2]);main.set_row(i,36)
main.write_row('A13',['Scope','Plates','Pieces','Grams','Time  [h]:mm:ss'],title);main.set_row(12,24)
for row,label,states,check in [(14,'Selected trials',['TRIAL'],'D6<>"HOLD"'),(15,'Full build incl. tools',['COMMON','USE','REVIEW'],'AND(C4<>"HOLD",C5<>"HOLD")'),(16,'Total from scratch',['TRIAL','COMMON','USE','REVIEW'],'AND(C4<>"HOLD",C5<>"HOLD")')]:
 main.write(f'A{row}',label,grey[row%2]);main.set_row(row-1,23)
 for pos,k in enumerate(['','D','E','I'],1):
  f='+'.join([f'COUNTIF(Queue!$H$4:$H$29,"{st}")'if not k else f'SUMIF(Queue!$H$4:$H$29,"{st}",Queue!{k}4:{k}29)'for st in states])
  if k=='I':f=f'TEXT(({f})/86400,"[h]:mm:ss")'
  if k=='E':f=f'ROUND({f},2)'
  main.write_formula(row-1,pos,f'=IF({check},{f},"HOLD")',out,'HOLD')
main.merge_range('A17:E17','A complete combination uses 8 trial plates and 14 build plates. Build counts include 116 installed pieces, 18 tools and two end samples. Reslice any partial plate to update estimates.',info);main.set_row(16,33)
for idx,group in enumerate([['Rods','Bench','Options','Queue','Installed'],['Parts','Stock','Hardware','Trial bags','Pins'],['Checks','Lines','U faces']],17):
 main.set_row(idx,22)
 for j,name in enumerate(group):main.write_url(idx,j,"internal:'"+name+"'!A1",out,name)
main.set_selection('B4')

def data(name,tablekey,widths,hint,fields=None,blank=0,app=None):
 rows=get_table(tablekey);heads=rows.pop(0)
 if name=='Bench':rows.sort(key=lambda r:0 if r[0].startswith('NIT') else 1)
 if name=='Installed':heads[3:6]=['K1 group','K2 group','K3 group']
 if fields==None:fields=list(range(len(heads)))
 hdr=[heads[j].replace('_',' ') for j in fields]+(app or [])
 assert len(hdr)==len(widths),(name,hdr,widths)
 s=base(name,widths,hint)
 s.write_row(2,0,hdr,title);s.autofilter(2,0,len(rows)+2,len(hdr)-1)
 for i,r in enumerate(rows,3):
  s.set_row(i,46 if name in ['Checks','Hardware','Parts','Options','Queue'] else 74 if name=='Bench' else 38)
  for j,k in enumerate(fields):
   x=r[k];sty=edit if j>=len(fields)-blank else alert if x.startswith('HOLD') else grey[i%2]
   if name=='Stock'and k in [3,4,5]or name=='Queue'and k in [3,4]:x=float(x)
   s.write(i,j,x,sty)
  if name=='Queue':
   t=r[0];n=i+1
   s.write_number(i,8,secs(r[5]))
   if t.startswith('JT02N'):s.write_formula(i,7,f'=IF(Select!$D$6="HOLD","HOLD",IF(A{n}=Select!$D$6,"TRIAL","SKIP"))',out,'HOLD')
   elif t.startswith(('PL08N','PL11N','PL09K','PL12K')):
    q=5 if t[-2]=='N'else 4
    s.write_formula(i,7,f'=IF(Select!$C${q}="HOLD","HOLD",IF(OR(A{n}=Select!$C${q},A{n}=Select!$D${q}),"USE","SKIP"))',out,'HOLD')
   else:s.write(i,7,'TRIAL'if r[2]=='Test'else 'REVIEW' if t in ['PL16','PL17']else 'COMMON',grey[i%2])
  if name=='Installed':
   n=i+1;tag='N' if r[3].startswith(('PL08N','PL11N'))else 'K';ref=5 if tag=='N'else 4
   f='"HOLD"'
   for j in [2,1,0]:f=f'IF(Select!$B${ref}="{tag}{j+1}",{col(j+3)}{n},{f})'
   if tag=='N':
    s.write_formula(i,6,f'=IF(Select!$E$6="Print disks",D{n},"HOLD")',out,'HOLD')
   else:
    s.write_formula(i,6,f'=IF(AND(D{n}=E{n},E{n}=F{n}),D{n},{f})',out,r[3]if r[3]==r[4]==r[5]else 'HOLD')
  if name=='Stock':
   s.write_blank(i,7,None,edit)
   for c,j in [(8,5),(9,4)]:s.write_formula(i,c,f'=MAX(0,{col(j)}{i+1}-H{i+1})',out,int(r[j]))
 if name=='Stock':s.data_validation('H4:H16',{'validate':'integer','criteria':'>=','value':0})
 if name=='Queue':
  s.write('I3','Seconds');s.set_column('I:I',12,None,{'hidden':True})
  s.conditional_format('H4:H29',{'type':'cell','criteria':'==','value':'"HOLD"','format':alert})
 if name=='Bench':s.set_landscape()
 if blank and hdr[-1]=='result':s.data_validation(3,len(fields)-1,len(rows)+2,len(fields)-1,{'validate':'list','source':['Not tested','Pass','Fail','Review','N/A']})
 return s
data('Queue','Plate_runs',[15,22,12,10,10,13,69,13],'8 COMMON + 4 USE + 2 REVIEW plates. Keep 8 TRIAL plates separate. Wait for both choices before the full build.',list(range(7)),app=['Branch'])
data('Options','Size_decisions',[17,21,20,25,18,21,38,13,15],'Record actual fits before changing Select. HOLD means no complete build part has been released for that alternative.',blank=2)
data('Bench','Trial_checks',[13,36,23,30,41,16,18,14],'Log 57 trial pieces. Test both coupons and both section pairs under NIT012 to NIT015. Mark unused options N/A.',blank=3)
data('Installed','Installed_116',[14,13,43,19,19,19,20],'All 116 installed module positions. N8 is fixed for PL08/11. Select K for PL09/12. The last column follows Select.',list(range(6)),app=['Selected ID'])
data('Parts','Part_index',[20,13,13,20,12,23,36,45,34],'All 225 IDs including alternatives. Check Queue before printing.',list(range(9)))
data('Stock','Hardware_order',[10,21,31,11,12,12,35,11,12,12],'Blue is measured inventory. Compare the trial quantities (including both rods) against the complete stock target. Never add these columns together.',app=['In hand','Buy trial','Buy full'])
data('Hardware','Hardware_positions',[18,9,15,27,37,41,17,14,15],'One row per hardware or metal position. Stacking and external items remain on hold. Check measured stock in mm.',blank=2)
data('Trial bags','Trial_bags',[16,22,12,48,51],'These are temporary bag IDs. Account for re-use only after inspection. Set aside worn parts.')
data('Pins','Pin_fit',[16,10,10,11,15,15,15,15,15,16,11,11,12,12,15],'Measure every pin and both ends. Choose one matching blade ID per row. A pin cannot be substituted with a 2 mm dowel.',blank=6)
data('Checks','Connection_checks',[13,11,24,34,37,44,14,17,15,15],'All 988 locations or checks, including candidates on hold. For a choice field record the actual part used. A blank is not a pass.',blank=3)
data('Lines','Line_gauges',[15,13,14,15,19,20,20],'Use real rope samples. This is a straight routing check. No installed lengths or terminal loads are inferred.',blank=1)
data('U faces','U_Joint_Checks',[14,11,11,15,15,15]+[17]*6+[19],'CAD and sliced estimates only. Positive values indicate recess and negative values indicate possible projection. Verify head profiles.')
s=base('Rods',[12,11,11,11,11,11,11,11,11,11,11,32,16],'NT05, nominal Ø1.80 × 96 mm. Fill both rods, B to H. Measure each end and centre at two angles. Check supply specification, finish and straightness before choosing Pass in M.')
s.write_row('A3',['Rod','A 0°','A 90°','Mid 0°','Mid 90°','B 0°','B 90°','Length','Max OD','Min OD','Range','Lot, gauge and notes','Decision'],title)
for n,t in [(4,'M5-R'),(5,'M6-R')]:
 s.write(f'A{n}',t,grey[n%2]);s.set_row(n-1,44)
 for j in [1,2,3,4,5,6,7,11,12]:s.write_blank(n-1,j,None,edit)
 for j,expr in enumerate([f'MAX(B{n}:G{n})',f'MIN(B{n}:G{n})',f'I{n}-J{n}'],8):s.write_formula(n-1,j,f'=IF(COUNT(B{n}:G{n})=6,ROUND({expr},4),"")',out,'')
s.data_validation('B4:H5',{'validate':'decimal','criteria':'>','value':0})
s.data_validation('M4:M5',{'validate':'list','source':['Not tested','Pass','Fail','Review']})
s.merge_range('A7:M7','Check readings manually. The stock mix-up guard only blocks gross errors. It cannot determine supplier tolerance, sleeve retention or strength.',info)
s.set_row(6,29)
s.write_url('A9','internal:Select!A1',out,'Select');s.write_url('B9','internal:Bench!A1',out,'Bench')
b.close()
# Use the Latin family names in the embedded Office theme as well.
themes={'Jpan':'MS PGothic','Hang':'Malgun Gothic','Hans':'SimSun','Hant':'PMingLiU'}
copy=fn.with_suffix('.tmp')
with zipfile.ZipFile(fn)as inp,zipfile.ZipFile(copy,'w',zipfile.ZIP_DEFLATED)as outzip:
 for member in inp.infolist():
  value=inp.read(member)
  if member.filename=='xl/theme/theme1.xml':
   text=value.decode()
   for code,face in themes.items():
    text=re.sub(f'script="{code}" typeface="[^"]*"',f'script="{code}" typeface="{face}"',text)
   value=text.encode()
  outzip.writestr(member,value)
copy.replace(fn)
w=openpyxl.load_workbook(fn,data_only=True)
assert len(w.sheetnames)==14 and w['Select']['B4'].value=='HOLD' and w['Select']['B5'].value=='N8'
assert sum(s[-1].value=='HOLD'for s in list(w['Installed'].rows)[3:])==28
assert w['Stock']['J6'].value==120 and w['Stock']['I6'].value==26
assert zipfile.ZipFile(fn).testzip()==None
print(w.sheetnames)
