"""Проверка состава, направлений, геометрии и трассировки контекста."""
import csv
import json
import re
import struct
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLOW_TYPES = {
    ("BusinessActor", "ApplicationComponent"),
    ("BusinessRole", "ApplicationComponent"),
    ("ApplicationComponent", "BusinessActor"),
    ("ApplicationComponent", "BusinessRole"),
    ("ApplicationComponent", "ApplicationComponent"),
}
NODE_TYPES = {
    "A01": ("BusinessActor", "Business"),
    "A02": ("BusinessRole", "Business"),
    "A03": ("ApplicationComponent", "Application"),
    "SYS": ("ApplicationComponent", "Application"),
}


def read(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def rows(name):
    return list(csv.DictReader(read(name).splitlines()))


def directions(name):
    return [
        (identifier, source.replace("Система", "SYS"), target.replace("Система", "SYS"))
        for identifier, source, target in re.findall(
            r"^\| (X\d+) (?:\| |· )(A\d+|Система|SYS) → (A\d+|Система|SYS) \|",
            read(name), re.M,
        )
    ]


def on_border(point, box):
    x, y = point
    left, top, width, height = box
    return ((x in (left, left + width) and top < y < top + height)
            or (y in (top, top + height) and left < x < left + width))


def overlaps(segment, rectangle):
    x1, y1, x2, y2 = segment
    left, top, width, height = rectangle
    return (min(x1, x2) <= left + width and max(x1, x2) >= left
            and min(y1, y2) <= top + height and max(y1, y2) >= top)


def check_view(layout, elements, flows):
    stem = layout["file"]
    svg = ET.fromstring(read(f"diagrams/svg/{stem}.svg"))
    groups = {g.attrib["id"]: g for g in svg.findall("./{*}g")}
    assert len(groups) == 16 and set(groups) == set(elements) | set(flows), stem
    assert [int(svg.attrib[key]) for key in ("width", "height")] == layout["size"]
    for identifier, element in elements.items():
        group = groups[identifier]
        assert group.attrib["data-type"] == element["type"]
        assert group.attrib["data-layer"] == element["layer"]
        rect = group.find("./{*}rect")
        actual = [int(rect.attrib[k]) for k in ("x", "y", "width", "height")]
        assert actual == layout["boxes"][identifier]
        fill = "#fff2bf" if element["layer"] == "Business" else "#bfe8f7" if identifier == "SYS" else "#ddf2fb"
        assert rect.attrib["fill"] == fill
        assert all(line in list(group.itertext()) for line in element["name"])
    segments = {}
    for identifier, flow in flows.items():
        group = groups[identifier]
        source, target = flow["from"], flow["to"]
        assert group.attrib["data-source"] == source and group.attrib["data-target"] == target
        assert group.attrib["data-relationship"] == "Flow"
        arrow = group.find("./{*}path")
        assert arrow.attrib["stroke-dasharray"] and arrow.attrib["marker-end"] == "url(#flow-arrow)"
        segment = tuple(map(int, re.fullmatch(r"M(\d+) (\d+)L(\d+) (\d+)", arrow.attrib["d"]).groups()))
        assert segment[0] == segment[2] or segment[1] == segment[3]
        assert on_border(segment[:2], layout["boxes"][source]), (stem, identifier, "source")
        assert on_border(segment[2:], layout["boxes"][target]), (stem, identifier, "target")
        assert all(not overlaps(segment, box) for node, box in layout["boxes"].items()
                   if node not in (source, target)), (stem, identifier, "foreign element")
        assert [node.text for node in group.findall("./{*}text")] == [
            f'{identifier} · {flow["label"][0]}', *flow["label"][1:]
        ]
        segments[identifier] = segment
    for (first, s1), (second, s2) in combinations(segments.items(), 2):
        x1, y1, x2, y2 = s2
        bounds = min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)
        assert not overlaps(s1, bounds), (stem, first, second, "intersection")
    png = (ROOT / f"diagrams/png/{stem}.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", png[16:24]) == tuple(3 * size for size in layout["size"])


def check():
    model = json.loads(read("diagrams/src/08_context.json"))
    elements, flows = model["elements"], model["flows"]
    assert {node: (meta["type"], meta["layer"]) for node, meta in elements.items()} == NODE_TYPES
    assert list(flows) == [f"X{i:02}" for i in range(1, 13)]
    expected = [(i, f["from"], f["to"]) for i, f in flows.items()]
    assert directions("docs/g1_4_external_interactions.md") == expected
    assert directions("docs/g2_2_flow_register.md") == expected
    trace = rows("model/context_traceability.csv")
    assert [(r["flow_id"], r["source_id"], r["target_id"]) for r in trace] == expected
    steps = {step for r in rows("model/scenario_coverage.csv") for step in r["steps"].split()}
    quality = {r["id"] for r in rows("model/quality_requirements.csv") if r["status"] == "ACCEPTED"}
    traced_steps = set()
    for row in trace:
        source, target = row["source_id"], row["target_id"]
        assert {source, target} == {"SYS", row["neighbor_id"]}, row
        assert (elements[source]["type"], elements[target]["type"]) in FLOW_TYPES, row
        scoped_steps = set(row["scenario_steps"].split())
        assert scoped_steps and scoped_steps <= steps, row
        assert set(row["quality_ids"].split()) <= quality, row
        traced_steps.update(scoped_steps)
    assert steps - traced_steps == {"S03.4", "S05.5"}, steps - traced_steps
    assert [row["neighbor_id"] for row in trace].count("A01") == 8
    assert set(model["layouts"]) == {"A", "B"}
    assert model['layouts']['A']['file'] == '08_context'
    assert model['layouts']['B']['file'] == '08_context_variant_b'
    for layout in model["layouts"].values():
        check_view(layout, elements, flows)
    print("G2.2 OK | 3 соседа, 12 потоков, 7 маршрутов, 2 варианта, 0 пересечений в каждом")


if __name__ == "__main__":
    check()
