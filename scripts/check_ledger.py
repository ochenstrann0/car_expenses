"""Независимый пересчёт оборотов, версий и всех DE. Не требует приложения."""
from collections import defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import csv

assert __debug__
def money(v):
    return v.quantize(D('0.01'), rounding=ROUND_HALF_UP)

def parts(values):
    return [] if values=='-' else [None if x=='?' else D(x) for x in values.split(',')]

def totals(rubles,litres,estimates,budget=None):
    f,l=sum(rubles,D(0)),sum(litres,D(0))
    p=sum((i for i in estimates if i is not None),D(0))
    e=None if None in estimates else f+p
    return (f,p,e,l,None if budget is None else budget-f,
            None if budget is None or e is None else budget-e)

with Path('model/domain_examples.csv').open(encoding='utf-8-sig') as file:
    cases=list(csv.DictReader(file))
assert len(cases)==22 and {r['case'] for r in cases}=={f'K{i:02}' for i in range(1,14)}
for r in cases:
    result=totals(*[parts(r[k]) for k in ('rubles','litres','estimates')])
    expected=parts(r['expected'].replace(' ',','))+[D(r['expected_litres'])]
    assert result[:4]==tuple(expected),(r['id'],result,expected)

# Распределение по месяцу, категории и мере независимо от агрегатов DE.
log=[]
def post(key,month,category,rub,litres='0'):
    if any(entry[0]==key for entry in log):
        assert (key,month,category,D(rub),D(litres)) in log
        return
    assert category=='fuel' or not D(litres)
    log.append((key,month,category,D(rub),D(litres)))

def report(month,plan,limit=None):
    a=defaultdict(D)
    for _,m,c,r,l in log:
        if m==month:
            a[c]+=r
            a['L']+=l
    litres=a.pop('L')
    price=money(a['fuel']/litres) if litres else None
    return totals(a.values(),[litres],parts(plan),None if limit is None else D(limit))+(price,)

post('a',1,'fuel','2600','40')
post('b',1,'insurance','3400')
assert report(1,'3000,2000,2000',12000)==(6000,7000,13000,40,6000,-1000,65)
for _ in range(2):
    post('c1',1,'service','3500')
    post('c2',1,'materials','2700')
assert len(log)==4
base=list(log)
for p,expected in [('2000',(12200,2000,14200)),('5000,2000',(12200,7000,19200)),('2000',(12200,2000,14200))]:
    assert report(1,p)[:3]==expected
    print('F P E', *expected)
assert report(1,'2000',15000)[4:6]==(2800,800)
assert report(1,'2000',12000)[4:6]==(-200,-2200)
assert report(1,'2000',0)[4:6]==(-12200,-14200)
assert report(1,'2000')[4:6]==(None,None)
assert report(1,'2000,?',0)[2:6]==(None,40,-12200,None)
assert report(1,'2000,0')[2]==14200
post('d',1,'materials','300')
assert report(1,'2000')[2]==14500
log=base.copy()
post('e',1,'materials','-2700')
post('f',1,'parts','2700')
assert report(1,'2000')[0]==12200
log=base.copy()
for key,_,c,r,l in base[2:]:
    post(key+'-',1,c,-r)
assert report(1,'3000,2000,2000')[:3]==(6000,7000,13000)
for key,_,c,r,l in base[2:]:
    post(key+'+',2,c,r)
assert report(1,'2000')[2]==8000 and report(2,'-')[2]==6200
log=base[:1]
post('mix',1,'wash','400')
assert report(1,'-')[0::6]==(3000,65)
post('vol',1,'fuel','0','10')
assert report(1,'-')[-1]==52
post('cancel',1,'fuel','-2600','-50')
assert report(1,'-')[-1] is None
assert money(D('1.005'))==D('1.01')
print('OK 22 DE / K01-K13, corrections, periods, units, totals, budgets and rounding')
