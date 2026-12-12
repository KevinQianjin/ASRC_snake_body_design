"""Publish the verified visits as a static schedule and a filterable engineering workbook."""
import os, math, json, csv, sys, itertools, textwrap
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import xlsxwriter
F=Path(__file__).resolve().parent
BAY=F.parent/'wing_oval_20261212/results/bay'
BASE='ASRC-168-Fixed-Mount'
NAVY='102C42'
DK='0B2739'
INK='133449'
TEAL='007D78'
AZ='1264A0'
MUTED='486474'
WHITE='FFFFFF'
STROKE='D2DFE4'
OCHRE='A85417'
RED='B14133'
LIGHT='F1F6F8'
TEAL0='E5F4F0'
BLUE0='EBF3FA'
AMBER0='FFF3DB'
GREY='A2BAC7'
colors=['007D78','225AA1','B34A26','594CA2','517629','A23960','006B95','935314','276F5B','6C4797']
def color(i):
    return colors[(int(i)-1)%len(colors)]
def read(f):
    return json.loads(f.read_text(encoding='utf8'))
def rows(p):
    with p.open(newline='',encoding='utf8') as f:return list(csv.DictReader(f))
def clock(v,digits=0):
    m=round(float(v)*10**digits)
    a,b=divmod(m,60*10**digits)
    if not digits:return f'{a:02d}:{b:02d}'
    return f'{a:02d}:{b/(10**digits):0{3+digits}.{digits}f}'
def list_ids(targets,drop=False):
    items=[]
    for panel,grp in itertools.groupby(targets,key=lambda x:x[:2]):
        values=[q[3:] for q in grp]
        items.append(('' if drop else panel+'   ')+'  '.join(values))
    return '    /    '.join(items)
def read_mode(root,code,title,stem):
    a=SimpleNamespace(path=root,code=code,title=title,name=stem,s=read(root/'summary.json'),proof=read(root/'selection.json'))
    for field in ('visits','captures','transfers','commands','segments','reference'):
        setattr(a,field,rows(root/(field+'.csv')))
    a.assign={c['id']:int(c['visit']) for c in a.captures}
    a.active=[v for v in a.visits if float(v['feed_range_mm'])>1e-5]
    a.bank=read(root/'catalogue.json')
    a.state=np.load(root/'replay.npz',allow_pickle=False)
    a.tallest=max(a.visits,key=lambda r:int(r['captures']))
    a.shallow=min(int(r['captures']) for r in a.visits)
    a.legs=read(root/'mission.json')
    for r,block in zip(a.visits,a.legs[::2],strict=True):
        ext=a.state['shaft_mm'][block['first']:block['stop']]
        r.update(full_span_mm=float(np.ptp(ext)),shortest_mm=float(np.min(ext)),longest_mm=float(np.max(ext)))
    # At a transfer the interpolated root-to-rear vector follows a chord.
    # Its length can be shorter between two commands than at either knot.
    delta=a.state['shaft_mm'][:,None]*a.state['bases'][:,:,0]
    a.minimum=float(a.state['shaft_mm'].min())
    for row,block in zip(a.transfers,a.legs[1::2],strict=True):
        vectors=delta[block['first']:block['stop']]
        origin=vectors[:-1]
        step=np.diff(vectors,axis=0)
        den=np.sum(step**2,axis=1)
        t=np.clip(-np.sum(origin*step,axis=1)/np.maximum(den,1.e-25),0.,1.)
        lens=np.linalg.norm(origin+t[:,None]*step,axis=1)
        ix=int(np.argmin(lens))
        row.update(shaft_min_mm=float(lens[ix]),shaft_max_mm=float(np.max(np.linalg.norm(vectors,axis=1))),
                   from_knot=block['first']+ix,leg_fraction=float(t[ix]))
        assert 0.<row['shaft_min_mm']<=row['shaft_max_mm']+1.e-8<=1020.000001
        a.minimum=min(a.minimum,row['shaft_min_mm'])
    a.all_span=float(a.state['shaft_mm'].max())-a.minimum
    a.full_span=max(r["full_span_mm"] for r in a.visits)
    a.durations=[a.s[n] for n in ('sum_entry_s','scan_s','sum_exit_s','transfer_s','settle_s','imaging_s')]
    a.ymin=min(float(t['rear_y_mm']) for t in a.visits)
    a.zmax=max(abs(float(t['rear_z_mm'])) for t in a.visits)
    assert len(a.assign)==168 and len(a.visits)==a.s['visits'] and len(a.active)==a.s['visits_with_axial_changes']
    assert abs(sum(a.durations)-a.s['total_s'])<.0001
    return a
def modes(paths):
    return [read_mode(Path(p),t,n,id_) for p,(t,n,id_) in zip(paths,[('A','Fixed mount + axial feed','axial'),('B','Locked scan depth','locked'),('C','Shorter feed option','short'),('D','Previous 20 visits','fast'),('E','Moderate scan stroke','balance')])]
def regroup(mode,other):
    out=[]
    for r in mode.visits:
        owners=sorted({other.assign[q] for q in r['targets'].split()})
        out.append('  '.join('%02d'%i for i in owners))
    return out
def workbook(plans,out):
    doc=xlsxwriter.Workbook(str(out),{'strings_to_urls':False})
    doc.set_properties({'title':'ASRC | Fixed-mount inspection schedules','author':'ASRC','comments':'Simulation review only. Millimetres, seconds, degrees and newtons.'})
    def fmt(**kw):
        data=dict(font_name='Calibri',font_size=11,font_color='#'+INK,valign='vcenter')
        data.update(kw); return doc.add_format(data)
    title=fmt(bold=1,font_size=19,font_color='white',bg_color='#'+DK,indent=1)
    label=fmt(bold=1,font_size=11,bg_color='#'+TEAL,font_color='white',text_wrap=1,align='center')
    sub=fmt(font_size=11,font_color='#'+NAVY,bg_color='#'+TEAL0,indent=1,text_wrap=1)
    band=fmt(font_size=12,bold=1,font_color='#'+INK,bg_color='#'+BLUE0,indent=1)
    warn=fmt(font_size=11,font_color='#8A3B17',bg_color='#'+AMBER0,indent=1,text_wrap=1)
    link=fmt(font_color='#'+AZ,underline=1,bold=1,indent=1)
    highlight=fmt(font_color='#'+RED,bg_color='#FFF0DF',bold=1)
    digits={'mm':'0.000','N':'0.00000','deg':'0.00000','K':'0.000000','s':'0.00','axis':'0.00000000','err':'0.000E+00','num':'0','one':'0.0','time':'[mm]:ss.00'}
    formats={}
    def cell(typ,alt):
        if (typ,alt) not in formats:
            params=dict(bg_color=('#F2F7F9' if alt else 'white'),align='center')
            if typ in digits:params['num_format']=digits[typ]
            if typ in ('ids','notes'):params.update(align='left',text_wrap=True,indent=1)
            if typ in ('id','tag'):params.update(bold=1,font_color='#'+TEAL)
            formats[typ,alt]=fmt(**params)
        return formats[typ,alt]
    def tab(name,cap,note,widths,freeze=1,pos=4,tone=TEAL,cols=None):
        ws=doc.add_worksheet(name);ws.set_tab_color('#'+tone);ws.hide_gridlines(2)
        ws.set_zoom(86);ws.freeze_panes(pos,freeze);ws.set_landscape();ws.fit_to_pages(1,0)
        ws.repeat_rows(0,pos-1);ws.set_header('&RASRC / Simulation');ws.set_footer('&L'+name+'   &R&P / &N')
        ws.set_margins(.35,.35,.56,.55)
        for j,w in enumerate(widths):ws.set_column(j,j,w)
        cut=len(widths)-1 if cols is None else min(cols-1,len(widths)-1)
        ws.merge_range(0,0,0,cut,cap,title);ws.set_row(0,39)
        ws.merge_range(1,0,1,cut,note,sub);ws.set_row(1,34)
        if name!='Guide':ws.write_url(2,0,"internal:'Guide'!A1",link,'Guide')
        ws.set_row(2,22)
        return ws
    g=tab('Guide','ASRC    /    168 fasteners    •    Fixed-mount visit planner','A visit starts below the tank, passes up through the large oval once, acquires every listed ID and ends fully below the tank. All times are elapsed estimates.',[22,19,16,17,17,17,17,19,19],0,4)
    cols=['Mode','Visits','Exposures','Single visits','Visits with scan feed','Peak scan span (mm)','Mean targets / visit','Dwell (mm:ss)','Total (mm:ss)']
    g.write_row(3,0,cols,label);g.set_row(3,38)
    for j,m in enumerate(plans):
        s=m.s;i=j+4
        g.write_url(i,0,"internal:'"+m.code+" visits'!A1",link,m.code+'  /  '+('Axial' if j==0 else 'Locked' if j==1 else 'Short feed' if j==2 else 'Prior 20' if j==3 else 'Balanced'))
        for c,(v,typ) in enumerate([(s['visits'],'num'),(168,'num'),(s['singles'],'num'),(len(m.active),'num'),(max(0,round(s['largest_feed_range_mm'],6)),'mm'),(s['average_per_visit'],'s'),(1932/86400,'time'),(s['total_s']/86400,'time')],1):
            g.write(i,c,v,cell(typ,j%2))
        g.set_row(i,26)
    r=5+len(plans)
    g.merge_range(r,0,r,8,'Choose by available motion',band);g.set_row(r,26)
    for j,m in enumerate(plans):
        r+=1
        msg=('Lock the rear frame to the tank. Use only an internal axial actuator between holds, with no lateral translation or rotation.' if m.active else 'Keep the rear frame, axial feed and snake root position fixed from the first settled target through the last capture.')
        if j==2:msg='This alternative accepts one or more extra visits to reduce the required travel between exposures.'
        if j==3:msg='Use this earlier 20-visit schedule to check which groups were combined in mode A.'
        if j==4:msg='This option keeps the end-wall group together and limits the required stroke during scanning.'
        g.merge_range(r,0,r,8,m.code+'    '+m.title+'    /    '+msg,cell('notes',j%2));g.set_row(r,30)
    r+=2
    g.merge_range(r,0,r,8,'Open the visit schedule, lookup table or evidence for each mode',band);g.set_row(r,27)
    topics=['visits','captures','tensions','setup','changes','moves','payouts']
    for m in plans:
        r+=1;g.write(r,0,m.code,cell('tag',0))
        for i,n in enumerate(topics,1):
            g.write_url(r,i,"internal:'"+m.code+' '+n+"'!A1",link,n.capitalize())
        g.set_row(r,24)
    r+=1;g.write_url(r,1,"internal:'Target index'!A1",link,'Target index');g.set_row(r,23)
    for j,name in enumerate(['Hold margins','Guard test','Time estimates'],2):
        g.write_url(r,j,"internal:'"+name+"'!A1",link,name)
    instructions=[
       ('Limits','The 12 modeled tensions must stay from 2.5 to 26 N. Module turns must stay at or below 98 degrees for M5 and 24 degrees for M6. Amber flags indicate proximity to a limit.'),
       ('Near-limit flags','Tension closer than 0.05 N to a bound, or M5/M6 within 0.05 degrees of a cap, merits review. These display flags do not change the acceptance criteria.'),
       ('Coordinates','Tank frame in mm. Y is up, with the lower outer surface at Y = 0. The fixture origin is the rear anchor. Rail and side are the first two unit columns of the orientation.'),
       ('Approach and exit','The insertion shaft is allowed to feed during approach and withdrawal. Scan span is the internal axial range from the first hold to the last capture. The base only changes after full withdrawal.'),
       ('Acquisition','Each ID uses 1.5 s settling and 10 s for heating and imaging. Each row represents a simulated acquisition opportunity. Thermal contrast, inspection accuracy and flaw detection remain unmeasured.'),
       ('Time','The clock uses simultaneous 30 mm/s translation, 10 degrees/s rotation and 12 mm/s winches. Setup, acceleration, locking, cooling and operator delays are excluded.'),
       ('Traceability','Visit and target orders start at 1. Knot numbers start at 0 and match the CSV and NPZ files. Moves show loaded extrema. Tensions and payouts show the 168 stationary records.'),
       ('Safety','Simulation study only. Do not send these commands to a physical system. Check actual workspace, full shaft stroke, compliance, guide and rope contact, tracking errors and tank safety before testing.')]
    for i,(tag,line) in enumerate(instructions):
        r+=1;g.write(r,0,tag,cell('tag',i%2))
        g.merge_range(r,1,r,8,line,warn if i==len(instructions)-1 else cell('notes',i%2));g.set_row(r,38)
    def add(name,caption,desc,spec,data,fr=2,tone=TEAL,pan=9):
        ws=tab(name,caption,desc,[u[1] for u in spec],fr,4,tone,pan)
        ws.set_row(3,42)
        ws.write_row(3,0,[u[0] for u in spec],label)
        for j,row in enumerate(data):
            r=4+j;alt=j%2
            h=22
            for col,((title_,width,typ,*_),v) in enumerate(zip(spec,row,strict=True)):
                if typ=='time':v=float(v)/86400.
                elif typ in digits and v!='':v=float(v)
                elif typ=='ids':h=max(h,17*len(textwrap.wrap(v,int(width*.88)))+10)
                ws.write(r,col,v,cell(typ,alt))
            ws.set_row(r,h)
        ws.autofilter(3,0,3+len(data),len(spec)-1)
        for c,(a,_,typ,*_) in enumerate(spec):
            if typ=='N':ws.conditional_format(4,c,3+len(data),c,dict(type='cell',criteria='not between',minimum=2.55,maximum=25.95,format=highlight))
            if typ=='deg' and a[:2] in ('M5','M6'):
                ws.conditional_format(4,c,3+len(data),c,dict(type='cell',criteria='>=',value=(97.95 if a[:2]=='M5' else 23.95),format=highlight))
            if a=='Scan span (mm)':ws.conditional_format(4,c,3+len(data),c,dict(type='cell',criteria='>',value=.00001,format=highlight))
        return ws
    table=[('ID',14,'id'),('X (mm)',14,'mm'),('Y (mm)',14,'mm'),('Z (mm)',14,'mm')]
    for m in plans:table.extend([(m.code+' visit',13,'num'),(m.code+' order',14,'num'),(m.code+' capture time',18,'time')])
    keylist=[{q['id']:q for q in m.captures} for m in plans]
    lookup=[]
    for k in sorted(plans[0].assign):
        lookup.append([k,*[keylist[0][k]['target_'+a+'_mm'] for a in 'xyz'],*[s[k][w] for s in keylist for w in ('visit','order','captured_s')]])
    add('Target index','Fastener index    /    Original tank coordinates','Find a fastener ID, compare its visit number and read its elapsed completion time in each independent schedule.',table,lookup,1,NAVY)
    for j,m in enumerate(plans):
        prefix=m.code+' '
        color_=(TEAL,AZ,OCHRE,'6C578B','3D6069')[j]
        def draw(t,desc,spec,collection,fr=2,pan=9):
            name=prefix+t
            return add(name,m.code+'   /   '+m.title+'    •    '+t.capitalize(),desc,spec,
                [[row.get(n,'') for _,__,___,n in spec] for row in collection],fr,color_,pan)
        visit=('Visit',11,'num','visit');idx=('Order',11,'num','order');identity=('Target',15,'id','id')
        span=('Scan span (mm)',15,'mm','feed_range_mm')
        bend=[(k+' peak (°)',15,'deg',k+'_peak_deg') for k in ('M5','M6')]
        rng=[('Low (N)',14,'N','low_N'),('Peak (N)',14,'N','peak_N'),*bend]
        vref=plans[1-j] if j<2 else plans[0]
        refs=regroup(m,vref)
        rows_=[dict(r,correspond=refs[i],idlist=list_ids(r['targets'].split())) for i,r in enumerate(m.visits)]
        draw('visits','Read IDs in order. Each panel prefix applies to the numbers following it. The final column lists the source visit numbers in the comparison mode.',[
            visit,('Targets',12,'num','captures'),('Total done',12,'num','completed'),('Fasteners in acquisition order',64,'ids','idlist'),span,('Start',15,'time','start_s'),('Clear of tank',16,'time','fully_out_s'),('Duration (s)',14,'s','visit_s'),('Next move (s)',14,'s','transfer_after_s'),
            ('In (s)',12,'s','approach_s'),('Steer (s)',12,'s','steer_s'),('Dwell (s)',12,'s','hold_s'),('Out (s)',12,'s','withdraw_s'),*rng,('Mode '+vref.code+' visits',18,'notes','correspond')],rows_,2,7)
        seq=[idx,visit,identity]
        cap=[*seq,('Arrival',15,'time','arrival_s'),('Imaging starts',15,'time','imaging_start_s'),('Completed',15,'time','captured_s'),('Min standoff (mm)',15,'mm','standoff_min_mm'),('Max standoff (mm)',15,'mm','standoff_max_mm'),('Camera hits',13,'num','matched_camera_rays'),('Heating hits',13,'num','matched_heating_rays'),('Front grid rays',13,'num','front_grid_rays'),('Knot',12,'num','knot')]
        cap.extend([(f'{t.title()} {a.upper()}'+(' (mm)' if t!='look' else ''),15,'mm' if t!='look' else 'axis',t+'_'+a+('_mm' if t!='look' else '')) for t in ('target','lens','look') for a in 'xyz'])
        draw('captures','Each exposure has 5 camera rays, 5 heating rays and a 9-point front grid. All 168 fasteners appear exactly once.',cap,m.captures,3)
        rope=[q for q in m.captures[0] if q.endswith('_N')]
        draw('tensions','Newtons at settled capture. Consult Moves for peaks between holds. Amber identifies small modeled reserves.',[*seq,*[(s[:-2].replace('_',' ')+' (N)',14,'N',s) for s in rope],*[(s+' (°)',14,'deg',s+'_deg') for s in ('U1','U2','U3','U4','M5','M6')],('Tangent min',15,'K','min_stiffness_eigenvalue'),('Residual (N m)',16,'err','residual_Nm')],m.captures,3)
        draw('payouts','Modeled unstretched lengths at the capture knots. These values are not calibrated motor setpoints.',[*seq,*[(s[:-2].replace('_',' ')+' (mm)',15,'mm',s[:-2]+'_free_mm') for s in rope],('Axial length (mm)',16,'mm','shaft_mm')],m.captures,3)
        setup=[visit,('Tilt from up (°)',14,'deg','tilt_from_up_deg'),span,('Scan travel (mm)',15,'mm','feed_travel_mm'),('Full visit span (mm)',17,'mm','full_span_mm'),('Min shaft (mm)',15,'mm','shortest_mm'),('Max shaft (mm)',15,'mm','longest_mm')]
        setup.extend([(t.title()+' '+a.upper()+(' (mm)' if t=='rear' else ''),16,'mm' if t=='rear' else 'axis',t+'_'+a+('_mm' if t=='rear' else '')) for t in ('rear','rail','rail_side') for a in 'xyz'])
        setup.extend([('Max rear drift (mm)',17,'err','max_rear_drift_mm'),('Lateral drift (mm)',17,'err','max_lateral_root_drift_mm'),('Frame drift (°)',15,'deg','max_frame_change_deg'),('Min head Y in scan (mm)',16,'mm','min_in_bay_head_y_mm')])
        draw('setup','The rear point stays fixed while inserted. Full visit span includes insertion and withdrawal. Direction cosines define the rail. Drift includes numerical roundoff.',setup,m.visits,1)
        draw('changes','Exterior motion below Y = 0. Shaft limits include the shortest point on every chord. Leg fraction locates it after the listed command.',[('From',11,'num','from_visit'),('To',11,'num','to_visit'),('Start',15,'time','start_s'),('End',15,'time','end_s'),('Transfer (s)',15,'s','seconds'),('Rear path (mm)',16,'mm','rear_travel_mm'),('Root path (mm)',16,'mm','root_travel_mm'),('Below floor (mm)',16,'mm','below_floor_bound_mm'),('Shaft min (mm)',16,'mm','shaft_min_mm'),('Shaft max (mm)',16,'mm','shaft_max_mm'),('Min from knot',16,'num','from_knot'),('Leg fraction',16,'mm','leg_fraction'),*rng],m.transfers,2)
        draw('moves','Extrema over the sampled equilibria of each move, including transfers. A pure axial translation at constant shape has no interior winch changes.',[('Move',11,'num','move'),visit,('Phase',26,'text','phase'),('Approach ID',16,'text','goal_id'),('Start',15,'time','start_s'),('End',15,'time','end_s'),('Seconds',14,'s','duration_s'),('Low (N)',14,'N','min_tension_N'),('High (N)',14,'N','max_tension_N'),('M5 peak (°)',15,'deg','max_M5_deg'),('M6 peak (°)',15,'deg','max_M6_deg'),('Interior solves',14,'num','loaded_interiors'),('Knot A',13,'num','from_knot'),('Knot B',13,'num','to_knot')],m.segments,3)
    safety_tabs(plans,add,highlight)
    doc.close()
    # XlsxWriter defaults to localized font names. Use their English aliases.
    import re,zipfile
    aliases={'Jpan':'MS PGothic','Hang':'Malgun Gothic','Hans':'SimSun','Hant':'PMingLiU'}
    temp=Path(out).with_suffix('.writing')
    with zipfile.ZipFile(out) as src,zipfile.ZipFile(temp,'w') as dest:
        for member in src.infolist():
            data=src.read(member)
            if member.filename=='xl/theme/theme1.xml':
                xml=data.decode('utf-8')
                for tag,name in aliases.items():
                    xml=re.sub('script="'+tag+'" typeface="[^"]*"', 'script="'+tag+'" typeface="'+name+'"',xml)
                data=xml.encode('utf-8')
            dest.writestr(member,data)
    temp.replace(out)

# Printable field review. All graphics use the frozen schedules and CAD coordinates.
W,H=1190.,842.
def printer(out):
    root=Path(os.getenv('ASRC_FONTS','/usr/share/fonts/truetype/open-sans'))
    for a,b in [('r','Regular'),('b','Bold'),('s','Semibold'),('x','ExtraBold')]:
        pdfmetrics.registerFont(TTFont(a,str(root/('OpenSans-'+b+'.ttf'))))
    return Canvas(str(out),pagesize=(W,H),invariant=1,pageCompression=1)
def C(hex_):return HexColor('#'+hex_)
def measure(t,size=13,font='r'):return pdfmetrics.stringWidth(str(t),font,size)
def txt(c,x,y,t,size=13,col=INK,font='r',align='left',wid=None):
    text=str(t)
    if wid is not None and measure(t,size,font)>wid:size*=wid/measure(t,size,font)
    c.setFillColor(C(col));c.setFont(font,size)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,H-y,text)
def lines(c,x,y,width,text,size=13,col=INK,font='r',leading=19):
    p=[]
    for w in text.split():
        if measure(' '.join(p+[w]),size,font)>width:
            txt(c,x,y,' '.join(p),size,col,font)
            y+=leading;p=[]
        p.append(w)
    if p:txt(c,x,y,' '.join(p),size,col,font)
    return y+leading
def box(c,x,y,w,h,col,r=0,b=None):
    c.setFillColor(C(col));c.setLineWidth(.8)
    if b:c.setStrokeColor(C(b))
    c.roundRect(x,H-y-h,w,h,r,stroke=int(b is not None),fill=1)
def rule(c,x,y,u,v,col=STROKE,sw=1.):
    c.setStrokeColor(C(col));c.setLineWidth(sw);c.line(x,H-y,u,H-v)
def dot(c,x,y,r,col,b=None,lw=1.):
    c.setFillColor(C(col));c.setLineWidth(lw)
    if b:c.setStrokeColor(C(b))
    c.circle(x,H-y,r,fill=1,stroke=int(b is not None))
def poly(c,xy,stroke,fill=None,lw=1.2,closed=True):
    p=c.beginPath()
    for i,(x,y) in enumerate(xy):
        (p.lineTo if i else p.moveTo)(x,H-y)
    if closed:p.close()
    c.setStrokeColor(C(stroke));c.setLineWidth(lw)
    if fill:c.setFillColor(C(fill))
    c.drawPath(p,stroke=1,fill=int(bool(fill)))
def chip(c,x,y,label,tone,sz=11,w=30,h=20):
    box(c,x-w/2,y-h/2,w,h,tone,4);txt(c,x,y+sz*.34,label,sz,WHITE,'b','center')
def section(c,n,total,title,sub,tag):
    box(c,0,0,W,H,WHITE)
    box(c,42,28,62,25,DK,4)
    txt(c,73,46,'ASRC',13,WHITE,'x','center')
    txt(c,118,46,'U4+M2   /   500 g     •     TANK INSPECTION',12,TEAL,'b')
    txt(c,W-42,46,tag.upper(),12,MUTED,'b','right')
    txt(c,42,98,title,32,DK,'b',wid=W-84)
    txt(c,43,126,sub,15,MUTED,'r',wid=W-86)
    rule(c,42,790,W-42,790)
    txt(c,42,815,'ASRC     /     Single-oval study     •     Quasi-static simulation only     /     12 Dec 2026',11,MUTED,'s')
    txt(c,W-42,815,'%02d   /   %02d'%(n,total),11,INK,'b','right')
def kpi(c,x,y,v,l,n=None,tone=TEAL):
    txt(c,x,y,v,28,tone,'b')
    txt(c,x,y+24,l,13,INK,'b')
    if n:txt(c,x,y+44,n,11.5,MUTED,'r')
def compare_page(c,plans,total):
    a,b=plans[:2];s=a.s;n=s['visits']
    section(c,1,total,'168 fasteners in '+str(n)+' insertions','The rear fixture stays fixed during every visit. The only entrance is the large oval in the underside of the tank.','01    /    Decision brief')
    box(c,42,150,1106,139,DK,10)
    left=65
    vals=[(str(n),'insertions',f"{n-1} exterior changes"),('168 / 168','geometric captures','80 lower   /   63 upper   /   25 end'),(f"{a.shallow}–{s['peak_per_visit']}",'targets per visit',f"{s['average_per_visit']:.2f} on average"),(clock(s['total_s'],1),'modeled time','min : sec, including dwell')]
    for i,(num,label_,small) in enumerate(vals):
        x=left+[0,245,544,817][i]
        if i:rule(c,x-23,176,x-23,263,'33556C')
        txt(c,x,209,num,38,WHITE,'b')
        txt(c,x,239,label_,15,'8DE1CE','b')
        txt(c,x,263,small,12.5,'C4DCE5','r')
    txt(c,42,326,'Fixed-mount routes at a glance',19,DK,'b')
    dyrow={3:36,4:29,5:25}.get(len(plans),36)
    y=346
    box(c,42,y,1106,dyrow-3,BLUE0,3)
    for x,t in zip([55,403,497,597,726,885,1030],['MODE','VISITS','SINGLES','FEED VISITS','MAX SPAN','AVERAGE','TOTAL']):
        txt(c,x,y+dyrow*.66,t,11,MUTED,'b')
    for j,m in enumerate(plans):
        y+=dyrow
        q=m.s
        for x,t in zip([55,403,497,597,726,885,1030],[m.code+'    '+m.title,q['visits'],q['singles'],len(m.active),f"{q['largest_feed_range_mm']:.2f} mm",f"{q['average_per_visit']:.2f}",clock(q['total_s'],1)]):
            txt(c,x,y+dyrow*.69,t,13.2,TEAL if j==0 else INK,'b' if x in [55,403] else 's')
        rule(c,42,y+dyrow-1,1148,y+dyrow-1)
    y+=dyrow+19
    lines(c,43,y,1105,'Max span counts internal feed from the first hold to the last capture, including steering moves. Feed visits count scans with axial travel. Every route uses the shaft for entry and withdrawal. The rear mount moves only after the robot clears the tank.',13,MUTED,leading=19)
    y+=59
    txt(c,42,y,'Where the time goes in mode A',18,DK,'b')
    y+=14
    cols=[TEAL,'49A78C','246FA1','665DA2','B86F27',NAVY]
    x=42
    for v,col in zip(a.durations,cols):
        dx=1106*v/s['total_s'];box(c,x,y,dx,18,col);x+=dx
    y+=42
    for j,(val,l,co) in enumerate(zip(a.durations,['Insertion','Steering','Withdrawal','Outside moves','Settling','Imaging'],cols)):
        x=42+j*185
        dot(c,x+5,y-4,4.5,co)
        txt(c,x+17,y,l,12,MUTED,'s');txt(c,x+17,y+24,clock(val,1),15,DK,'b')
    y+=49
    box(c,42,y,546,777-y,TEAL0,6)
    box(c,601,y,547,777-y,AMBER0,6)
    diff=b.s['visits']-n
    txt(c,58,y+26,'What changes',15,TEAL,'b')
    lines(c,58,y+49,505,f"Mode A saves {diff} visits and {clock(b.s['total_s']-s['total_s'],1)} versus locking depth throughout the scan. The earlier 12-visit plan moved the rear support while scanning, so it is excluded.",13,INK,leading=18)
    txt(c,618,y+26,'What still needs testing',15,OCHRE,'b')
    lines(c,618,y+49,509,'The narrowest tension and bend reserves are too small to support a hardware release. The model checks geometry and static loads. Actual thermal response and defect detection remain untested.',13,INK,leading=18)
    c.showPage()
def map_page(c,a,n,total):
    section(c,n,total,'Which fasteners share an insertion','Numbers identify mode A visits. Dots are the registered CAD fastener centers. A line connects members of a group for identification only.','02    /    Coverage map')
    d=read(BAY/'source_evidence.json')
    records=read(BAY/'targets.json')
    by={r['id']:r['center_mm'] for r in records}
    body=d['floor_outline_xz_mm']
    circles=read(BAY/'excluded_circles.json')
    starts=[42,423,804]
    for i,(x,panel,count) in enumerate(zip(starts,['A1','A2','A3'],[80,63,25])):
        r=350 if i<2 else 344
        box(c,x,155,r,460,LIGHT,6)
        px=x+r*.5
        txt(c,x+14,183,panel+'   /   '+['Lower skin','Upper skin','End panel'][i],16,DK,'b')
        txt(c,x+r-14,183,str(count)+' IDs',13,TEAL,'b','right')
        txt(c,x+14,206,'X horizontal   /   '+('Z up' if i<2 else 'Y up'),11.5,MUTED,'s')
        rule(c,x+14,218,x+r-14,218)
        ids=[k for k in a.assign if k[:2]==panel]
        assert len(ids)==count
        visits=sorted(set(a.assign[k] for k in ids))
        scale=.554 if i<2 else .623
        mid=402 if i<2 else 331
        def point(u,v):return (px+(u-3.)*scale,mid-((v+14.) if i<2 else (v-142.5))*scale)
        def coords(k):return point(by[k][0],by[k][2 if i<2 else 1])
        floor=[point(*u) for u in body] if i<2 else [point(xx,yy) for xx,yy in [(-246,0),(-246,285),(252,285),(252,0)]]
        poly(c,floor,GREY,WHITE)
        if i==0:
            poly(c,[point(u,w) for u,v,w in d['aperture']['outline_mm']],TEAL,TEAL0)
            txt(c,px,391,'LARGE',11,TEAL,'b','center');txt(c,px,407,'OVAL',11,TEAL,'b','center')
            txt(c,px,427,'Access from below',10.7,TEAL,'s','center')
        if i==2:
            for hole in circles.values():
                arr=[point(u,v) for u,v,w in hole['outline_mm']]
                poly(c,arr,GREY,LIGHT,1.)
                u,v=point(*hole['center_mm'][:2])
                rule(c,u-6,v-6,u+6,v+6,GREY,1.25);rule(c,u-6,v+6,u+6,v-6,GREY,1.25)
        labels={}
        for j in visits:
            group=[k for k in ids if a.assign[k]==j]
            xy=np.array([coords(k) for k in group])
            col=color(j)
            if len(group)>1:poly(c,xy,col,None,1.5,False)
            for xx,yy in xy:dot(c,xx,yy,3.1,col,WHITE,.7)
            if i==0:
                if abs(xy[:,0].mean()-px)<55:
                    for q in group:
                        cx,cy=coords(q);dot(c,cx,cy,3.35,col,WHITE,.65)
                    labels[j]=[px+(-30 if len([z for z in labels if abs(labels[z][0]-px)<45])==0 else 30),562,xy[:,0].mean(),xy[:,1].mean()]
                else:
                    dd=-1 if xy[:,0].mean()<px else 1
                    labels[j]=[px+dd*155,xy[:,1].mean(),xy[:,0].mean(),xy[:,1].mean()]
            elif i==1:
                xx=xy[:,0].min() if xy[:,0].mean()<px else xy[:,0].max()
                labels[j]=[xx+(-35 if xx<px else 35),xy[:,1].mean(),xx,xy[:,1].mean()]
            else:labels[j]=[px-119,345,xy[:,0].min(),xy[:,1].mean()]
        for x0 in {entry[0] for entry in labels.values()}:
            column=sorted((entry for entry in labels.values() if entry[0]==x0),key=lambda r:r[1])
            for upper,lower in itertools.pairwise(column):
                drift=max(0.,(22.-(lower[1]-upper[1]))/2.)
                upper[1]-=drift
                lower[1]+=drift
        for j,(u,v,tx,ty) in labels.items():
            if i==0 and abs(u-px)<45:
                v=523
                rule(c,u,v,tx,ty,color(j),.96)
            else:rule(c,u,v,tx,ty,color(j),.96)
            chip(c,u,v,str(j).zfill(2),color(j),10.5,24,17)
        if i==2:
            txt(c,x+14,456,'Closed round openings',14,DK,'b')
            lines(c,x+14,479,r-28,'Both circles remain blocked. The panel is registered with the two skins. Missing walls use 5 mm simulation closures.',12.5,MUTED,leading=18)
        txt(c,x+14,596,f'{len(visits)} visit'+('s' if len(visits)>1 else '')+' touch'+('' if len(visits)>1 else 'es')+' this panel',11.5,MUTED,'s')
    v=a.tallest
    actual=[k for k in v['targets'].split() if k.startswith('A1')]
    txt(c,42,655,'The largest group',18,DK,'b')
    if len(actual) and 'A3' in v['panels']:
        msg=f"Visit {int(v['visit']):02d} combines {len(actual)} lower-skin targets ({', '.join(q[3:] for q in actual)}) with {int(v['captures'])-len(actual)} end-panel targets. The same visit appears on both panels."
    else:
        msg=f"Visit {int(v['visit']):02d} covers {v['captures']} targets. A visit that spans panels counts once in the total."
    lines(c,42,684,1070,msg,14,INK,leading=20)
    txt(c,42,735,'Counting rule',15,TEAL,'b')
    lines(c,42,758,1090,'All 168 IDs are distinct. The denominator is the specified fastener list. A geometric pass does not establish 100% tank surface coverage or thermal detection probability.',12.4,MUTED,leading=17)
    c.showPage()


def run_table(c,m,n,total):
    s=m.s
    section(c,n,total,f"Mode {m.code}    /    {m.title}",f"{len(m.visits)} visits    •    {s['transfers']} exterior changes    •    {len(m.active)} visits with internal feed    •    {clock(s['total_s'],1)} elapsed    •    Times in mm:ss, rounded independently.",'Visit order    /    '+m.code)
    top=151
    cols=[53,101,164,225,760,827,902,971,1056]
    box(c,42,top,1106,32,DK,4)
    for i,(x,label_) in enumerate(zip(cols,['VISIT','IDs','DONE','FASTENERS IN CAPTURE ORDER','START','CLEAR','NEXT (s)','SPAN (mm)','HIGH (N)'])):
        txt(c,x,top+21,label_,10.7,WHITE,'b')
    nr=len(m.visits)
    heights=[]
    titles=[]
    for u in m.visits:
        s1=list_ids(u['targets'].split())
        if measure(s1,11.7,'s')<515:seq=[s1]
        elif '    /    ' in s1 and max(measure(w,11.4,'s') for w in s1.split('    /    '))<518:
            seq=s1.split('    /    ')
        else:
            tags=u['targets'].split()
            j=next((i-1 for i in range(1,len(tags)+1) if measure(list_ids(tags[:i]),11.6,'s')>510),len(tags)//2)
            seq=[list_ids(tags[:j]),list_ids(tags[j:])]
        heights.append(1.0+.77*(len(seq)-1));titles.append(seq)
    step=min(24.3,539/sum(heights))
    y=184
    for i,(u,seq) in enumerate(zip(m.visits,titles)):
        v=i+1
        h=heights[i]*step
        if i%2==0:box(c,42,y,1106,h,LIGHT)
        rule(c,42,y,1148,y,'D6E0E6',.42)
        tone=color(v)
        chip(c,66,y+h/2,str(v).zfill(2),tone,10.1,27,min(16.,h-2))
        dy=y+h/2+4.
        txt(c,111,dy,u['captures'],11.3,INK,'b','center')
        txt(c,175,dy,u['completed'],11.3,MUTED,'s','center')
        for t,sub in enumerate(seq):
            txt(c,225,dy-(len(seq)-1)*6.35+12.7*t,sub,11.4,INK,'s',wid=519)
        for x,vv in zip([776,844],[u['start_s'],u['fully_out_s']]):txt(c,x,dy,clock(vv),11.5,INK,'s','center')
        transfer=f"{float(u['transfer_after_s']):.1f}" if i+1<nr else '—'
        txt(c,924,dy,transfer,11.5,MUTED,'s','center')
        feed=float(u['feed_range_mm'])
        if feed>1.e-6:box(c,966,y+1,66,h-2,AMBER0,3)
        txt(c,999,dy,f'{feed:.2f}' if feed>1.e-6 else '0',11.5,OCHRE if feed>1.e-6 else MUTED,'b' if feed>1.e-6 else 'r','center')
        txt(c,1086,dy,f"{float(u['peak_N']):.4f}",11.5,INK,'s','center')
        y+=h
    rule(c,42,y,1148,y)
    y=max(y+22,729)
    txt(c,43,y,'Reading the table',13,TEAL,'b')
    txt(c,174,y,'A panel prefix applies to every number up to the next prefix. Clear is the time of full withdrawal. Next gives the move to the next fixture position.',12,MUTED,'r',wid=969)
    txt(c,43,y+23,'Span measures shaft travel range during scanning only. High is the peak tension during insertion, scanning and withdrawal. See the workbook for transfers and rope IDs.',12,MUTED,'r',wid=1098)
    c.showPage()
def chart_page(c,a,n,total):
    s=a.s
    section(c,n,total,'The fixture stays still while the arm moves','The station with the largest axial range is shown at the shallowest and deepest scan commands. Both use the same rear point and rail direction.','Mode A    /    Motion check')
    peak=max(a.visits,key=lambda r:float(r['feed_range_mm']))
    vid=int(peak['visit'])
    v=a.legs[(vid-1)*2]
    data=a.state
    arr=np.arange(v['first'],v['stop'])
    mask=np.where(data['keys'][arr]!='')[0]
    arr=arr[mask.min():mask.max()+1]
    z=data['shaft_mm'][arr]
    inds=[arr[np.argmin(z)],arr[np.argmax(z)]]
    x0,y0=67,203
    box(c,42,150,623,316,LIGHT,6)
    txt(c,x0,180,f"Visit {vid:02d}   /   Side view along the rail plane",16,DK,'b')
    rear=data['root'][inds[0]]-data['bases'][inds[0],:,0]*data['shaft_mm'][inds[0]]
    axis=data['bases'][inds[0],:,0].copy();axis[1]=0;axis/=np.linalg.norm(axis)
    def proj(pos):
        return np.array([np.asarray(pos)@axis,np.asarray(pos)[1]])
    def point_set(i):
        b=data['bases'][i]
        spine=data['nodes'][i]@b.T+data['root'][i]
        look=(b@data['frames'][i,-1])[:,0]
        return np.array([proj(q) for q in [rear,*spine,spine[-1]+66.*look]])
    pts=[point_set(i) for i in inds]
    lo=np.concatenate(pts).min(axis=0);hi=np.concatenate(pts).max(axis=0)
    f=min(548./(hi[0]-lo[0]),201./(hi[1]-lo[1]))
    dx=349.-f*(hi[0]+lo[0])/2;dy=309.+f*(hi[1]+lo[1])/2
    def tr(p):return (dx+p[0]*f,dy-p[1]*f)
    rule(c,x0,dy,640,dy,GREY,1)
    txt(c,x0,dy-8,'Y = 0    /    underside',11,MUTED,'s')
    for j,pts_ in enumerate(pts):
        u,t=tr(pts_[0]);x,y=tr(pts_[1]);col=[AZ,TEAL][j]
        if not j:rule(c,u,t,x,y,'8BA0AD',4)
        rule(c,u,t,x,y,col,1.3)
        poly(c,[tr(q) for q in pts_[1:-1]],col,lw=3.,closed=False)
        for k in range(2,51,8):dot(c,*tr(pts_[k]),2.2,WHITE,col,1.3)
        rule(c,*tr(pts_[-2]),*tr(pts_[-1]),col,5.)
        dot(c,x,y,3.3,col)
    dot(c,u,t,5.,DK,WHITE,.8)
    txt(c,u+11,t+4,'Fixed anchor',10.7,DK,'b')
    for i,col in enumerate([AZ,TEAL]):
        xx=x0+i*295
        rule(c,xx,441,xx+20,441,col,3)
        txt(c,xx+28,445,('Shallow' if not i else 'Deep')+f"   /   {float(data['shaft_mm'][inds[i]]):.2f} mm",12.3,col,'b')
    box(c,680,150,468,316,TEAL0,6)
    txt(c,699,180,'Required internal travel',16,DK,'b')
    txt(c,699,211,'Visit',11,MUTED,'b');txt(c,781,211,'Targets',11,MUTED,'b')
    txt(c,875,211,'Span (mm)',11,MUTED,'b');txt(c,1021,211,'Travel (mm)',11,MUTED,'b')
    step=min(25.,179/max(1,len(a.active)))
    for j,v in enumerate(a.active):
        yy=232+j*step
        for x,val in zip([699,781,875,1021],[v['visit'].zfill(2),v['captures'],f"{float(v['feed_range_mm']):.2f}",f"{float(v['feed_travel_mm']):.2f}"]):
            txt(c,x,yy,val,12.4 if step>=17 else 11.5,TEAL if x==699 else INK,'b' if x==699 else 's')
    rule(c,699,410,1124,410,'A9D4CC')
    lines(c,699,433,426,'Span is the deepest minus shallowest position. Travel adds all back-and-forth motion during the scan.',12,MUTED,leading=17)
    txt(c,42,501,'Coverage by visit',18,INK,'b')
    txt(c,1148,501,'Amber line   /   shaft changes between holds',12,OCHRE,'b','right')
    base=665;dy=119./max(s['shots_per_run']);dx=1102./len(a.visits)
    for j,v in enumerate(a.visits):
        x=44+j*dx;h=dy*int(v['captures']);col=color(j+1)
        box(c,x+4,base-h,dx-8,h,col,1.7)
        if float(v['feed_range_mm'])>1.e-5:box(c,x+4,base+2,dx-8,3.5,'D48730')
        txt(c,x+dx/2,base-h-7,v['captures'],12,DK,'b','center')
        txt(c,x+dx/2,base+24,'%02d'%(j+1),11.5,MUTED,'s','center')
    rule(c,42,base,1148,base)
    txt(c,42,725,'Fixture geometry',14,TEAL,'b')
    lines(c,42,750,1093,f"Tilt is {s['min_entry_tilt_deg']:.1f}°–{s['max_entry_tilt_deg']:.1f}° from vertical. The anchor reaches {abs(a.ymin):.0f} mm below the tank. Including entry and withdrawal, the largest single-visit shaft span is {a.full_span:.1f} mm. Across the whole mission, including exterior changes, it is {a.all_span:.1f} mm. Check the available space and stroke before bench tests.",13,MUTED,leading=18)
    c.showPage()
def audit_page(c,plans,n,total):
    a=plans[0];s=a.s
    section(c,n,total,'What the checks establish','The values below come from the simulated schedule. A small numerical reserve can disappear with real positioning error, friction or compliance.','Evidence    /    Limits')
    kpi(c,42,192,f"{s['frames']:,}",'Recorded states','Loaded command replay')
    kpi(c,317,192,f"{s['checks']:,}",'Swept checks','Body, shaft and probe')
    kpi(c,592,192,f"{s['knots']:,}",'Command knots',f"{s['motion_legs']} moving stages")
    locations=len({(r['visit'],r['stage'],r['sample']) for r in a.reference})
    kpi(c,866,192,len(a.reference),'Reference comparisons',f'{locations} locations, including all holds')
    box(c,42,257,1106,33,DK,4)
    for x,l in [(56,'MODE A CHECK'),(401,'CRITERION'),(622,'OBSERVED'),(877,'RESERVE OR INTERPRETATION')]:
        txt(c,x,279,l,11.7,WHITE,'b')
    lo,hi,g,h=s['peaks']
    entries=[
        ('12 rope tensions','2.5–26 N',f'{lo:.5f}–{hi:.5f} N',f'{min(lo-2.5,26.-hi):.5f} N to a limit'),
        ('U1 to U4 peak turn','≤ 100° per module',f"{s['max_upper_turn_deg']:.5f}°",f"{100.-s['max_upper_turn_deg']:.5f}° remaining"),
        ('M5 module turn','≤ 98°',f'{g:.5f}°',f'{98-g:.5f}° remaining'),
        ('M6 module turn','≤ 24°',f'{h:.5f}°',f'{24-h:.5f}° remaining'),
        ('Front grid working distance','3–28 mm',f"{s['low_window']:.5f}–{s['high_window']:.5f} mm",f"{28.-s['high_window']:.5f} mm at far limit"),
        ('Arm / probe clearance at holds','5 mm + 0.5 mm CAD allowance','Extra margin at capture',f"{s['min_pose_arm_spare_at_capture_mm']:.5f} / {s['min_pose_probe_spare_at_capture_mm']:.5f} mm"),
        ('Highest outside transfer bound','Below Y = −5.5 mm',f"{s['highest_transfer_y_mm']:.3f} mm",'Fixture repositioning only'),
        ('Fixed rear frame','< 0.000001 mm drift',f"{s['max_rear_mm']:.2e} mm",f"{s['max_rotation_deg']:.4f}° rotation"),
        ('Minimum scaled tangent eigenvalue','Positive',f"{s['min_K']:.6f}",'Quasi-static test only'),
        ('Peak equilibrium residual','≤ 2e−7 N m',f"{s['max_residual']:.3e} N m",'At sampled equilibria')]
    for i,row in enumerate(entries):
        yy=290+i*28.8
        if not i%2:box(c,42,yy,1106,28.8,LIGHT)
        for j,(x,t) in enumerate(zip([56,401,622,877],row)):txt(c,x,yy+19.5,t,12.7, OCHRE if i<6 and j==3 else INK,'s' if j in [0,3] else 'r')
    rule(c,42,579,1148,579)
    grid=[(42,548,'How to read the result',TEAL),(602,546,'Before a hardware trial',OCHRE)]
    for j,(x,w,title,tone) in enumerate(grid):
        txt(c,x,616,title,17,tone,'b')
        if j==0:
            proof=a.proof
            message=f"Each ID has five camera rays, five heating-footprint rays and nine working-distance checks. Motion is checked at 32 subdivisions of changing commands, plus endpoint sweeps. The {s['visits']}-visit minimum applies to the {proof['catalogue_count']} candidates in this catalogue. Other fixture poses can change that result."
        else:
            message='The arm is represented by a 63 mm envelope, the shaft by a 40 mm envelope and the probe by a 24 × 32 × 66 mm box. Verify installed clearances, pulley and line contact, mount stiffness, tracking, thermal response and safety before operating in a real tank.'
        lines(c,x,642,w-23,message,13.4,INK,leading=19.5)
    rule(c,42,744,1148,744)
    txt(c,42,766,'Clock assumptions    /    30 mm/s translation   •   10°/s rotation   •   12 mm/s payout   •   Initial setup, latching, acceleration, cooling and operator time excluded.',12,MUTED,'s',wid=1100)
    c.showPage()
def safety_tabs(plans,add,highlight):
    from sensitivity import exposure_margins,guard_counts,slowing
    def values(fn):
        return [list(r.values())for m in plans for r in fn(m)]
    reserve=add('Hold margins','How much room remains at each settled capture?',
      'Positive values show remaining room to the named boundary. Arm and probe values are extra clearance beyond 5.5 mm. The flag threshold of 0.01 applies separately in each unit. Transient poses are excluded.',
      [('Mode',12,'id'),('Order',10,'num'),('ID',14,'id'),('Visit',10,'num'),('Nearest rope',15,'text'),('Bound (N)',13,'s'),
       ('Tension spare (N)',15,'deg'),('M5 spare (°)',14,'deg'),('M6 spare (°)',14,'deg'),('U spare (°)',14,'deg'),
       ('Arm spare (mm)',15,'deg'),('Probe spare (mm)',15,'deg'),('Grid spare (mm)',15,'deg')],
       values(exposure_margins),fr=3,tone=OCHRE)
    reserve.conditional_format(4,6,3+168*len(plans),12,dict(type='cell',criteria='less than',value=.01,format=highlight))
    add('Guard test','Simultaneous extra margin at the 168 captures',
      'Apply the same number separately in N, degrees and mm. A hold is counted once if it misses any extra threshold. The four individual counts can overlap. This is a sensitivity calculation on the original poses.',
      [('Mode',12,'id'),('Extra margin',15,'mm'),('Below tension',15,'num'),('Below bend',15,'num'),('Below clearance',17,'num'),('Below range',15,'num'),
       ('Below any',15,'num'),('Meet all four',16,'num')],values(guard_counts),fr=2,tone=OCHRE)
    specs=[('Mode',11,'id'),('Visits',10,'num'),('Full stops',12,'num'),('Ramp (s)',13,'s'),('Shaft cap (mm/s)',15,'s'),
       ('Per change (s)',14,'s'),('Added setup (s)',15,'s'),('Nominal max shaft rate (mm/s)',20,'s'),('Moves over 30 mm/s',17,'num'),
       ('Motion (s)',14,'s'),('Holds (s)',14,'s'),('Total (s)',14,'s'),('Elapsed',16,'time')]
    add('Time estimates','Sensitivity to setup delay and commanded speed',
       'Blank ramp is the nominal motion clock. A numeric ramp adds a 30 mm/s shaft cap. Positive ramps also stop at every motion knot. Setup is charged only between visits. These assumptions require testing.',
       specs,[v+[v[-1]]for v in values(slowing)],fr=2,tone=OCHRE)

def revised_groups(a,d):
    newer={frozenset(v['targets'].split()):v for v in a.visits}
    older={frozenset(v['targets'].split()):v for v in d.visits}
    overlap=newer.keys() & older.keys()
    assert len(overlap)==12 and sum(map(len,overlap))==100
    assert set(a.assign)==set(d.assign)
    changed=[v for group,v in newer.items() if group not in overlap]
    assert len(changed)==7 and len(older)-len(overlap)==8
    assert a.assign['A2-035']==a.assign['A1-036']==a.assign['A1-040']
    assert a.assign['A2-043']==a.assign['A2-001']
    return [dict(visit=int(v['visit']),holds=int(v['captures']),span_mm=float(v['feed_range_mm']),
             previous_visits=' '.join('%02d'%i for i in sorted({d.assign[k]for k in v['targets'].split()})),
             targets=v['targets']) for v in changed]

def merge_page(c,plans,n,total):
    a,_,_,d,_=plans
    changes=revised_groups(a,d)
    section(c,n,total,'How eight visits became seven',
      'The 19-visit route keeps 12 groups covering 100 targets. The remaining 68 fasteners move into the seven groups below.','Regrouping    /    D to A')
    box(c,42,151,1106,102,DK,7)
    delta=d.s['total_s']-a.s['total_s']
    for i,(num,title) in enumerate([('20 to 19','insertions'),('68 / 68','reassigned IDs covered'),('0','single-target visits'),(f'{abs(delta):.2f} s',('saved' if delta>=0 else 'added')+' vs. mode D')]):
        x=[66,332,601,859][i]
        if i:rule(c,x-24,172,x-24,232,'3B596C')
        txt(c,x,201,num,29,WHITE,'b')
        txt(c,x,230,title,14,'9FE4D7','s')
    box(c,42,276,1106,33,BLUE0,3)
    for x,l in [(57,'VISIT A'),(143,'IDs'),(203,'PRIOR VISITS D'),(363,'NEW CAPTURE ORDER'),(1039,'SPAN (mm)')]:
        txt(c,x,297,l,11.5,MUTED,'b')
    for j,v in enumerate(changes):
        y=310+j*39
        if j%2==0:box(c,42,y,1106,39,LIGHT)
        chip(c,78,y+19.5,str(v['visit']).zfill(2),color(v['visit']),11.5,33,21)
        txt(c,151,y+24,v['holds'],14,INK,'b','center')
        txt(c,203,y+24,v['previous_visits'].replace(' ','   '),13,MUTED,'s',wid=146)
        txt(c,363,y+24,list_ids(v['targets'].split()),12.2,INK,'s',wid=649)
        txt(c,1113,y+24,f"{v['span_mm']:.2f}",13,INK,'b','right')
        rule(c,42,y+39,1148,y+39)
    txt(c,44,606,'A prior visit can appear in several rows when its members split. The span includes all axial motion between the first and last holds.',12.3,MUTED)
    box(c,42,629,538,141,TEAL0,7)
    box(c,596,629,552,141,BLUE0,7)
    txt(c,61,659,'A longer pass on the upper skin',17,TEAL,'b')
    txt(c,615,659,'A transfer inside the tank',17,AZ,'b')
    lines(c,61,686,497,f"Visit {a.assign['A2-001']:02d} takes A2-037, A2-040 and A2-043 into the group containing A2-001. The resulting 26-target pass frees the neighboring group to reach the lower skin without an extra insertion.",13.3,INK,leading=19.3)
    lines(c,615,686,508,f"Visit {a.assign['A2-035']:02d} combines 16 upper targets with A1-036 and A1-040. The direct probe sweep failed near the panel change. Five intermediate poses let the probe turn while the fixture stays locked.",13.3,INK,leading=19.3)
    c.showPage()

def buffer_page(c,plans,n,total):
    from sensitivity import guard_counts,slowing
    a,b,_,d,_=plans
    gs=[guard_counts(m)for m in (d,a)]
    costs=slowing(a)
    def scenario(r,s):return next(t for t in costs if t['ramp_s']==r and t['outside_overhead_per_change_s']==s)
    s=a.s
    section(c,n,total,'How much operating room remains?',
      'Extra margin and timing sensitivities use the same trajectories. Neither calculation measures reliability or physical cycle time.','Sensitivity   /   mode A')
    box(c,42,151,534,442,LIGHT,8)
    box(c,593,151,554,442,LIGHT,8)
    txt(c,61,188,'Holds meeting four extra margins',18,DK,'b')
    txt(c,61,213,'Each threshold uses N for force, degrees for bend and mm for',13,MUTED)
    txt(c,61,232,'clearance and front range. Counts are out of 168.',13,MUTED)
    for i,(co,tag)in enumerate([('879FAA','D   /   prior 20 visits'),(TEAL,'A   /   selected')]):
        x=[63,337][i]
        box(c,x,251,18,10,co,2);txt(c,x+27,261,tag,12,INK,'s')
    for j,(low,high)in enumerate(zip(*gs)):
        v=low['guard_size'];y=299+j*51
        txt(c,61,y+12,'Nominal'if not v else ('+ %.3f'%v).rstrip('0'),13.5,DK,'b')
        for z,p in enumerate([low,high]):
            q=p['all_four_spares'];col=['879FAA',TEAL][z]
            box(c,157,y-9+16*z,341,11,'DDE9ED',2)
            if q>0:box(c,157,y-9+16*z,341*q/168,11,col,2)
            txt(c,549,y+1+16*z,q,13,TEAL if z else MUTED,'b','right')
    lines(c,61,553,491,'The counts describe stationary holds. Moves can approach a limit more closely. Use the workbook to locate each limiting channel.',12.7,MUTED,leading=18)
    txt(c,613,188,'Timing under alternative assumptions',18,DK,'b')
    txt(c,613,213,'The same 32:12 of settling and imaging is included in each row.',12.9,MUTED)
    rows=[('Original clock','',0.),('Also limit shaft speed to 30 mm/s',0.,0.),('0.25 s ramps and full stops',.25,0.),('Ramps and 30 s per outside change',.25,30.),('Ramps and 60 s per outside change',.25,60.)]
    top=scenario(.25,60.)['total_s']
    for j,(desc,r,u)in enumerate(rows):
        point=scenario(r,u);dt=point['total_s']
        y=251+j*50
        txt(c,613,y,desc,13.2,INK,'s')
        txt(c,1126,y,clock(dt,1),14,DK,'b','right')
        w=514*dt/top
        box(c,613,y+10,w,10,AZ,2)
        box(c,613,y+10,514*point['hold_s']/top,10,TEAL,2)
        if u:box(c,613+w-514*point['additional_setup_s']/top,y+10,514*point['additional_setup_s']/top,10,OCHRE,2)
    for j,(col,k)in enumerate([(TEAL,'Holds'),(AZ,'Motion'),(OCHRE,'Exterior setup')]):
        x=613+j*135;box(c,x,496,15,9,col,1);txt(c,x+23,505,k,12,INK,'s')
    lines(c,613,537,506,f"Ramp scenarios enforce a 30 mm/s shaft cap, a stop at every motion knot and {s['transfers']} outside changes. No motor acceleration, cooling time or locking delay has been measured.",12.8,MUTED,leading=18)
    box(c,42,614,1105,159,DK,7)
    txt(c,63,649,'Before a bench trial',18,WHITE,'b')
    p=gs[1][2]
    txt(c,63,696,f"{p['all_four_spares']} / 168",29,'99E4D7','b')
    txt(c,63,722,'meet every +0.01 threshold',13.1,WHITE,'s')
    txt(c,63,744,'at a stationary capture',13.1,WHITE,'s')
    rule(c,340,640,340,748,'395971')
    summary=f"At +0.01, {p['below_tension_N']} holds are tight on tension, {p['below_bend_deg']} on bend, {p['below_geometry_mm']} on clearance and {p['below_grid_mm']} on range. These counts overlap. Test the smallest margins on a dry mock-up with metrology and force sensors. Check the entire approach and withdrawal before attempting a full sequence."
    lines(c,369,659,741,summary,14,WHITE,'r',leading=22)
    c.showPage()

def pdf(plans,path):
    c=printer(path);c.setTitle('ASRC | 168 fasteners in '+str(len(plans[0].visits))+' visits');c.setAuthor('ASRC')
    n=6+len(plans)
    compare_page(c,plans,n)
    map_page(c,plans[0],2,n)
    chart_page(c,plans[0],3,n)
    for j,m in enumerate(plans):run_table(c,m,4+j,n)
    audit_page(c,plans,n-2,n)
    merge_page(c,plans,n-1,n)
    buffer_page(c,plans,n,n)
    c.save()
def render(data,path):
    import fitz
    doc=fitz.open(data)
    path.mkdir(exist_ok=True,parents=True)
    for index,page in enumerate(doc):
        for x0,y0,x1,y1,txt_,*rest in page.get_text('blocks'):
            assert min(x0,y0)>1 and x1<W and y1<H,(index,txt_)
        page.get_pixmap(matrix=fitz.Matrix(.91,.91),alpha=False).save(str(path/f'p{index+1}.png'))
    assert '168 fasteners' in doc[0].get_text()
    print('PDF',len(doc),'pages')
def build(out,paths):
    m=modes(paths)
    out.mkdir(exist_ok=True,parents=True)
    pdf(m,out/(BASE+'-Plan.pdf'));workbook(m,out/(BASE+'-Schedule.xlsx'))
    render(out/(BASE+'-Plan.pdf'),out/'previews')
if __name__=='__main__':build(Path(sys.argv[1]),sys.argv[2:])
