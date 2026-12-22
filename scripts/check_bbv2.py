"""Проверка наследования и контрактов BBV 2. Запуск из корня без -O."""
import csv
import json
import re
import struct
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def table(name, key="id"):
    data = list(csv.DictReader(read("model/" + name + ".csv").splitlines(), strict=True))
    assert data and all(None not in row and None not in row.values() for row in data)
    if name.startswith("bbv2_"):
        assert all(all(row.values()) for row in data), name
    unique = {row[key]: row for row in data}
    assert len(data) == len(unique), name
    return unique


def ids(row, key):
    values = row[key].split()
    assert len(values) == len(set(values))
    return set(values) - {"—"}


def all_ids(rows, key):
    return set().union(*(ids(r, key) for r in rows.values()))


def project(node, parent):
    return node if node.startswith(parent + ".") else node[:3]


def diagram(parent, expected):
    basename = "08_bbv2_" + parent.lower()
    src = json.loads(read(f"diagrams/src/{basename}.json"))
    svg = ET.fromstring(read(f"diagrams/svg/{basename}.svg"))
    width, height = (int(svg.attrib[k]) for k in ("width", "height"))
    png = (ROOT / f"diagrams/png/{basename}.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", png[16:24]) == (width * 3, height * 3)
    parts = {k for k in components if k[:3] == parent}
    nodes = {k for edge in expected.values() for k in edge}
    assert src["parent"] == parent and nodes == set(sum(src["columns"], []))
    assert nodes | {parent} == set(src["names"])
    groups = {g.get("id"): g for g in svg.findall("./{*}g[@id]")}
    assert set(groups) == nodes | {parent}
    assert set(groups[parent].get("data-composition-parts").split()) == parts
    boxes = {}
    for key, g in groups.items():
        kind = {"A01": "BusinessActor", "A02": "BusinessRole"}.get(key, "ApplicationComponent")
        assert g.get("data-type") == kind
        rect = g.find("./{*}rect")
        color = ("#fff1be" if kind.startswith("Business") else "#edf8fc" if key == parent
                 else "#bce6f6" if key in parts else "#d7eff8")
        assert rect.get("fill") == color
        x, y, w, h = (int(rect.get(attr)) for attr in ("x", "y", "width", "height"))
        assert 0 < x < x+w < width and 0 < y < y+h < height
        boxes[key] = (x, y, x+w, y+h)
        if key in parts:
            assert src["names"][key] == components[key]["name"]
        label = " ".join(t.text for t in g.findall("./{*}text"))
        assert src["names"][key] in label
        if key in parts or key == "A03":
            ifs = {c["parent_if"] for c in contracts.values()
                   if c["supplier"] == key and c["parent_if"] != "internal"}
            assert set(re.findall(r"IF\d+", label)) == ifs, key
    l, t, right, bottom = boxes[parent]
    for node in nodes:
        x, y, u, v = boxes[node]
        if node in parts:
            assert l < x < u < right and t < y < v < bottom
        else:
            assert u < l or x > right
    for a, b in combinations(nodes, 2):
        x, y, u, v = boxes[a]
        i, j, k, m = boxes[b]
        assert u < i or k < x or v < j or m < y
    lines, actual, source = [], {}, {}
    for a, b, f, r, caption in src["pairs"]:
        assert caption in [t.text for t in svg.findall("./{*}text")]
        for u, v, code in ((a, b, f), (b, a, r)):
            for flow in code.split("/"):
                source[flow if flow[0].isalpha() else code[0]+flow] = (u, v)
    for g in svg.findall("./{*}g[@data-relationship]"):
        a, b = g.get("data-source"), g.get("data-target")
        assert g.get("data-relationship") == "Flow" and (a in parts or b in parts)
        path = g.find("./{*}path")
        assert path.get("marker-end") == "url(#arrow)" and path.get("stroke-dasharray")
        x, y, z, yy = map(int, re.fullmatch(r"M(\d+) (\d+)L(\d+) (\d+)", path.get("d")).groups())
        assert y == yy and x != z
        assert x == boxes[a][2 if x < z else 0] and z == boxes[b][0 if x < z else 2]
        assert all(boxes[n][1] < y < boxes[n][3] for n in (a, b))
        low, high = sorted((x, z))
        for n in nodes - {a, b}:
            i, j, k, m = boxes[n]
            assert m < y or y < j or k < low or high < i
        assert all(high < i or k < low or abs(y-j) >= 16 for i, j, k in lines)
        lines.append((low, y, high))
        for flow in g.get("data-flow-ids").split():
            assert flow not in actual
            actual[flow] = (a, b)
    assert source == actual == expected, (parent, actual.items() ^ expected.items())
    print(parent, len(parts), "components,", len(actual), "flows,", len(lines), "arrows")


components = table("bbv2_components")
contracts = table("bbv2_interfaces")
mapping = table("bbv2_parent_mapping")
steps = table("bbv2_scenario_trace")
quality = table("bbv2_quality_trace")
base = table("bbv1_scenario_trace", "step_id")
parent_model = json.loads(read("diagrams/src/08_bbv1.json"))
parents = {i: (a, b) for group, a, b, *_ in parent_model["flows"] for i in group}
providers = dict(re.findall(r"^\| (IF\d+) · [^|]+ \| ([AB]\d+) \|", read("docs/g2_3_components.md"), re.M))
inherited = {i: ifs.split() for i, ifs in re.findall(
    r"^\| (I\d+) \| [^|]+ \| (IF[\w ]+) \|", read("docs/g2_3_exchanges.md"), re.M)}
assert set(components) == all_ids(steps, "components") == all_ids(quality, "components")
assert all_ids(components, "terms") == set(table("glossary")) and len(table("glossary")) == 15
assert set(contracts) == all_ids(steps, "interfaces") == all_ids(quality, "interfaces")
assert set(mapping) == all_ids(steps, "exchanges") and len(mapping) == 2*len(contracts)
assert {c["parent_if"] for c in contracts.values()} == set(providers) | {"internal"}
for k, row in components.items():
    assert row["parent"] == k[:3] and re.fullmatch(r"B0[1-6]\.[1-9]", k)
    for key, field, data in [("provides", "supplier", contracts), ("uses", "consumer", contracts),
                             ("input", "target", mapping), ("output", "source", mapping)]:
        assert ids(row, key) == {i for i, r in data.items() if r[field] == k}
    assert ids(row, "scenarios") == {s["scenario"] for s in steps.values() if k in ids(s, "components")}
edges = {}
for k, c in contracts.items():
    a, b = c["consumer"], c["supplier"]
    assert a != b and c["initiator"] == a
    assert {a,b} <= set(components) | {"A01", "A02", "A03"}
    assert ids(c, "scenarios") == {s["scenario"] for s in steps.values() if k in ids(s, "interfaces")}
    assert ids(c, "quality_ids") == {i for i, r in quality.items() if k in ids(r, "interfaces")}
    for suffix, u, v, field, value in [(".1", a, b, "request", "input"), (".2", b, a, "response", "result")]:
        e = mapping[k+suffix]
        flow = c[field]
        assert e["contract"] == k and e["content"] == c[value] and e["flow"] == flow
        assert (e["source"], e["target"]) == (u, v)
        assert edges.setdefault(flow, (u,v)) == (u,v)
        if flow.startswith("J"):
            assert e["parent_flow"] == c["parent_if"] == "internal" and a[:3] == b[:3]
        else:
            assert e["parent_flow"] == flow and parents[flow] == (u[:3], v[:3])
            assert providers[c["parent_if"]] == b[:3]
            if flow.startswith("I"):
                assert c["parent_if"] in inherited[flow]
assert set(edges) == set(parents) | {f"J{i:02}" for i in range(1,23)}
for parent in parent_model["composition"]["parts"]:
    diagram(parent, {i:(project(a,parent),project(b,parent))
                     for i,(a,b) in edges.items() if parent in (a[:3],b[:3])})
assert set(steps) == set(base) and len(steps) == 72
assert all_ids(steps, "functions") == set(table("functions"))
for k, s in steps.items():
    assert s["functions"] == base[k]["function_ids"] and s["scenario"] == base[k]["scenario_id"]
    assert s["lead"] in ids(s,"components") and s["lead"][:3] == base[k]["lead_block"], k
    assert s["coordinator"] == ("B05.2" if base[k]["linked_coordinator"] else "-")
    used = ids(s,"interfaces")
    assert used == {mapping[e]["contract"] for e in ids(s,"exchanges")}, k
    assert set(base[k]["flow_ids"].split()) == {mapping[e]["flow"] for e in ids(s,"exchanges")
                                                 if not mapping[e]["flow"].startswith("J")}, k
    assert ids(s,"components") == {contracts[i][end] for i in used for end in ("supplier","consumer")
                                    if contracts[i][end] in components}
    if k == "S05-A3":
        assert {"OP08","OP15","OP33"} <= used and not used & {"OP19","OP20","OP31"}
    if "OP13" in used:
        assert {"OP08","OP17","OP30"} <= used
    if "OP22" in used:
        assert {"OP21","OP34","OP15"} <= used and not used & {"OP19","OP20","OP33"}
    if k.startswith("S01-ADM"):
        assert used <= {"OP05","OP09","OP27","OP28"}
assert "OP31" not in ids(steps["S03-A3"], "interfaces")
assert "OP31" not in ids(steps["S05-A1"], "interfaces")
assert "OP31" in ids(steps["S03-A4"], "interfaces")
assert ids(steps["S04.6"],"interfaces") == {"OP25","OP28","OP07"}
assert "OP16" in ids(steps["S01-N3"], "interfaces")
assert set(quality) == set(table("quality_requirements"))
for k, row in quality.items():
    assert row["owner"] in ids(row,"components")
    assert row["criterion"] == table("quality_requirements")[k]["criterion"]
    assert ids(row,"components") == {contracts[i][end] for i in ids(row,"interfaces")
                                    for end in ("supplier","consumer") if contracts[i][end] in components}
print("BBV 2 OK", len(components), "children,", len(contracts), "contracts,", len(mapping),
      "directions,", len(steps), "steps,", len(quality), "criteria")

op = contracts["OP33"]
assert (op["request"], op["response"]) == ("J15", "J16")
assert "без оплаты и закрытия" in op["postcondition"]
for k, s in steps.items():
    used = ids(s, "interfaces")
    mode = s["op33_mode"]
    if "OP33" not in used:
        assert mode == "—"
    elif k.startswith("S04"):
        assert mode == "смета" and "OP18" in used
        assert not used & {"OP19", "OP20", "OP22", "OP31", "OP34"}
    else:
        assert k.startswith("S05") and mode == "завершение"
print("OP33 modes OK")
