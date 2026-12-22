"""Проверка трассировки G3.1 и обоих экспортов, Python 3.10+ без -O."""
import csv
import json
import re
import struct
from itertools import combinations, pairwise
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
assert __debug__


def read(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def table(name, key="id"):
    with (ROOT / f"model/{name}.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert all(None not in row and all(row.values()) for row in rows), name
    data = {r[key]: r for r in rows}
    assert len(data) == len(rows), name
    return data


def ids(prefix, count):
    return {f"{prefix}{i:02}" for i in range(1, count+1)}


def words(row, field):
    return set(row[field].split()) - {"—"}


nodes, links, mapping, operations, trace = [
    table("deployment_" + n) for n in ("nodes", "links", "mapping", "operations", "quality_trace")]
assert set(nodes) == ids("N", 4) | ids("SW", 7) | ids("AR", 7) | {"A03"}
assert set(links) == ids("L", 17)
assert set(operations) == ids("OP", 37)
for k, n in nodes.items():
    if n["parent"] == "—":
        assert n["relation"] == "—" and n["type"] in ("Node", "Device", "ApplicationComponent")
    elif n["type"] == "Artifact":
        assert n["relation"] == "Assignment" and nodes[n["parent"]]["type"] == "SystemSoftware"
    else:
        assert n["type"] == "SystemSoftware" and n["relation"] == "Composition"
        assert nodes[n["parent"]]["type"] in ("Node", "Device")

for k, r in links.items():
    a, b = r["source"], r["target"]
    assert a != b and r["initiator"] in (a, b)
    assert (nodes[a]["type"], nodes[b]["type"]) in {
        ("SystemSoftware", "SystemSoftware"), ("ApplicationComponent", "SystemSoftware"),
        ("SystemSoftware", "ApplicationComponent")}
    if {a, b} & {"SW01", "SW02"}:
        assert "SW03" in (a, b) and r["protocol"] == "HTTPS"
    if "A03" in (a, b):
        assert {a,b} & {"SW04","SW05"} and r["channel"] == "external"
    assert (nodes[a]["parent"] == nodes[b]["parent"]) == (r["channel"] == "local")
    if int(k[1:]) % 2 and k != "L17":
        back = links[f"L{int(k[1:])+1:02}"]
        assert (back["source"], back["target"], back["initiator"]) == (b, a, r["initiator"])

q = table("quality_requirements")
q2 = table("bbv2_quality_trace")
assert len(q) == 13 and trace.keys() == q.keys() == q2.keys()
for k, r in trace.items():
    assert r["criterion"] == q[k]["criterion"] and r["owner"] == q2[k]["owner"]
    assert words(r, "elements") <= nodes.keys()

children = table("bbv2_components")
bbv1 = json.loads(read("diagrams/src/08_bbv1.json"))["nodes"]
assert len(children) == 17 and set(mapping) == ids("B", 6) | children.keys()
for k, r in mapping.items():
    if k in children:
        assert r["name"] == children[k]["name"]
    else:
        assert r["name"] in " ".join(bbv1[k]["label"])
    assert words(r, "runtime") == {nodes[a]["parent"] for a in words(r, "artifact")}
    assert words(r, "node") == {nodes[a]["parent"] for a in words(r, "runtime")}
    assert words(r, "node") == ({"N01", "N02"} if k.startswith("B01") else {"N03"})
    assert words(r, "exchange") <= links.keys() and words(r, "quality") <= trace.keys()
    def matches(b):
        return b == k or b.startswith(k+".")
    assert words(r, "operations") == {op for op, row in operations.items()
        if matches(row["consumer"]) or matches(row["supplier"])}, k
    assert {key for key, row in q2.items() if any(matches(b) for b in words(row, "components"))} <= words(r, "quality")

bbv2 = table("bbv2_interfaces")
flows = table("bbv2_parent_mapping")
assert len(flows) == 74 and bbv2.keys() == operations.keys()
for k, r in operations.items():
    assert all(r[f] == bbv2[k][f] for f in ("consumer", "supplier", "parent_if", "purpose", "request", "response"))
    assert words(r, "participants") <= nodes.keys()
    assert words(r, "transport_or_data") <= links.keys()
    for b in (r["consumer"], r["supplier"]):
        if b in children:
            assert words(mapping[b], "runtime") & words(r, "participants")
        else:
            assert b in ("A01", "A02", "A03")
    for suffix, kind in [(".1", "request"), (".2", "response")]:
        f = flows[k+suffix]
        assert f["contract"] == k and f["flow"] == r[kind]
parents = {f["parent_flow"] for f in flows.values()}
assert parents == ids("I",24) | ids("X",10) | {"X11.1","X11.2","X12.1","X12.2","internal"}
assert {s.split(".")[0] for s in parents if s.startswith("X")} == set(table("context_traceability","flow_id"))
for i, sub in [(11,".1"), (12,".1"), (13,".2"), (14,".2")]:
    assert ("X11" if i % 2 else "X12")+sub in links[f"L{i}"]["data"]
steps = table("bbv2_scenario_trace")
assert len(steps) == 72
for r in steps.values():
    assert words(r, "interfaces") <= operations.keys() and words(r, "components") <= mapping.keys()
print("OK BBV1 6 + BBV2 17, OP 37 / 74, steps 72, Q 13, elements 19, Flow 17")

layout = json.loads(read("diagrams/src/09_deployment.json"))
width, height = layout["size"]


def border(p, box):
    x, y = p
    a, b, w, h = box
    return (x in (a, a+w) and b <= y <= b+h) or (y in (b, b+h) and a <= x <= a+w)


def check_export(suffix):
    name = "09_deployment"+suffix
    doc = ET.fromstring(read("diagrams/svg/"+name+".svg"))
    index = {e.get("id"): e for e in doc.iter() if e.get("id")}
    assert set(index) == nodes.keys() | links.keys() | {"title", "arrow"}
    boxes = {}
    for k, r in nodes.items():
        g = index[k]
        assert all(g.get("data-"+f) == r[f] for f in ("parent", "relation", "type"))
        box = [int(g[0].get(f)) for f in ("x", "y", "width", "height")]
        expected = layout["nodes"][k]["box"].copy()
        if suffix and k in ("N04", "SW07", "AR07"):
            expected[0] = width-expected[0]-expected[2]
        assert box == expected
        boxes[k] = box
    for k, (x, y, w, h) in boxes.items():
        a,b,c,d = boxes.get(nodes[k]["parent"], (0,0,width,height))
        assert a < x < x+w < a+c and b < y < y+h < b+d
    segments = []
    length = 0
    for k, r in links.items():
        path = index[k]
        assert path.get("data-relationship") == "Flow" and path.get("marker-end") == "url(#arrow)"
        assert path.get("stroke-dasharray") and all(path.get("data-"+f) == r[f] for f in ("source","target"))
        pts = [[int(x),int(y)] for x,y in re.findall(r"[ML](\d+) (\d+)", path.get("d"))]
        mirrored = suffix and k in ("L15","L16","L17")
        assert pts == [[width-x if mirrored else x,y] for x,y in layout["paths"][k]]
        assert border(pts[0], boxes[r["source"]]) and border(pts[-1], boxes[r["target"]]), k
        for (x,y),(a,b) in pairwise(pts):
            assert (x == a) != (y == b)
            length += abs(x-a)+abs(y-b)
            left,right = sorted((x,a))
            top,bottom = sorted((y,b))
            for n,(bx,by,bw,bh) in boxes.items():
                if nodes[n]["type"] not in ("Device","Node"):
                    assert right <= bx or left >= bx+bw or bottom <= by or top >= by+bh, (k,n)
            segments.append((k,left,top,right,bottom))
    for (i,x,y,a,b),(j,u,v,c,d) in combinations(segments,2):
        assert i == j or a < u or c < x or b < v or d < y, (i,j)
    labels = doc.findall(".//{*}text")
    assert min(int(t.get("font-size")) for t in labels) >= 17
    assert set(re.findall(r"L\d\d", " ".join(t.text for t in labels))) == links.keys()
    png = (ROOT / f"diagrams/png/{name}.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",png[16:24]) == (width*3,height*3)
    print(name, "length",length,"crossings 0, PNG",width*3,height*3)
    return length


assert check_export("") == check_export("_alternative")
recovery = read("docs/g3_1_recovery.md")
budget = recovery.split("## Бюджет")[1].split("**Итого")[0]
minutes = list(map(int,re.findall(r"^\| [^|]+ \| (\d+) \|",budget,re.M)))
assert len(minutes) == 9 and sum(minutes) == 99 <= 120
assert len(re.findall(r"^\| ", recovery.split("## Отказы")[1].split("## Программа")[0],re.M)) == 13
resources = read("docs/g3_1_deployment.md")
for count in (10*2*5000,10*2*500,10*2*(5000+500)):
    assert f"{count:,}".replace(",", " ") in resources
assert "190/200, 190/200 и 95/100" in resources
case = read("docs/g3_1_consistency.md")
assert "| 12 200 | 2 000 | 14 200 |" in case and "| 6 000 | 7 000 | 13 000 |" in case
assert (6000+6200,7000-5000,6000+6200+7000-5000) == (12200,2000,14200)
print("OK budget",sum(minutes),"min, failures 12, K04 arithmetic")
