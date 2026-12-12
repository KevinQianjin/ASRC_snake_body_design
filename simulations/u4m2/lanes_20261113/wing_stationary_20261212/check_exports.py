"""Cross-check the static schedule, proof tables, and portable archive."""
import codecs, csv,datetime as dt,gzip,hashlib,html,io,json,re,sqlite3,sys,zipfile
from pathlib import Path
import numpy as np
def compare(a,b,abs_error=1.e-6):
    np.testing.assert_allclose(np.array(a,dtype=float),np.array(b,dtype=float),rtol=0,atol=abs_error)
def secs(t):
    if isinstance(t,dt.timedelta):return t.total_seconds()
    if isinstance(t,dt.time):return t.hour*3600+t.minute*60+t.second+t.microsecond*1.e-6
    return 86400*float(t)
def rows(f):
    with f.open(newline='',encoding='utf-8') as fp:return list(csv.DictReader(fp))
def workbook(directory,paths):
    import openpyxl
    import fitz
    file=next(directory.glob('ASRC-168-Fixed-Mount-*.xlsx'))
    book=openpyxl.load_workbook(file,data_only=False)
    assert len(book.sheetnames)==5+7*len(paths)
    urls=0
    for sheet in book:
        for row in sheet.iter_rows():
            for c in row:
                assert c.data_type not in ('e','f'),(c.coordinate,c.value)
                if c.hyperlink:
                    location=c.hyperlink.location
                    assert location and location.split('!')[0].strip("'") in book.sheetnames,location
                    urls+=1
    assert urls>=len(paths)*7
    def get(name):
        return [list(x) for x in book[label+' '+name].iter_rows(min_row=5,values_only=True)]
    for label,p in zip('ABCDE',paths):
        stats=json.loads((p/'summary.json').read_text())
        captures=rows(p/'captures.csv')
        visits=rows(p/'visits.csv')
        actual=get('visits')
        assert len(actual)==len(visits)==stats['visits']
        for t,x in zip(actual,visits):
            compare(t[:3],[x['visit'],x['captures'],x['completed']])
            compare(t[4],x['feed_range_mm'])
            compare([secs(n) for n in t[5:7]],[x['start_s'],x['fully_out_s']],.0006)
        assert len(get('setup'))==len(visits)
        assert len(get('changes'))==len(visits)-1
        assert len(get('moves'))==stats['motion_legs']
        observed=get('captures')
        forces=get('tensions')
        pays=get('payouts')
        assert len(observed)==len(forces)==len(pays)==len(captures)==168
        names=[n for n in captures[0] if n.endswith('_N')]
        assert len(names)==12
        for r,t,v,w in zip(captures,observed,forces,pays):
            assert r['id']==t[2]==v[2]==w[2]
            compare(v[:2],[r['order'],r['visit']])
            compare([secs(n)for n in t[3:6]],[r['arrival_s'],r['imaging_start_s'],r['captured_s']],.0006)
            compare(t[6:12],[r[f]for f in ('standoff_min_mm','standoff_max_mm','matched_camera_rays','matched_heating_rays','front_grid_rays','knot')])
            compare(v[3:15],[r[n]for n in names])
            compare(v[15:21],[r[n+'_deg']for n in ('U1','U2','U3','U4','M5','M6')])
            compare(w[3:15],[r[n[:-2]+'_free_mm'] for n in names])
        print('PASS |',label,len(visits),'visits,',len(captures),'holds, 2016 tensions and 2016 unstretched lengths',flush=True)
    from scorecards import modes
    from sensitivity import exposure_margins,guard_counts,slowing
    plans=modes(paths)
    for sheet,fn in [('Hold margins',exposure_margins),('Guard test',guard_counts),('Time estimates',slowing)]:
        actual=list(book[sheet].iter_rows(min_row=5,values_only=True))
        target=[list(d.values())for m in plans for d in fn(m)]
        assert len(actual)==len(target)
        for observed,want in zip(actual,target,strict=True):
            if sheet=='Time estimates':
                compare(secs(observed[-1]),want[-1],.0006)
                observed=observed[:-1]
            for v,w in zip(observed,want,strict=True):
                if isinstance(w,str):assert (v or '')==w
                else:compare(v,w,1.e-6)
        print('PASS |',sheet,len(actual),'rows',flush=True)
    print('PASS |',len(book.sheetnames),'sheets and',urls,'internal workbook links',flush=True)
    doc=fitz.open(next(directory.glob('ASRC-168-Fixed-Mount-*.pdf')))
    assert len(doc)==len(paths)+6
    for i,page in enumerate(doc):
        text=page.get_text()
        assert 'ASRC' in text and len(text)>150
        for x0,y0,x1,y1,*_ in page.get_text('blocks'):
            assert 0<x0<x1<page.rect.width and 0<y0<y1<page.rect.height
        assert len(page.get_images())==0
    for j,p in enumerate(paths):
        count=len(rows(p/'visits.csv'))
        assert f'{count} visits' in doc[3+j].get_text()
    print('PASS |',len(doc),'PDF pages with live text and vector graphics',flush=True)

def language(folder):
    import fitz
    intervals=[(0x2e80,0x2fdf),(0x3005,0x3007),(0x31c0,0x31ef),(0x3400,0x4dbf),
               (0x4e00,0x9fff),(0xf900,0xfaff),(0x20000,0x2ffff),(0x30000,0x33fff)]
    han=re.compile('['+''.join(chr(i)+'-'+chr(j) for i,j in intervals)+']')
    def verify(name,s):
        if s.isascii() and chr(92) not in s and '&' not in s:return
        def uncode(m):
            n=int(m.group(1) or m.group(2) or m.group(3),16)
            return chr(n) if n<=0x10ffff else m.group()
        for _ in range(2):
            s=html.unescape(s)
            s=re.sub(r'\\u([0-9a-fA-F]{4})|\\U([0-9a-fA-F]{8})|\\u\{([a-fA-F0-9]{4,6})\}',uncode,s)
        if re.search('[\ud800-\udfff]',s):
            s=s.encode('utf-16-le','surrogatepass').decode('utf-16-le','surrogatepass')
        if han.search(s):raise AssertionError((str(name),han.search(s).start()))
    count=0
    for x in sorted(folder.rglob('*')):
        if not x.is_file() or '__pycache__' in x.parts or x.suffix in {'.nbi','.nbc','.pyc','.so'}:continue
        rel=x.relative_to(folder).as_posix()
        assert rel.isascii() and '..' not in rel.split('/')
        count+=1
        if x.suffix=='.gz':
            with gzip.open(x,'rt',encoding='utf8')as fp:
                for line in fp:verify(rel,line)
        elif x.suffix=='.npz':
            with np.load(x,allow_pickle=False) as a:
                for k,v in a.items():
                    verify(rel,k)
                    if v.dtype.kind in 'US':verify(rel,' '.join(v.flatten().astype(str)))
                    else:assert v.dtype.kind in 'buifc'
        elif x.suffix=='.sqlite3':
            db=sqlite3.connect('file:'+x.resolve().as_posix()+'?mode=ro',uri=True)
            assert db.execute('pragma integrity_check').fetchone()==('ok',)
            for line in db.iterdump():verify(rel,line)
            for table, in db.execute("select name from sqlite_master where type='table'"):
                for row in db.execute('select * from "'+table.replace('"','""')+'"'):
                    for cell in row:assert not isinstance(cell,bytes),'Review binary data in '+table
            db.close()
        elif x.suffix=='.xlsx':
            with zipfile.ZipFile(x) as z:
                assert z.testzip() is None
                for n in z.namelist():
                    assert n.endswith(('.xml','.rels')) and n.isascii()
                    verify(n,z.read(n).decode('utf-8'))
        elif x.suffix=='.pdf':
            with fitz.open(x) as doc:
                verify(rel,str(doc.metadata))
                for page in doc:
                    assert not page.get_images()
                    verify(rel,page.get_text())
        else:
            s=x.read_text('utf8')
            if x.suffix=='.py':compile(s,str(x),'exec')
            if x.suffix=='.json':json.loads(s)
            if x.suffix=='.md':
                for ref in re.findall(r'\]\(([^)]*)\)',s):
                    if not ref.startswith(('http','mailto','#')):
                        assert (x.parent/ref.split('#')[0]).exists(),(rel,ref)
            verify(rel,s)
    print('PASS |',count,'distribution files scanned for Han characters and non-ASCII paths',flush=True)
if __name__=='__main__':
    path=Path(sys.argv[1])
    if len(sys.argv)>2:workbook(path,[Path(p) for p in sys.argv[2:]])
    else:language(path)
