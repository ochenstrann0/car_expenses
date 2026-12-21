"""Сверка BBV 1 с принятыми граничными контрактами и реестрами."""
import csv
import json
import re
import struct
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def csv_rows(name):
    return list(csv.DictReader(read("model/" + name + ".csv").splitlines()))


def bounds(box):
    x, y, w, h = box
    return x, y, x + w, y + h


def on_border(point, box):
    x, y = point
    x0, y0, x1, y1 = bounds(box)
    return ((x in (x0, x1) and y0 < y < y1)
            or (y in (y0, y1) and x0 < x < x1))


def segment_bounds(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


def overlaps(first, second):
    x, y, r, b = first
    u, v, s, t = second
    return x <= s and r >= u and y <= t and b >= v


def check_view(model, types, records):
    svg = ET.fromstring(read("diagrams/svg/08_bbv1.svg"))
    groups = {g.attrib["id"]: g for g in svg.findall("./{*}g") if "id" in g.attrib}
    boxes = {key: meta["box"] for key, meta in model["nodes"].items()}
    width, height = model["size"]
    assert [int(svg.attrib[key]) for key in ("width", "height")] == [width, height]
    assert groups["SYS"].attrib["data-composition-parts"].split() == model["composition"]["parts"]
    assert set(groups) == set(boxes) | {"-".join(flow[0]) for flow in model["flows"]}
    x0, y0, x1, y1 = bounds(boxes["SYS"])
    for node, box in boxes.items():
        group = groups[node]
        assert group.attrib["data-type"] == types[node]
        r = group.find("./{*}rect")
        assert [int(r.attrib[k]) for k in ("x", "y", "width", "height")] == box
        x, y, right, bottom = bounds(box)
        assert 0 < x < right < width and 0 < y < bottom < height
        if node.startswith("B"):
            assert x0 < x < right < x1 and y0 < y < bottom < y1
        if node.startswith("A"):
            assert not overlaps(bounds(box), bounds(boxes["SYS"]))
        expected = "#fff1be" if types[node].startswith("Business") else {
            "SYS": "#edf8fc", "B01": "#bce6f6"
        }.get(node, "#d7eff8")
        assert r.attrib["fill"] == expected

    segments = {}
    drawn = {}
    for ids, source, target, _, labels in model["flows"]:
        group = groups["-".join(ids)]
        assert group.attrib["data-flow-ids"].split() == ids
        assert group.attrib["data-source"] == source and group.attrib["data-target"] == target
        assert group.attrib["data-relationship"] == "Flow"
        path = group.find("./{*}path")
        assert path.attrib["stroke-dasharray"] and path.attrib["marker-end"] == "url(#flow-arrow)"
        points = [tuple(map(int, pt)) for pt in re.findall(r"[ML](\d+) (\d+)", path.attrib["d"])]
        assert on_border(points[0], boxes[source]) and on_border(points[-1], boxes[target]), ids
        segments[ids[0]] = [segment_bounds(a, b) for a, b in zip(points, points[1:])]
        for a, b in zip(points, points[1:]):
            assert a != b and (a[0] == b[0] or a[1] == b[1])
        for segment in segments[ids[0]]:
            assert not any(overlaps(segment, bounds(box)) for n, box in boxes.items()
                           if n not in ("SYS", source, target)), ids
        for identifier in ids:
            assert identifier not in drawn and records[identifier] == (source, target), identifier
            drawn[identifier] = (source, target)
    assert drawn == records

    crossing_geometry = []
    for (first, s1), (second, s2) in combinations(segments.items(), 2):
        for a in s1:
            for b in s2:
                if overlaps(a, b):
                    assert (a[0] == a[2]) != (b[0] == b[2]), (first, second, "parallel overlap")
                    crossing_geometry.append(frozenset((first, second)))
    crossings = [frozenset(g.attrib["data-crossing"].split()) for g in svg.findall("./{*}g")
                 if "data-crossing" in g.attrib]
    assert sorted(map(sorted, crossings)) == sorted(map(sorted, crossing_geometry))
    png = (ROOT / "diagrams/png/08_bbv1.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", png[16:24]) == (3 * width, 3 * height)
    return len(crossings)


def check():
    model = json.loads(read("diagrams/src/08_bbv1.json"))
    context = json.loads(read("diagrams/src/08_context.json"))
    blocks = {f"B{i:02}" for i in range(1, 7)}
    assert model["composition"]["whole"] == "SYS" and set(model["composition"]["parts"]) == blocks
    types = {k: v["type"] for k, v in context["elements"].items()}
    types.update(dict.fromkeys(blocks, "ApplicationComponent"))
    assert types == {k: v["type"] for k, v in model["nodes"].items()}
    regs = read("docs/g2_3_exchanges.md")
    boundary = re.findall(r"^\| (X\d+) \| (X\d+(?:\.\d)?) \| ([AB]\d+) → ([AB]\d+) \|", regs, re.M)
    assert len(boundary) == 14 and {r[0] for r in boundary} == set(context["flows"])
    for parent, child, a, b in boundary:
        original = context["flows"][parent]
        actual = [a if a.startswith("A") else "SYS", b if b.startswith("A") else "SYS"]
        assert actual == [original["from"], original["to"]], child
    assert {child for parent, child, _, _ in boundary if child != parent} == {
        "X11.1", "X11.2", "X12.1", "X12.2"
    }

    internal = re.findall(r"^\| (I\d+) \| (B\d+) → (B\d+) \| (IF[\w ]+) \| (.+) \| (.+) \| (.+) \|$", regs, re.M)
    assert [r[0] for r in internal] == [f"I{i:02}" for i in range(1, 25)]
    interfaces = dict(re.findall(r"^\| (IF\d+) · [^|]+ \| ([AB]\d+) \|",
                                 read("docs/g2_3_components.md"), re.M))
    assert set(interfaces) == {f"IF{i:02}" for i in range(1, 9)}
    for _, source, target, contracts, *_ in internal:
        assert {source, target} <= blocks
        assert all(interfaces[i] in (source, target) for i in contracts.split())
    records = {child: (a, b) for _, child, a, b in boundary}
    records.update({i: (a, b) for i, a, b, *_ in internal})
    intersections = check_view(model, types, records)

    accepted_steps = {}
    for row in csv_rows("scenario_coverage"):
        for step in row["steps"].split():
            accepted_steps.setdefault(step, set()).add(row["function_id"])
    trace = csv_rows("bbv1_scenario_trace")
    assert len(trace) == len(accepted_steps) == 72
    assert {r["step_id"] for r in trace} == set(accepted_steps)
    assert sum(bool(re.fullmatch(r"S\d+\.\d+", r["step_id"])) for r in trace) == 40
    assert sum(r["step_id"].startswith("S01-ADM.") for r in trace) == 5
    assert set().union(*accepted_steps.values()) == {f"F{i:02}" for i in range(1, 15)}
    traced_flows = set()
    inherited_steps = {parent: set() for parent in context["flows"]}
    for row in trace:
        assert set(row["function_ids"].split()) == accepted_steps[row["step_id"]]
        assigned = {row["lead_block"], *row["support_blocks"].split()}
        assert assigned <= blocks
        links = set(row["flow_ids"].split())
        assert links and links <= set(records)
        if "I09" in links:
            assert {"I15", "I16"} <= links and "B03" in assigned
        if row["step_id"] in {"S03.5", "S03-A2", "S03-A3", "S03-A4"}:
            assert row["linked_coordinator"] == "B05"
            assert {"X06", "I06", "I17", "I18"} <= links
            assert row["lead_block"] == ("B04" if row["step_id"] == "S03.5" else "B05")
        used_blocks = {node for i in links for node in records[i]} & blocks
        assert used_blocks <= assigned
        if row["step_id"] in {"S03.4", "S05.5"}:
            assert not any(x.startswith("X") for x in links)
        for flow in links:
            if flow.startswith("X"):
                inherited_steps[flow.split(".")[0]].add(row["step_id"])
        traced_flows.update(links)
    assert traced_flows == set(records), set(records) - traced_flows
    for row in csv_rows("context_traceability"):
        assert set(row["scenario_steps"].split()) <= inherited_steps[row["flow_id"]], row["flow_id"]
    quality = csv_rows("bbv1_quality_trace")
    expected_quality = {r["id"] for r in csv_rows("quality_requirements") if r["status"] == "ACCEPTED"}
    assert len(quality) == len(expected_quality) == 13
    assert {r["quality_id"] for r in quality} == expected_quality
    for row in quality:
        assert set(row["block_ids"].split()) <= blocks and set(row["flow_ids"].split()) <= set(records)
        assert row["mechanism"] and row["verification"]
    print(f"BBV 1 OK | 6 blocks, 8 IF, 12 parent X, 24 I, 72 steps, 13 Q, {intersections} marked crossings")


if __name__ == "__main__":
    check()
