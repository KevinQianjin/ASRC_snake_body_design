from roster import *
import xlsxwriter,openpyxl,zipfile
from xlsxwriter.utility import xl_col_to_name as col
fn=kit/'Build_register.xlsx'
b=xlsxwriter.Workbook(fn,{'strings_to_formulas':False,'strings_to_urls':False})
b.set_properties({'title':'ASRC Suzhou | C7 build register','author':'ASRC'})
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
 s.set_margins(.22,.22,.32,.35);s.set_footer('&LASRC    /    Suzhou     +     C7&R&P / &N')
 s.set_zoom(85)
 for j,x in enumerate(w):s.set_column(j,j,x)
 s.merge_range(0,0,0,len(w)-1,'ASRC     /     SUZHOU     +     C7       •       '+name,navy)
 s.merge_range(1,0,1,len(w)-1,hint,info)
 for r in [0,1,2]:s.set_row(r,33)
 return s
main=base('Select',[29,22,30,30,30],'Choose a size in B4 only after both guide types and the full four-hole witness pass. The two rib trays must match. Blue cells are inputs.')
main.write_row(2,0,['Gate','Decision','M5 blade plate','M6 blade plate','Nominal bore'],title)
main.write(3,0,'Confirmed branch',grey[1]);main.write(3,1,'HOLD',edit)
main.data_validation('B4',{'validate':'list','source':['HOLD','K1','K2','K3'],'error_title':'Choose one branch','error_message':'Use K1, K2, K3 or HOLD.'})
for j,p in [(2,'PL09'),(3,'PL12')]:
 main.write_formula(3,j,'=IF(OR(B4="K1",B4="K2",B4="K3"),"'+p+'"&B4,"HOLD")',out,'HOLD')
main.write_formula(3,4,'=IF(B4="K1","1.24 mm",IF(B4="K2","1.28 mm",IF(B4="K3","1.32 mm","HOLD")))',out,'HOLD')
main.set_row(3,30)
for i,t in enumerate(['1    Try C7-T01-02 first. Use C7-T01-04/05 and 06/07. Test the complete K2 on C7-T01-09 or JT02-05. Record the result in Options.','2    If loose, try K1 with C7-T01-01 and JT02-12. If tight, try K3 with C7-T01-03 and JT02-06. Stop if no common fit passes.','3    Test both real guide pairs. Full guides use the floor seat only. If only the round samples work, keep HOLD and revise the design.','4    Filter Queue by COMMON, USE, REVIEW or TRIAL. PL09 and PL12 include plain ribs. Do not print another size or duplicate the plain ribs.','5    Use Parts to look up object names and spare meshes. Installed shows the active ID at every module location. Bag parts before lifting.','6    Stock calculates purchase differences from your actual inventory. Hardware lists each position. Hold all joint locking and external purchases.','7    Inspect every connection. Never interchange older Q/K IDs. A conditional selection does not qualify torque, load or service life.'],5):
 main.merge_range(i,0,i,4,t,grey[i%2]);main.set_row(i,32)
for i,q in enumerate(['Branch','Full plates','Objects','Est. grams','Est. h:mm:ss']):main.write(13,i,q,title)
for i,k in enumerate(variants,14):
 main.write_row(i,0,[k+' / '+sizes[k]+' mm',*stats(run(k))],grey[i%2]);main.set_row(i,25)
main.write_row(17,0,['Trial plates',*stats(trials)],grey[1]);main.set_row(17,25)
main.merge_range(19,0,19,4,'Counts are for one branch. Each includes 116 module prints plus 18 tools and 2 fit-only adapters. Keep all 55 trial prints separate.',info);main.set_row(19,28)
def data(name,tablekey,widths,hint,fields=None,blank=0,app=None):
 rows=get_table(tablekey);heads=rows.pop(0)
 if fields==None:fields=list(range(len(heads)))
 hdr=[heads[j].replace('_',' ') for j in fields]+(app or [])
 assert len(hdr)==len(widths),(name,hdr,widths)
 s=base(name,widths,hint)
 s.write_row(2,0,hdr,title);s.autofilter(2,0,len(rows)+2,len(hdr)-1)
 for i,r in enumerate(rows,3):
  s.set_row(i,46 if name in ['Checks','Hardware','Parts','Options'] else 74 if name=='Bench' else 38)
  for j,k in enumerate(fields):
   x=r[k];sty=edit if j>=len(fields)-blank else alert if x.startswith('HOLD') else grey[i%2]
   if name=='Stock'and k in [3,4,5]or name=='Queue'and k in [3,4]:x=float(x)
   s.write(i,j,x,sty)
  if name=='Queue':
   if r[0] in choices:
    s.write_formula(i,7,f'=IF(OR(A{i+1}=Select!$C$4,A{i+1}=Select!$D$4),"USE",IF(Select!$B$4="HOLD","HOLD","SKIP"))',out,'HOLD')
   else:s.write(i,7,'TRIAL'if r[0]in trials else 'REVIEW' if r[0] in ['PL16','PL17'] else 'COMMON',grey[i%2])
  if name=='Installed':
   n=i+1;f=f'=IF(AND(D{n}=E{n},E{n}=F{n}),D{n},IF(Select!$B$4="K1",D{n},IF(Select!$B$4="K2",E{n},IF(Select!$B$4="K3",F{n},"HOLD"))))'
   s.write_formula(i,6,f,out,r[3]if r[3]==r[4]==r[5]else 'HOLD')
  if name=='Stock':
   s.write_blank(i,7,None,edit)
   for c,j in [(8,5),(9,4)]:s.write_formula(i,c,f'=MAX(0,{col(j)}{i+1}-H{i+1})',out,int(r[j]))
 if name=='Stock':s.data_validation('H4:H16',{'validate':'integer','criteria':'>=','value':0})
 if name=='Queue':s.conditional_format('H4:H28',{'type':'cell','criteria':'==','value':'"HOLD"','format':alert})
 if name=='Bench':s.set_landscape()
 if blank and hdr[-1]=='result':s.data_validation(3,len(fields)-1,len(rows)+2,len(fields)-1,{'validate':'list','source':['Not tested','Pass','Fail','Review','N/A']})
 return s
data('Queue','Plate_runs',[15,22,12,10,10,13,61,13],'Use all COMMON plates. Add only the two USE plates. REVIEW tools and end adapters before repeating. TRIAL pieces stay separate.',list(range(7)),app=['Branch'])
data('Options','Size_decisions',[17,21,20,25,18,21,38,13,15],'Record actual fits before changing Select. HOLD means no complete build part has been released for that alternative.',blank=2)
data('Bench','Trial_checks',[13,32,22,30,41,16,18,14],'55 trial pieces. Mark unused sizes N/A and note why. Missing section geometry must be rechecked on full parts.',blank=3)
data('Installed','Installed_116',[14,13,43,19,19,19,20],'All 116 installed module positions. The last column follows Select. Each blade plate includes four plain ribs.',list(range(6)),app=['Selected ID'])
data('Parts','Part_index',[20,13,13,20,12,23,34,38,30],'All 223 IDs include the alternatives. Only the selected two rib plates are used. See Queue for their folders.',list(range(9)))
data('Stock','Hardware_order',[10,21,31,11,12,12,35,11,12,12],'Blue is measured inventory. Compare the two trial U bodies plus a station against the complete stock target. Never add these columns together.',app=['In hand','Buy trial','Buy full'])
data('Hardware','Hardware_positions',[18,9,15,27,37,41,17,14,15],'One row per hardware or metal position. Stacking and external items remain on hold. Check measured stock in mm.',blank=2)
data('Trial bags','Trial_bags',[16,22,12,48,51],'These are temporary bag IDs. Account for re-use only after inspection. Set aside worn parts.')
data('Pins','Pin_fit',[16,10,10,11,15,15,15,15,15,16,11,11,12,12,15],'Measure every pin and both ends. Choose one matching blade ID per row. A pin cannot be substituted with a 2 mm dowel.',blank=6)
data('Checks','Connection_checks',[13,11,24,29,33,44,14,17,15,15],'All 988 locations or checks, including candidates on hold. For a choice field record the actual part used. A blank is not a pass.',blank=3)
data('Lines','Line_gauges',[15,13,14,15,19,20,20],'Use real rope samples. This is a straight routing check. No installed lengths or terminal loads are inferred.',blank=1)
data('U faces','U_Joint_Checks',[14,11,11,15,15,15]+[17]*6+[19],'CAD and sliced estimates only. Positive values indicate recess and negative values indicate possible projection. Verify head profiles.')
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
assert len(w.sheetnames)==13 and w['Select']['B4'].value=='HOLD'
assert sum(s[-1].value=='HOLD'for s in list(w['Installed'].rows)[3:])==16
assert w['Stock']['J6'].value==120 and w['Stock']['I6'].value==26
assert zipfile.ZipFile(fn).testzip()==None
print(w.sheetnames)
