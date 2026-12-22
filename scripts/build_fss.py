"""Build Word originals, export those same originals via LibreOffice."""
from pathlib import Path
import os, re, sys, shutil, subprocess
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
TMP=Path("deliverables/fss_build").resolve()
for f in [TMP, TMP/'pdf',Path("editable"),Path("release"),Path("review_package"),Path("submission")]:
    f.mkdir(exist_ok=True,parents=True)
files={int(p.name[:2]):p for p in sorted(Path('docs/sections').glob('[0-9][0-9]_*.md'))}
names=dict(zip([*range(1,14),15,16,17],"Назначение_и_цели Функции Концепции Границы_MVP Развитие Сценарии Дерево_качества Структура_системы Развертывание Сущности Состояния Учет Интерфейс Технологии Команда Внедрение".split()))
assert files.keys()==names.keys()
titles={n:f"{n:02}_{name}" for n,name in names.items()}
full='FSS_Auto_Expenses'
guides=['PROJECT_OVERVIEW','DEFENSE_GUIDE','QUESTIONS_AND_ANSWERS']
def txt(p):return Path(p).read_text(encoding="utf-8-sig")
def xml(parent,tag,**attrs):
    o=OxmlElement('w:'+tag)
    for k,v in attrs.items():o.set(qn('w:'+k),str(v))
    parent.append(o)
    return o

def field(p,instr,step='begin'):
    xml(p.add_run()._r,'fldChar',fldCharType=step)
    if step=='begin':
        node=xml(p.add_run()._r,'instrText')
        node.set(qn('xml:space'),'preserve')
        node.text=' '+instr+' '
        field(p,None,'separate')

def orient(s,wide):
    s.orientation=WD_ORIENT.LANDSCAPE if wide else WD_ORIENT.PORTRAIT
    s.page_width,s.page_height=(Mm(297),Mm(210)) if wide else (Mm(210),Mm(297))
    s.left_margin=s.right_margin=Mm(14 if wide else 19)
    s.top_margin=s.bottom_margin=Mm(15 if wide else 18)
    s.header_distance=s.footer_distance=Mm(7 if wide else 8)

def change(d,wide):
    s=d.add_section(WD_SECTION.NEW_PAGE)
    p=d.paragraphs[-1]
    p.paragraph_format.line_spacing=Pt(1)
    p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(0)
    orient(s,wide)

def doc(title):
    d=Document()
    cp=d.core_properties
    cp.title=title
    cp.author=cp.last_modified_by="МАИ"
    cp.comments=''
    cp.subject="Архитектура в ИТ"
    s=d.sections[0]
    orient(s,False)
    for name,size,bold,col,before,after in [
        ('Normal',12,False,'192B3B',0,6),('Heading 1',19,True,'123650',0,12),
        ('Heading 2',15,True,'155F61',9,5),('Heading 3',13,True,'14324B',7,4),
        ('FSS header',9,False,'466477',0,0),('FSS title',30,True,'123650',0,14),
        ('FSS figure',12,True,'14324B',0,4),('FSS table',11,True,'14324B',4,5),
        ('FSS cell',10.7,False,'172F44',2.5,2.5),('FSS toc',13,False,'14324B',0,9),
        ('FSS intro',15,False,'245559',6,10),('FSS note',10.5,False,'3F5668',4,3)]:
        st=d.styles[name] if name in d.styles else d.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
        f=st.font
        f.name='Times New Roman'
        f.size=Pt(size)
        f.bold=bold
        f.color.rgb=RGBColor.from_string(col)
        rp=st.element.get_or_add_rPr()
        rf=rp.find(qn('w:rFonts'))
        for a in list(rf.attrib):
            if 'theme' in a.lower():del rf.attrib[a]
        xml(rp,'lang',val='ru-RU')
        pf=st.paragraph_format
        pf.space_before=Pt(before)
        pf.space_after=Pt(after)
        pf.line_spacing=1.0 if name in ['FSS cell','FSS figure'] else 1.08
        pf.widow_control=True
        pf.keep_with_next=name.startswith("Heading") or name=='FSS table'
    for b in [s.header,s.footer]:
        p=b.paragraphs[0]
        p.style='FSS header'
        p.alignment=Align.CENTER
        if b==s.header:p.add_run('МАИ     /     Архитектура в ИТ                                      Учёт расходов на личный автомобиль')
        else:
            field(p,'PAGE')
            p.add_run('1')
            field(p,None,'end')
    return d

def front(d,pages):
    p=d.add_paragraph('МОСКОВСКИЙ АВИАЦИОННЫЙ ИНСТИТУТ','FSS intro')
    p.paragraph_format.space_before=Mm(12)
    p=d.add_paragraph('First System Sketch','FSS intro')
    p.paragraph_format.space_before=Mm(52)
    d.add_paragraph('Система учёта расходов\nна личный автомобиль','FSS title')
    d.add_paragraph('Архитектура информационной системы','FSS intro')
    d.add_paragraph('Зачётная работа по дисциплине «Архитектура в ИТ»')
    p=d.add_paragraph('Москва, 2026','FSS intro')
    p.paragraph_format.space_before=Mm(55)
    p=d.add_paragraph('Содержание','FSS title')
    p.paragraph_format.page_break_before=True
    for i,(n,path) in enumerate(files.items()):
        p=d.add_paragraph(style='FSS toc')
        p.paragraph_format.tab_stops.add_tab_stop(Mm(168),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
        if i==0:field(p,'TOC \\o "1-1" \\h \\z \\u')
        p.add_run(txt(path).splitlines()[0][2:]+'\t'+str(pages[n]))
    field(p,None,'end')

def clean(s):
    s=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',s)
    s=s.replace('\u202f',' ').replace(chr(96),'').replace(' · ',' — ')
    s=re.sub(r'(?<=\d) (?=\d{3}\b|₽|л\b|мин\b|ч\b|с\b)','\u00a0',s)
    return s.strip()

def rich(p,s):
    for i,chunk in enumerate(clean(s).split('**')):
        if chunk:
            r=p.add_run(chunk)
            if i%2:r.bold=True

table_spec={
 3:[('Понятия предметной области',[27,73]),('Участники, документы и события',[29,71]),('Доступные операции',[22,37,41])],
 4:[('Отложенные возможности',[38,62])],
 7:[('Механизмы и контроль качества',[20,29,26,25]),('Приоритеты и компромиссы',[18,28,28,26])],
 9:[('Порядок наблюдения',[23,39,38])],
 11:[('Условия изменения связанных объектов',[19,40,41])],
 12:[('Задачи учёта',[24,38,38]),('Обозначения и правила расчёта',[22,34,44]),('Обороты и сводка за январь, ₽',[28,29,13,13,17]),('Независимые пробы',[25,34,41])],
 13:[('Маршруты и проверки',[22,38,40])],
 15:[('Средства разработки',[26,37,37]),('Средства эксплуатации',[26,38,36])],
 16:[('Распределение работы',[25,40,35]),('Контроль исполнения',[33,28,39])],
 17:[('Этапы первой версии',[18,28,28,26]),('Проверки пилота',[26,74])]}
def table(d,lines,n,k,sub=''):
    name,widths=table_spec[n][k-1] if n in table_spec else (sub or 'Обзор решений',[26,37,37])
    val=[s.strip('|').split('|') for s in lines if not re.fullmatch(r'[-|: ]+',s)]
    d.add_paragraph(('Таблица '+str(n)+'.'+str(k)+'. ' if n else '')+name,'FSS table')
    t=d.add_table(rows=0,cols=len(widths))
    t.autofit=False
    for c,w in zip(t.columns,widths):c.width=Mm(171*w/100)
    borders=xml(t._tbl.tblPr,'tblBorders')
    for s in ['left','right','top','bottom','insideH','insideV']:xml(borders,s,val='single',sz='4',color='C7D5DB')
    pad=xml(t._tbl.tblPr,'tblCellMar')
    for s,w in [('left',80),('right',80),('top',20),('bottom',20)]:xml(pad,s,w=w,type='dxa')
    for j,row in enumerate(val):
        assert len(row)==len(widths),(row,widths)
        r=t.add_row()
        tr=r._tr.get_or_add_trPr()
        xml(tr,'cantSplit')
        if not j:xml(tr,'tblHeader')
        for i,(c,v,w) in enumerate(zip(r.cells,row,widths)):
            c.width=Mm(171*w/100)
            xml(c._tc.get_or_add_tcPr(),'shd',fill='1D465F' if not j else 'EFF5F6' if j%2 else 'FFFFFF')
            p=c.paragraphs[0]
            p.style='FSS cell'
            if not j:p.paragraph_format.keep_with_next=True
            if len(widths)==5 and i>=2:p.alignment=Align.RIGHT
            run=p.add_run(clean(v).replace('**',''))
            run.bold=not i or not j
            if not j:run.font.color.rgb=RGBColor.from_string('FFFFFF')
            if n==7:run.font.size=Pt(10.3)

breaks={3:['Участники'],4:['За пределами'],6:['S02','S03','S04','S05','S06'],7:['Приоритеты'],8:['Внутреннее устройство','Расходы и учёт'],9:['Эксплуатация','Выбор способа'],10:['История и движения'],11:['11.3','11.5'],12:['Правила расчёта','Контрольная история','Проверка исправлений'],13:['Поведение форм'],15:['Сохранение и допуск'],16:['От изменения'],17:['Как читать','Остановка']}
def section(d,n,s,new=False):
    lines=[x.strip() for x in s.splitlines() if x.strip()]
    idx=0
    figures=[]
    k=0
    sub=''
    if new:
        if d.sections[-1].orientation==WD_ORIENT.LANDSCAPE:change(d,False)
        else:new='break'
    while idx<len(lines):
        line=lines[idx];idx+=1
        forced=line.startswith('@@')
        if forced:line=line[2:]
        if line.startswith('!['):
            cap,stem=re.search(r'!\[(.*?)\]\(.*/([^/]+)\.svg\)',line).groups()
            if idx<len(lines) and lines[idx].startswith('*Рисунок'):
                cap=lines[idx].strip('*')
                idx+=1
            if not cap.startswith('Рисунок'):cap=f'Рисунок {n}.{len(figures)+1}. '+cap
            figures.append((stem,cap))
        elif line.startswith('|'):
            chunk=[line]
            while idx<len(lines) and lines[idx].startswith('|'):
                chunk.append(lines[idx]);idx+=1
            k+=1
            table(d,chunk,n,k,sub)
        elif line.startswith('#'):
            depth=line.split(' ')[0].count('#')
            sub=clean(line.lstrip('# '))
            p=d.add_heading(sub,depth)
            if forced or (depth==1 and new=='break') or any(sub.startswith(x) for x in breaks.get(n,[])):
                p.paragraph_format.page_break_before=True
        elif line=='---':
            lines[idx]='@@'+lines[idx]
        else:
            p=d.add_paragraph()
            if forced:p.paragraph_format.page_break_before=True
            if len(d.paragraphs)>1 and p._p.getprevious().tag==qn('w:tbl'):p.paragraph_format.space_before=Pt(7)
            if line.startswith('- '):
                p.style='List Bullet'
                line=line[2:]
            if re.match(r'\d+\. ',line):
                nr,line=line.split('. ',1)
                p.paragraph_format.left_indent=Mm(13 if n==2 else 8)
                p.paragraph_format.first_line_indent=Mm(-13 if n==2 else -8)
                p.paragraph_format.tab_stops.add_tab_stop(Mm(13 if n==2 else 8))
                run=p.add_run((f'F{int(nr):02}' if n==2 else nr+'.')+'\t')
                run.bold=True
                run.font.color.rgb=RGBColor.from_string('12635C')
                if n==2:p.paragraph_format.space_after=Pt(10)
            rich(p,line)
    if figures:
        change(d,True)
        for j,(stem,cap) in enumerate(figures):
            path=Path('diagrams/png',stem+'.png')
            with Image.open(path) as im:ratio=im.width/im.height
            p=d.add_paragraph()
            if j:p.paragraph_format.page_break_before=True
            p.alignment=Align.CENTER
            p.paragraph_format.keep_with_next=True
            p.paragraph_format.space_after=Pt(5)
            p.paragraph_format.line_spacing=1
            height=min(158 if len(cap)>112 else 163,267/ratio)
            p.add_run().add_picture(str(path),width=Mm(height*ratio),height=Mm(height))
            p=d.add_paragraph(cap,'FSS figure')
            p.alignment=Align.CENTER

def build(parts):
    for n in files:
        if str(n) in parts or 'modules' in parts:
            d=doc(names[n].replace('_',' '))
            section(d,n,txt(files[n]))
            d.save('editable/'+titles[n]+'.docx')
    for guide in guides[1:]:
        if guide in parts:
            d=doc(guide)
            section(d,0,txt('docs/defense/'+guide+'.md'))
            d.save('editable/'+guide+'.docx')
    if 'book' in parts or 'overview' in parts:
        from pypdf import PdfReader
        offset=3
        pages={}
        for n in names:
            pages[n]=offset
            offset+=len(PdfReader('submission/'+titles[n]+'.pdf').pages)
        for kind in ['book','overview']:
            if kind not in parts:continue
            d=doc('Система учёта расходов на личный автомобиль')
            if kind=='book':front(d,pages)
            else:section(d,0,txt('docs/defense/PROJECT_OVERVIEW.md'))
            for n,p in files.items():section(d,n,txt(p),True)
            d.save('editable/'+(full if kind=='book' else guides[0])+'.docx')

def export(parts):
    soffice=os.environ.get('SOFFICE','soffice')
    todo=[t for n,t in titles.items() if 'modules' in parts or str(n) in parts]
    todo+=[t for t in guides[1:] if t in parts]
    if 'book' in parts:todo.append(full)
    if 'overview' in parts:todo.append(guides[0])
    args=[soffice,'-env:UserInstallation='+(TMP/'profile').as_uri(),'--headless','--convert-to',
          'pdf:writer_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"},"ReduceImageResolution":{"type":"boolean","value":"false"},"ExportBookmarks":{"type":"boolean","value":"true"}}','--outdir',str(TMP/'pdf')]
    for t in todo:(TMP/'pdf'/(t+'.pdf')).unlink(missing_ok=True)
    subprocess.run(args+[str(Path('editable',t+'.docx').resolve()) for t in todo],check=True,timeout=420)
    for t in todo:
        dest='submission' if t in titles.values() else 'release' if t==full else 'review_package'
        shutil.copyfile(TMP/'pdf'/(t+'.pdf'),Path(dest,t+'.pdf'))

if __name__=='__main__':
    args=sys.argv[1:]
    for parts in ([args] if args else [['modules'],['book','overview',*guides[1:]]]):
        if 'export-only' not in parts:build(parts)
        if 'generate-only' not in parts:export(parts)
