"""Векторные оригиналы для разделов 12, 13 и 17. Запуск из корня."""
from pathlib import Path
from html import escape
import json
import subprocess
from PIL import ImageFont
from functools import lru_cache

INK='#14324B'
T='#086859'
A='#9E4427'
M='#425E72'
L='#C8D6DF'
out=[]

@lru_cache(None)
def font(z,b):
    return ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf',z)

def start(title):
    out.clear()
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="990" viewBox="0 0 1600 990"><title>{title}</title><defs><marker id="arrow" markerWidth="16" markerHeight="16" refX="15" refY="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 1L15 8L0 15Z" fill="{INK}"/></marker><marker id="hollow" markerWidth="22" markerHeight="22" refX="21" refY="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M1 2L21 11L1 20Z" stroke="{INK}" fill="white" stroke-width="2"/></marker></defs>')
    box(0,0,1600,990,'white','none',0)

def box(x,y,w,h,fill='white',border=L,r=12):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{border}" stroke-width="2"/>')

def label(x,y,s,z=25,b=False,c=INK,w=1470,a='start'):
    while font(z,b).getlength(s)>w and z>19:z-=1
    assert font(z,b).getlength(s)<=w+1,(s,z,w)
    out.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{z}" font-weight="{700 if b else 400}" text-anchor="{a}" fill="{c}">{escape(s)}</text>')

def mid(x,y,s,z=25,b=False,c=INK,w=1480):label(x,y,s,z,b,c,w,'middle')
def link(x,y,u,v,kind='arrow'):
    dash='stroke-dasharray="11 7"' if kind=='hollow' else ''
    out.append(f'<path d="M{x} {y}L{u} {v}" stroke="{INK}" stroke-width="3" {dash} marker-end="url(#{kind})"/>')

def save(name):
    f=Path('diagrams/svg',name+'.svg')
    f.write_text('\n'.join(out+['</svg>'])+'\n',encoding='utf8')
    jobs.append(name)

jobs=[]
def ledger():
    start('Открытая модель учёта')
    label(35,55,'Два счёта в разных единицах',38,True)
    label(35,98,'Направление к счёту увеличивает признанный итог. Обратная стрелка снимает вклад.',25,False,M)
    for y,unit,account,analytics,inc,dec,example in [
        (158,'Рубли','Оплаченные затраты','(автомобиль, категория)','Регистрация оплаты или увеличение суммы','Снижение суммы или аннулирование','ТО   +3 500 ₽ за работу   /   +2 700 ₽ за материалы'),
        (502,'Литры','Приобретённое топливо','(автомобиль, топливо)','Покупка или увеличение объёма','Уменьшение объёма или аннулирование','Заправка   +40 л      Исправление до 50 л   +10 л')]:
        box(26,y-25,1548,312,'#F5F8FB','none',20)
        label(58,y+24,unit,32,True,T)
        for radius,fill in [(33,'white'),(23,INK)]:
            out.append(f'<circle cx="181" cy="{y+133}" r="{radius}" fill="{fill}" stroke="{INK}" stroke-width="3"/>')
        mid(181,y+212,'Внешний мир',24,True)
        box(954,y+52,575,162,'#E6F3F0',T,81)
        mid(1241,y+125,account,32,True,T)
        mid(1241,y+165,analytics,25)
        mid(580,y+69,inc,26,True,INK,690)
        link(202,y+108,958,y+108)
        link(958,y+159,203,y+159)
        mid(580,y+205,dec,26,True,A,690)
        mid(1020,y+262,example,24,False,M)
    label(40,869,'Перенос между разрезами',29,True)
    label(40,916,'Снять прежний вклад по старой категории и дате. Признать его в новом разрезе той же единицы.',25)
    label(40,959,'При смене месяца меняется дата учёта. У топливной строки переносятся и рубли, и литры.',24,False,M)
    save('12_ledger')

def roadmap():
    start('Внедрение и развитие')
    label(30,53,'Переход от разработки к эксплуатации',38,True)
    label(30,100,'Сроки заданы в неделях от начала проекта. Переход зависит от проверки результата.',25,False,M)
    groups=[
      ('01–08','Собрать MVP','Среда, доступ, учёт','и планирование','Сборка для стенда','Функции F01–F14','Стенд MVP','Тестовые данные'),
      ('09–11','Подтвердить готовность','Интеграция, защита,','возврат из копии','Кандидат в пилот','Протокол допуска','Проверенный стенд','Пилот разрешён'),
      ('12–14','Провести пилот','Обучение, замеры,','разбор замечаний','Пилотная версия','Отчёт и замечания','Ограниченный доступ','Пилотная группа'),
      ('15–17','Ввести в работу','Правки, повторная','приёмка и выпуск','Релиз 1.0','Порядок поддержки','Штатная работа','Версия 1.0'),
      ('После 17-й','Оценить развитие','Выбор по спросу','из V01–V04','Пакет расширения','После согласования','Целевая версия','При новом допуске')]
    for j,(weeks,wp,l1,l2,d1,d2,p1,p2) in enumerate(groups):
        x=24+j*317
        for y,h,tag,lbl,details in [(155,226,'Work Package',wp,[l1,l2]),(469,129,'Deliverable',d1,[d2]),(690,129,'Plateau',p1,[p2])]:
            box(x,y,284,h,'#FFE5E6','#984552',18 if y==155 else 0)
            mid(x+142,y+33,'«'+tag+'»',22,False,'#7B3442')
            mid(x+142,y+77,lbl,25,True,INK,264)
            for i,t in enumerate(details):mid(x+142,y+113+35*i,t,23,False,INK,265)
            if y==155:mid(x+142,y+198,weeks,26,True,'#7B3442')
        if j<4:link(x+284,265,x+317,265)
        link(x+142,381,x+142,469,'hollow')
        link(x+142,598,x+142,690,'hollow')
    link(32,885,133,885)
    label(154,893,'Triggering — завершение пакета запускает следующий',23)
    link(828,885,929,885,'hollow')
    label(950,893,'Realization — реализация результата или состояния',23,False,INK,618)
    label(31,950,'Последний пакет условный. Решение о запуске принимает владелец продукта после оценки пилота.',25,False,M)
    save('17_roadmap')
def bar(x,y,s,w,selected=False):
    box(x,y,w,60,T if selected else '#F4F7FA',T if selected else L,10)
    mid(x+w/2,y+39,s,24,True,'white' if selected else INK,w-18)

def element(x,y,w,text):
    k=text[0]
    v=text[1:].split('|')
    if k in '!@':
        width=(w-10*(len(v)-1))/len(v)
        for i,col in enumerate(v):bar(x+i*(width+10),y,col,width,i==0)
    elif k in '#+':
        box(x,y,w,62,'#E1F3EE' if k=='+' else '#F2F6F9','none',8)
        label(x+16,y+41,v[0],26,k=='+',INK,w*.65-20)
        label(x+w-16,y+41,v[1],28,True,T if k=='+' else INK,w*.35-14,'end')
    elif k=='%':
        box(x,y+17,w,26,'#E4EBF0','none',0)
        box(x,y+17,w*float(v[0]),26,T,'none',0)
        box(x+w*float(v[0]),y+17,w*float(v[1]),26,'#80CEBC','none',0)
    elif k in '~-:':
        box(x,y,w,62,'#FFF0E8' if k=='-' else '#EFF5FA','none',9)
        label(x+14,y+40,v[0],23,k=='-',A if k=='-' else M,w-28)
    else:
        title,value=text.split('=')
        label(x,y+39,title,23,True,M,w*.42-7)
        box(x+w*.42,y,w*.58,59,'white','#8AA1B1',7)
        label(x+w*.42+13,y+39,value,24,False,INK,w*.58-22)

def screen(pair,n):
    title,route,a,b,note=pair
    start(title)
    label(32,56,title,38,True)
    label(1568,55,route,25,True,T,360,'end')
    for x,rows in [(32,a),(818,b)]:
        name,code,*items=rows
        box(x,104,750,767,'#FFFFFF',L,19)
        box(x,105,750,77,INK,INK,12)
        top={'01':'Личный кабинет','02':'Подтверждение','03':'Профиль автовладельца','12':'Администратор'}.get(code,'Автомобиль А      /      Январь')
        label(x+25,156,top,26,True,'white')
        label(x+720,155,code,24,True,'#B5E5D9',90,'end')
        label(x+28,244,name,34,True,INK,690)
        for i,line in enumerate(items):element(x+28,280+i*83,694,line)
    label(35,944,note,25,False,M,1530)
    save('13_screen_'+str(n))

def phones():
    start("Мобильная версия")
    label(35,55,'Три действия со смартфона',38,True)
    data=[
     ['Сводка','Оплачено','12 200 ₽','План','2 000 ₽','Прогноз','14 200 ₽','После оплат 2 800 ₽','Ожидается 800 ₽','Открыть журнал'],
     ['Заправка','Дата','04.01','Топливо','2 600 ₽','Объём','40,000 л','Цена 65 ₽/л','Чек на 2 600 ₽','Записать расход'],
     ['Завершение','ТО','20.01','Оплата','21.01','Сумма','6 200 ₽','Из журнала расходов','Без новой оплаты','Связать и завершить']]
    for j,(title,*v) in enumerate(data):
        x=52+515*j
        box(x,99,460,841,INK,INK,40)
        box(x+12,115,436,808,'white','none',32)
        label(x+37,177,'Автомобиль А     /     Январь',25,False,T)
        label(x+37,247,title,37,True)
        for i in range(3):
            y=282+i*124
            label(x+38,y+24,v[2*i],23,True,M)
            box(x+36,y+41,385,65,'#F1F6F9',L,10)
            label(x+54,y+85,v[2*i+1],31,True)
        label(x+38,709,v[6],26,False,M)
        label(x+38,752,v[7],27,True,T)
        bar(x+35,807,v[8],390,True)
    save('13_mobile')

ledger()
roadmap()
for n,pair in enumerate(json.loads(Path('diagrams/src/13_screens.json').read_text(encoding='utf8')),1):
    screen(pair,n)
phones()
subprocess.run(['node','scripts/raster_fss.cjs',*jobs],check=True)
