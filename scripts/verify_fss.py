"""Verify the publication set and package only allowlisted files."""
from build_fss import *
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256
import csv, xml.etree.ElementTree as ET
import pdfplumber
from pypdf import PdfReader

def rows(n):
    return list(csv.DictReader(txt('model/'+n+'.csv').splitlines()))

def trace():
    m=rows('fss_traceability')
    assert len(m)==len({r['step'] for r in m})==72
    for extra,key,pairs in [
      ('state_traceability','step',['states','transitions','quality']),
      ('domain_traceability','step',['classes','functions','relations','constraints','operations']),
      ('bbv1_scenario_trace','step_id',[]),('bbv2_scenario_trace','id',['lead','components'])]:
        idx={r[key]:r for r in rows(extra)}
        for r in m:
            x=idx[r['step']]
            assert all(x[a]==r[a] for a in pairs)
            if extra.startswith('bbv1'):assert x['flow_ids']==r['flows']
    for k,num in dict(functions=14,quality=13,blocks=6,components=17,operations=37,classes=16,relations=18,constraints=15,screen_route=12).items():
        assert len(set(' '.join(r[k] for r in m).split())-{'—','-'})==num,k
    flows={x.split('.')[0] for r in m for x in r['flows'].split()}
    assert flows=={f'{k}{i+1:02}' for k,n in [('I',24),('X',12)] for i in range(n)}
    for k,reg in [('attributes','domain_attributes'),('constraints','domain_constraints'),('relations','domain_relations'),('components','bbv2_components')]:
        assert {x for r in rows('indicator_sources') for x in r[k].split()}<={x['id'] for x in rows(reg)}
    print('Trace OK',len(m),len(flows),len(rows('indicator_sources')),flush=True)

def figures(n):
    return re.findall(r'!\[.*?\]\(.*/([^/]+)\.svg\)',txt(files[n]))

def check(name,p,figs,tables):
    doc=Path('editable',name+'.docx')
    d=Document(doc)
    assert len(d.inline_shapes)==len(figs) and len(d.tables)==tables,(name,len(d.tables),tables)
    assert len(d.paragraphs)>2
    with ZipFile(doc) as z:
        assert z.testzip() is None
        assert all(b'TargetMode="External"' not in z.read(x) for x in z.namelist() if x.endswith('.rels'))
        assert b'PAGE' in z.read('word/footer1.xml')
        if name==full:assert b'TOC ' in z.read('word/document.xml')
        assert {sha256(z.read(x)).digest() for x in z.namelist() if x.startswith('word/media/')}=={sha256(Path('diagrams/png',f+'.png').read_bytes()).digest() for f in figs}
    reader=PdfReader(p)
    assert not reader.is_encrypted
    result=[]
    with pdfplumber.open(p) as pdf:
        assert len(pdf.pages)==len(reader.pages)>0
        for i,page in enumerate(pdf.pages):
            w,h=page.width,page.height
            assert abs(min(w,h)-595)<2 and abs(max(w,h)-842)<2
            assert bool(page.images)==(w>h),(name,i)
            assert all(3<c['x0']<=c['x1']<w-3 and 3<c['top']<=c['bottom']<h-3 for c in page.chars+page.images),(name,i)
            t=reader.pages[i].extract_text().splitlines()
            assert 'МАИ' in t[0] and t[1].strip()==str(i+1),(name,i,t[:2])
            body=re.sub(r'\s','',''.join(t[2:]))
            assert re.search('[а-я]{3}',body) and not re.search(r'�|□|TODO|Loremipsum|ACCEPTED|REVIEW|DRAFT|\.csv|\.md\b|[A-Z]:\\',body),(name,i)
            result.append((body,[(im['srcsize'],round(im['width'],1),round(im['height'],1)) for im in page.images]))
            page.close()
    assert sum(len(im) for _,im in result)==len(figs)
    print(name,len(result),len(figs),tables,flush=True)
    return result

def package(name,paths,flat=False):
    target=Path('release','FSS_'+name+'.zip')
    entries={p.name if flat else p.as_posix():p for p in paths}
    assert len(entries)==len(paths)
    with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for key,p in sorted(entries.items()):z.write(p,key)
    with ZipFile(target) as z:
        assert z.testzip() is None and set(z.namelist())==entries.keys()
        for key,p in entries.items():assert z.read(key)==p.read_bytes()
    print(target,len(paths),target.stat().st_size)

def verify():
    trace()
    checklist=['# Проверка файлов для личного кабинета','','Загрузить вручную по одному PDF в одноимённую актуальную карточку. Проверить предпросмотр после выбора файла. Серверный лимит неизвестен. Архивы, DOCX и материалы защиты остаются у владельца. Карточка 14 пропущена по заданию.','','| № | Раздел | Файл | Страниц | Байт | Иллюстрации | Проверка | При загрузке |','|---|---|---|---:|---:|---|---|---|']
    mods=[Path('submission',n+'.pdf') for n in titles.values()]
    docs=[Path('editable',n+'.docx') for n in [*titles.values(),full,*guides]]
    assert set(Path('submission').iterdir())==set(mods) and set(Path('editable').iterdir())==set(docs)
    pics=[];allpages=[];toc=[];tables=0;diagrams=[]
    for (n,title),p in zip(titles.items(),mods):
        f=figures(n)
        for stem in f:
            png=Path('diagrams/png',stem+'.png')
            svg=Path('diagrams/svg',stem+'.svg')
            assert ET.parse(svg).getroot().tag.endswith('svg')
            with Image.open(png) as im:
                assert im.width>=1300
                im.verify()
            diagrams.extend([png,svg])
        count=len(table_spec.get(n,[]))
        pages=check(title,p,f,count)
        header=txt(files[n]).splitlines()[0][2:]
        assert pages[0][0].startswith(re.sub(r'\s','',header))
        toc.append(re.sub(r'\s','',header)+r'\.+'+str(3+len(allpages)))
        allpages+=pages;pics+=f;tables+=count
        labels='Рис. '+str(n)+'.1'+('–'+str(n)+'.'+str(len(f)) if len(f)>1 else '') if f else 'Не требуются'
        for typ,num in [('Рисунок',len(f)),('Таблица',count)]:
            for j in range(1,num+1):assert any(f'{typ}{n}.{j}.' in t for t,_ in pages),(n,typ,j)
        checklist.append(f'| {n:02} | {header.split(". ",1)[1]} | [{p.name}](../{p.as_posix()}) | {len(pages)} | {p.stat().st_size} | {labels} | Пройдено | '+('Проверить альбомные листы' if f else 'Сверить номер и начало')+' |')
    assert len(set(pics))==len(pics)==26
    book=check(full,Path('release',full+'.pdf'),pics,tables)
    assert all(re.search(s,book[1][0]) for s in toc),(toc,book[1][0])
    assert book[2:]==allpages and '₽' in ''.join(t for t,_ in book)
    total=len(book)+len(allpages)
    for i,name in enumerate(guides):
        pages=check(name,Path('review_package',name+'.pdf'),[] if i else pics,0 if i else tables+4)
        if i==0:assert pages[-len(allpages):]==allpages
        total+=len(pages)
    print('OK',total,'pages',tables,'tables',len(pics),'figures')
    Path('review_package/SUBMISSION_CHECKLIST.md').write_bytes(('\n'.join(checklist)+f'\n\nИтого {len(mods)} модулей, {len(allpages)} страниц. После титула и содержания общего PDF совпадают текст и геометрия иллюстраций всех модулей. Нумерация страниц сквозная.\n').encode())
    package('Modules',mods,True)
    package('Editable_DOCX',docs,True)
    package('Diagrams',diagrams)
    sources=[Path('BUILD_FSS.md'),*files.values(),*Path('docs/defense').glob('*.md'),*Path('model').glob('*.csv'),*Path('diagrams/src').glob('*.json'),*diagrams,*Path('scripts').glob('*.cjs')]
    sources.extend(Path('scripts',f+'.py') for f in ['render_fss','build_fss','render_pages','verify_fss','check_ledger'])
    package('Sources',sources)

if __name__=='__main__':verify()
