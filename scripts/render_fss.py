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

ledger()
roadmap()
subprocess.run(['node','scripts/raster_fss.cjs',*jobs],check=True)
