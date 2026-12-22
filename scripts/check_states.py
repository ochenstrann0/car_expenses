"""Проверка графов и проекций UML, Python 3.10+ без -O."""
import csv
import json
import re
import struct
from collections import Counter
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


S = table("domain_states")
T = table("domain_transitions")
X = table("state_changes")
F = table("state_refusals")
M = table("state_traceability")
B = table("domain_traceability")
D = table("domain_constraints")
C = table("domain_classes")
examples = table("domain_examples")


def audit():
    assert len(S)==21 and len(T)==69 and len(F)==20 and len(X)==7
    assert len(set(S)|set(T)|set(F)|set(X))==sum(map(len,[S,T,F,X]))
    assert M.keys()==B.keys() and len(M)==72
    for key,r in M.items():
        for k in ("functions","scenario","blocks","operations","constraints","quality"):
            assert r[k]==B[key][k], (key,k)
        assert words(r,"transitions")<=T.keys() and words(r,"states")<=S.keys()
    assert union(M,"transitions")==T.keys() and union(M,"states")==S.keys()
    assert union(M,"constraints")==D.keys()
    for field,count in dict(functions=14,operations=37,blocks=17,quality=13,scenario=7).items():
        assert len(union(M,field))==count
    assert union(T,"objects")<=C.keys() and union(T,"constraints")<=D.keys()
    assert union(T,"example")<=examples.keys()
    assert union(S,"constraints")<=D.keys()
    assert union(F,"constraints")<=D.keys() and union(F,"step")<=M.keys()
    for r in F.values():
        assert all(S[k]["object"]==r["object"] for k in words(r,"states"))
    lifecycle = read("docs/g3_3_lifecycles.md").splitlines()
    seen = set()
    for k,r in T.items():
        a,b,o = r["source"],r["target"],r["object"]
        assert o==S[b]["object"] and o in C
        if a=="initial":
            assert r["kind"]=="initial" and r["guard"]=="—" and r["admission"]!="—"
        else:
            assert r["guard"]!="—" and S[a]["object"]==o
            assert r["kind"]==("internal" if a==b else "external")
        if o in {"C02","C08","C14"}:
            fields = [k, ("Начало" if a=="initial" else a)+" → "+b, r["event"],
                      r["admission" if a=="initial" else "guard"], r["effect"]]
            assert lifecycle.count("| "+" | ".join(fields)+" |")==1, k
        sig=o,a,r["event"]
        assert sig not in seen,sig
        seen.add(sig)
        assert words(r,"steps")=={step for step,s in M.items() if k in words(s,"transitions")}, k
        for step in words(r,"steps"):
            assert {a,b}-{"initial"} <= words(M[step],"states"), k
        refs={s:M[s] for s in words(r,"steps") | words(r,"context_steps")}
        for field in ("functions","blocks","operations"):
            assert union(refs,field)==words(r,field), k
        assert any(k in words(s,"transitions") for s in refs.values())
    for k,r in S.items():
        into={key for key,v in T.items() if v["target"]==k}
        out={key for key,v in T.items() if v["source"]==k}
        assert into==words(r,"incoming") and out==words(r,"outgoing")
        assert bool(out) or k in {"ST03","ST05","ST10","ST19"}
        if r["terminal"]!="нет":
            assert not out
    for obj in sorted(union(S,"object")):
        ss={k for k,r in S.items() if r["object"]==obj}
        tt=[r for r in T.values() if r["object"]==obj]
        assert sum(t["source"]=="initial" for t in tt)==1
        found={"initial"}
        for _ in range(len(ss)):
            found.update(t["target"] for t in tt if t["source"] in found)
        assert found-{"initial"}==ss
        print(obj,len(ss),"reachable,",len(tt),"transitions")
    source=json.loads(read("diagrams/src/10_entities.json"))["planning"]["notes"]
    for obj,enum in [("C06","Стадия"),("C15","Исход")]:
        i=next(i for i,row in enumerate(source) if row[-1].endswith(enum))
        names=[s["name"] for s in S.values() if s["object"]==obj]
        assert Counter(names)==Counter(" · ".join(t[-1] for t in source[i+1:i+1+(1 if obj=="C06" else 2)]).split(" · "))
    for r in X.values():
        ts=[T[x] for x in words(r,"transitions")]
        if r["combination"]=="вместе":
            assert len(ts)==len({t["object"] for t in ts})
        assert r["example"] in examples
    cases=re.findall(r"^\| SC(\d+) \| [^|]+ \| ([^|]+) \| [^|]+ \| ([^|]+) \| ([^|]+) \|",read("docs/g3_3_examples.md"),re.M)
    assert [int(r[0]) for r in cases]==list(range(1,31))
    for ix,prefix,keys in [(1,"TR",T),(2,"DE",examples),(3,"K",{f"K{i:02}" for i in range(1,14)})]:
        refs={prefix+n for r in cases for n in r[ix].split() if n!="—"}
        assert refs<=set(keys)
        if ix>1:
            assert refs==set(keys)
    print("OK",Counter(r["kind"] for r in T.values()),"30 cases, 7 sets, 20 refusals, 72 steps")


def edge(p, rect):
    x,y=p
    u,v,w,h=rect[:4]
    return (x in (u,u+w) and v<=y<=v+h) or (y in (v,v+h) and u<=x<=u+w)


def diagrams():
    views=json.loads(read("diagrams/src/11_states.json"))
    assert len(views)==8
    for view,layout in views.items():
        name="11_"+view
        doc=ET.fromstring(read("diagrams/svg/"+name+".svg"))
        byid={node.get("id"):node for node in doc.iter() if node.get("id")}
        boxes=layout["states"]
        obj=S[f"ST{int(next(iter(boxes))):02}"]["object"]
        assert set(boxes)=={str(int(k[2:])) for k,r in S.items() if r["object"]==obj}
        for key,(x,y,w,h,*lines) in boxes.items():
            n=f"ST{int(key):02}"
            rect=byid[n][0]
            assert [int(rect.get(f)) for f in ("x","y","width","height")]==[x,y,w,h]
            assert [t.text for t in byid[n].findall("{*}text")]==[S[n]["name"],*lines]
        for (x,y,w,h,*_),(u,v,a,b,*_) in combinations(boxes.values(),2):
            assert x+w<=u or u+a<=x or y+h<=v or v+b<=y
        assert len(layout["dots"])==1+len(layout["groups"])
        assert [(int(c.get("cx")),int(c.get("cy"))) for c in doc.findall("{*}circle")]==[tuple(x) for x in layout["dots"]]
        paths={p.get("data-steps"):p for p in doc.findall("{*}path") if p.get("data-steps")}
        assert len(paths)==len(layout["edges"])
        lines=[]
        drawn=set()
        for ids,pts,label in layout["edges"]:
            path=paths[ids]
            assert path.get("marker-end")=="url(#arrow)"
            assert path.get("d")=="".join(("L" if j else "M")+f"{x} {y}" for j,(x,y) in enumerate(pts))
            if ids in ("root","nested"):
                assert edge(pts[-1],layout["groups"]["pending" if ids=="root" else "unconfirmed"])
            else:
                for n in ids.split():
                    key=f"TR{int(n):02}"
                    r=T[key]
                    assert r["object"]==obj and r["kind"]!="internal"
                    drawn.add(key)
                    assert edge(pts[-1],boxes[str(int(r["target"][2:]))]), (name,key)
                    if r["kind"]=="initial":
                        assert label[2].startswith("/")
                    elif len(ids.split())>1:
                        group="pending" if len(ids.split())==4 else "unconfirmed"
                        assert edge(pts[0],layout["groups"][group])
                        assert {T[f"TR{int(i):02}"]["source"] for i in ids.split()}==(
                            {"ST06","ST07","ST08","ST09"} if group=="pending" else {"ST06","ST07"})
                    else:
                        assert edge(pts[0],boxes[str(int(r["source"][2:]))]),(name,key)
            for (x,y),(a,b) in pairwise(pts):
                assert (a==x)!=(b==y)
                l,t,u,v=min(x,a),min(y,b),max(x,a),max(y,b)
                for bx,by,w,h,*_ in boxes.values():
                    assert u<=bx or l>=bx+w or v<=by or t>=by+h,(name,ids)
                lines.append((ids,l,t,u,v))
        for (i,l,t,u,v),(j,a,b,c,d) in combinations(lines,2):
            assert i==j or u<a or l>c or v<b or t>d,(name,i,j)
        assert drawn=={k for k,t in T.items() if t["object"]==obj and t["kind"]!="internal"}
        png=(ROOT/f"diagrams/png/{name}.png").read_bytes()
        assert struct.unpack(">II",png[16:24])==(4800,3090)
        print(name,len(drawn),"initial/external, 0 line crossings")


if __name__=="__main__":
    audit()
    diagrams()
