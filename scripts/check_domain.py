"""Аудит концептуальной модели. Python 3.10+, стандартная библиотека."""
import csv
import json
import re
import struct
from decimal import Decimal
from itertools import combinations, pairwise
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if not __debug__:
    raise RuntimeError("Run without -O")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def table(name):
    with (ROOT / ("model/" + name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows and all(None not in r and all(r.values()) for r in rows), name
    indexed = {next(iter(r.values())): r for r in rows}
    assert len(indexed) == len(rows), name
    return indexed


def words(r, key):
    return set(r[key].split()) - {"—"}


def union(rows, key):
    return set().union(*(words(r, key) for r in rows.values()))


C, A, R, D, X, T, O, E = [table("domain_"+name) for name in (
    "classes", "attributes", "relations", "constraints", "candidates",
    "traceability", "operations", "examples")]
assert len(set(C) | set(A) | set(R) | set(D) | set(X) | set(E)) == sum(map(len, [C,A,R,D,X,E]))
assert len({r["name"] for r in C.values()}) == len(C) == 16
assert len({(a["classifier"], a["name"]) for a in A.values()}) == len(A) == 72
assert set(C) == union(A,"classifier") and union(C,"terms") == table("glossary").keys()
assert union(C,"basis") <= table("functions").keys()
assert union(C,"owner") | union(X,"owner") <= table("bbv2_components").keys()
assert len(D) == 15 and len(X) == 27
for a in A.values():
    assert a["multiplicity"] in ("1", "0..1","1..*","0..*")
    assert a["derived"] in ("да","нет")
assert A["DA072"]["classifier"] == "C07" and A["DA072"]["multiplicity"] == "1"
assert {k for k,a in A.items() if a["collection"]=="ordered nonunique"} == {"DA036","DA041"}
assert A["DA031"]["multiplicity"] == "0..1" and A["DA017"]["multiplicity"] == "1"
assert A["DA011"]["derived"] == A["DA027"]["derived"] == "да"
assert A["DA055"]["type"] == "Рубли" and A["DA056"]["type"] == "Литры"
assert all(f"| {d} |" in read("docs/decisions.md") for d in union(D, "decisions"))
audit = read("docs/g3_2_invariants.md")
expected = """1 2 A 1 0..*
2 3 A 1 0..*
2 6 A 1 0..*
2 16 A 1 0..*
3 4 C 1 1..*
4 5 A 0..* 1
6 7 C 1 1..*
7 5 A 0..* 1
6 8 A 1 0..*
8 3 A 0..* 1
8 9 C 1 1
3 10 C 1 1..*
10 11 C 1 0..*
11 5 A 0..* 1
12 11 G - -
13 11 G - -
6 14 C 1 0..1
14 15 C 1 0..*"""
assert len(R) == 18
for i, line in enumerate(expected.splitlines(),1):
    a,b,k,m,n = line.split()
    key = f"DR{i:02}"
    r = R[key]
    assert (r["source"],r["target"]) == ("C"+a.zfill(2),"C"+b.zfill(2))
    assert (r["relation"][0],r["source_end"],r["target_end"]) == (k,m,n)
    assert r["constraint"] in D and f"| {key} |" in audit
    if k == "G":
        assert C[r["target"]]["kind"] == "Абстрактный класс"
    if k == "C":
        assert m == "1"

steps, ops = table("bbv2_scenario_trace"), table("bbv2_interfaces")
assert steps.keys() == T.keys() and len(T) == 72
assert O.keys() == ops.keys() == union(T,"operations") and len(O) == 37
for k, r in O.items():
    op = ops[k]
    assert r["endpoints"] == op["consumer"]+" "+op["supplier"]
    assert r["purpose"] == op["purpose"] and r["quality"] == op["quality_ids"]
    assert words(r,"constraints") <= D.keys() and words(r,"classes") <= C.keys()
    assert all(A[x]["classifier"] in words(r,"classes") for x in words(r,"attributes"))
for k, r in T.items():
    s = steps[k]
    for field, source in [("functions","functions"),("scenario","scenario"),("operations","interfaces"),
                          ("mode","op33_mode"),("blocks","components"),("result","outcome")]:
        assert r[field] == s[source], (k,field)
    selected = {i:O[i] for i in words(r,"operations")}
    focus = selected[r['primary_operation']]
    assert r['primary_attribute'] in words(focus,'attributes')
    assert r['primary_constraint'] in words(focus,'constraints')
    assert r['primary_class'] == A[r['primary_attribute']]['classifier']
    assert r['primary_attribute'] in words(r, "attributes")
    assert r['primary_constraint'] in words(r, "constraints")
    assert words(r,"quality") == union(selected,"quality")
    assert words(r,"classes") <= union(selected,"classes")
    assert words(r,"attributes") <= union(selected,"attributes")
    assert all(A[x]["classifier"] in words(r,"classes") for x in words(r,"attributes")), k
    assert words(r,"relations") == {i for i,v in R.items()
            if {v["source"],v["target"]} <= words(r,"classes")}
    if r["mode"] == "смета":
        assert not words(r,"classes") & {"C08","C09","C10","C11"} and "OP33" in r["operations"]
for field, source in [("functions",table("functions")),("blocks",table("bbv2_components")),
                      ("quality",table("quality_requirements")),("classes",C),("attributes",A),
                      ("constraints",D),("relations",R)]:
    assert union(T,field) == source.keys(), (field,source.keys()-union(T,field))
assert len(union(T,"scenario")) == 7
print("OK 16 classes, 72 properties, 18 relations, 15 constraints, 27 candidates")
print("OK F14 T15 routes 7 steps 72 BBV2 17 OP37 Q13")

def numbers(values):
    return [Decimal(x) for x in values.split(",") if x not in ("-","?")]


assert len(E) == 22 and union(E,"case") == {f"K{i:02}" for i in range(1,14)}
for k, r in E.items():
    f = sum(numbers(r["rubles"]))
    plan = numbers(r["estimates"])
    p = sum(plan)
    assert all(x >= 0 for x in plan) and f >= 0 and words(r,"constraints") <= D.keys()
    result = f"{f} {p} " + ("?" if "?" in r["estimates"] else str(f+p))
    assert result == r["expected"] and sum(numbers(r["litres"])) == Decimal(r["expected_litres"]), k
    assert f"| {k} · {r['case']} · {r['example']} |" in read("docs/g3_2_examples.md")
assert E["DE06"]["expected"] == E["DE13"]["expected"] == "12200 2000 14200"
assert E["DE04"]["expected"] != E["DE05"]["expected"]

# Контрпримеры к подмене исторической кратности активной.
def valid(episodes):
    for event, payment, start, end in episodes:
        if start >= end:
            return False
    for (a,b,i,j),(c,d,k,l) in combinations(episodes,2):
        if (a == c or b == d) and max(i,k) < min(j,l):
            return False
    return True


first = ("t","p3",1,3)
assert valid([]) and valid([first,("t","p3",3,6)])
for bad in [("t","p3",2,4),("x","p3",2,4),("t","p4",2,3)]:
    assert not valid([first,bad])
print("OK 22 object cases, K01-K13, non-overlap on both ends")

# Граничные экземпляры. Независимые предикаты инвариантов без сервиса и хранилища.
def valid_payment(lines, total):
    return total > 0 and sum(t[1] for t in lines) == total and all(
        amount >= 0 and (volume is not None and volume > 0 and round(volume,3) == volume
                         if fuel else volume is None) for fuel,amount,volume in lines)


assert valid_payment([(True,2600,40)],2600)
assert valid_payment([(True,2600,40),(False,400,None),(False,0,None)],3000)
for items,total in [([],0), ([(False,0,None)],0), ([(False,-2,None),(False,5,None)],3),
                    ([(True,40,None)],40), ([(True,40,0)],40), ([(False,40,1)],40),
                    ([(True,40,Decimal("0.0001"))],40), ([(False,12,None)],13)]:
    assert not valid_payment(items,total)


def eligible(event, payment, work_day, pay_day, today):
    return (event == payment and pay_day <= today and
            (work_day is None or work_day <= pay_day))


assert eligible(("u","a"),("u","a"),20,21,21)
assert eligible(("u","a"),("u","a"),None,21,21)
for owner,car,day in [("u","b",21),("v","a",21),("u","a",19),("u","a",22)]:
    assert not eligible(("u","a"),(owner,car),20,day,21)


def budget(fact, plan, limit):
    complete = None not in plan
    return (None if limit is None else limit-fact,
            None if limit is None or not complete else fact+sum(plan)-limit)


assert budget(12200,[2000],None) == (None,None)
assert budget(12200,[2000,0],0) == (-12200,14200)
assert budget(12200,[2000,None],0) == (-12200,None)
assert sum([2600,2700])/sum([40,40]) == 66.25
print("OK amount, fuel, ownership, dates, missing vs zero")


def on_edge(point, box):
    x,y = point
    a,b,c,d = box
    return (x in (a,c) and b < y < d) or (y in (b,d) and a < x < c)


def separate(a,b):
    return a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]


seen = set()
views = json.loads(read("diagrams/src/10_entities.json"))
for name, view in views.items():
    file = "10_" + name
    svg = ET.fromstring(read("diagrams/svg/"+file+".svg"))
    index = {x.get("id"):x for x in svg.iter() if x.get("id")}
    width,height = view["size"]
    assert svg.get("viewBox") == f"0 0 {width} {height}"
    assert set(index) & C.keys() == view["classes"].keys()
    assert set(index) & R.keys() == view["edges"].keys()
    if name == "alternative":
        assert C.keys() <= index.keys() and R.keys() <= index.keys()
    else:
        seen.update(index)
    boxes = {}
    for key,(x,y,attrs) in view["classes"].items():
        rect = index[key][0]
        assert int(rect.get("x")) == x and int(rect.get("y")) == y
        boxes[key] = x,y,x+int(rect.get("width")),y+int(rect.get("height"))
        assert x>0 and y>70 and boxes[key][2]<width and boxes[key][3]<height
        assert C[key]["name"] in index[key][2].text
        included = [c.get("id") for c in index[key] if c.get("id")]
        assert included == ([f"DA{i:03}" for i in attrs] or [a for a in A if A[a]["classifier"]==key])
        for a in included:
            item = A[a]
            m = item["multiplicity"]
            label = ("/" if item["derived"]=="да" else "") + item["name"]+": "+item["type"]
            assert item["classifier"] == key
            assert index[a][0].text == label + ("" if m=="1" else " ["+m+"]")
    assert all(separate(a,b) for a,b in combinations(boxes.values(),2))
    lines = []
    for key,(points,_,_) in view["edges"].items():
        edge = index[key]
        path = edge[0]
        r = R[key]
        assert path.get("d") == "".join(("L" if i else "M")+f"{x} {y}" for i,(x,y) in enumerate(points))
        for end,pt in (("source",points[0]),("target",points[-1])):
            assert edge.get("data-"+end) == r[end] and on_edge(pt,boxes[r[end]]), (file,key,end)
        assert (path.get("marker-start")=="url(#whole)") == (r["relation"]=="Composition")
        assert (path.get("marker-end")=="url(#base)") == (r["relation"]=="Generalization")
        labels = [t.text for t in edge.findall("{*}text")]
        if r["relation"]=="Generalization":
            assert not labels
        else:
            assert labels[:2]==[r["source_end"],r["target_end"]] and r["label"] in labels[2]
            x,y = points[0]
            a,b = points[-1]
            assert ("→" if a>x else "←" if a<x else "↓" if b>y else "↑") in labels[2]
        for (x,y),(a,b) in pairwise(points):
            assert (a==x) != (b==y)
            part = min(x,a),min(y,b),max(x,a),max(y,b)
            assert all(separate(part,box) for box in boxes.values()), (file,key)
            lines.append((key,part))
    for (i,(a,b,c,d)),(j,(e,f,g,h)) in combinations(lines,2):
        assert i==j or c<e or g<a or d<f or h<b, (file,i,j)
    png = (ROOT / f"diagrams/png/{file}.png").read_bytes()
    scale = 2 if name=="alternative" else 3
    assert struct.unpack(">II",png[16:24])==(width*scale,height*scale)
    print(file, len(boxes), "classes", len(view["edges"]), "edges, 0 crossings")
assert C.keys() | A.keys() | R.keys() <= seen
