"""Независимый пересчёт примеров G1.4 по D22. Никакого приложения или БД."""
from datetime import date, timedelta
from pathlib import Path
import re

source = (Path(__file__).resolve().parents[1] / "review/g1_4_checks.md").read_text(encoding="utf-8-sig")
assert re.findall(r"^\| (K\d\d) \|", source, re.M) == [f"K{i:02}" for i in range(1,14)]


def summary(moves, open_items, limit=12000):
    fact, fuel, liters = map(sum, zip(*moves))
    known = sum(x for x in open_items if x is not None)
    total = None if None in open_items else fact + known
    return (fact, known, total, None if limit is None else limit - fact,
            None if total is None or limit is None else total - limit,
            liters, fuel / liters if liters else None)


# K02–K04. Значения заданы в рублях и литрах. Кортеж движения
# содержит общий денежный вклад, его топливную часть и приобретённый объём.
gas = (2600, 2600, 40)
insurance = (3400, 0, 0)
service = (6200, 0, 0)
start = [gas, insurance]
paid = start + [service]
plan = [5000, 2000]
tires = [2000]
before = summary(start, plan)
after = summary(paid, tires)
assert before == (6000,7000,13000,6000,1000,40,65)
assert summary([(2900,2600,40)], [])[-1] == 65
assert after == (12200,2000,14200,-200,2200,40,65)
assert service[0] - plan[0] == 1200
# K05 и K06. При смене связи перечень движений тот же.
assert summary(paid, plan)[:3] == (12200,7000,19200)
assert summary(start, tires)[:3] == (6000,2000,8000)
assert summary(paid, plan) not in (before,after)
assert summary(start, tires) not in (before,after)
assert summary(paid + [(6500-6200,0,0)],tires)[:3] == (12500,2000,14500)
assert 6500-plan[0] == 1500
cancel = (-6200,0,0)
assert summary(paid + [cancel],plan) == before
# K07. Дополнительная заправка.
assert summary(paid,tires+[2600])[:3] == (12200,4600,16800)
second = paid+[(2700,2700,40)]
assert summary(second,tires) == (14900,2000,16900,-2900,4900,80,66.25)
assert summary(second,tires+[2600])[::5] == (14900,80)
# K08–K09. Снятие в январе и признание в феврале, отдельно правка объёма.
assert summary(paid+[cancel],tires)[:3] == (6000,2000,8000)
assert summary([service],[])[:3] == (6200,0,6200)
work = date(2026,1,20)
today = date(2026,2,2)
assert [work <= day <= today for day in (today, work-timedelta(days=1), today+timedelta(days=1))] == [True,False,False]
corrected = start+[(0,0,10)]
assert summary(corrected,[]) == (6000,0,6000,6000,-6000,50,52)
assert summary(corrected+[(-2600,-2600,-50)],[])[::5] == (3400,0)
assert summary(corrected+[(-2600,-2600,-50)],[])[-1] is None
# K10. Статус письма не участвует в расчёте. Перенос меняет плановые периоды.
assert work-timedelta(days=3) == date(2026,1,17)
assert summary(start,tires)[1] == 2000 and summary([(0,0,0)],[5000])[1] == 5000
assert sum(plan) == 7000
# K12. Неизвестная позиция отличается от известного нуля.
assert summary(paid,tires,None)[3:5] == (None,None)
assert summary(paid,tires,0)[3:5] == (-12200,14200)
assert summary(paid,tires+[None])[1:5] == (2000,None,-200,None)
assert summary(paid,tires+[0]) == after
# K13 и K04. Для аналитического сравнения складываем по одному вкладу на основание.
for events, expected, count in [
    ([("a",gas),("b",insurance)]*2, before, 2),
    ([("a",gas),("b",insurance),("c",service),("c",service)],after,3),
    ([("a",gas),("b",insurance),("d",gas)], (8600,7000,15600,3400,3600,80,65),3)
]:
    unique = dict(events)
    assert len(unique) == count
    assert summary(list(unique.values()), tires if expected == after else plan) == expected
print("K02-K10/K12-K13 arithmetic OK", before, after, "K01/K11: manual review")
