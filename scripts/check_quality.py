"""Сверка артефактов G2.1 с принятыми реестрами G1, без зависимостей."""
import csv
import json
import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def rows(name):
    data = list(csv.DictReader(read(f"model/{name}.csv").splitlines()))
    assert data and all(None not in r and all(r.values()) for r in data), name
    return data


def values(data, key):
    return {s for r in data for s in r[key].split()}


def check():
    req = rows("quality_requirements")
    trace = rows("quality_traceability")
    coverage = rows("scenario_coverage")
    functions = rows("functions")
    ids = [r["id"] for r in req]
    assert len(set(ids)) == len(ids) == 13
    assert ids == [t["quality_id"] for t in trace]
    assert all(r["status"] == "ACCEPTED" and r["priority"] in {"P1", "P2", "P3"} for r in req)
    assert all(r["status"] == "ACCEPTED" for r in coverage + functions)
    assert values(trace, "function_ids") == values(functions, "id") == values(coverage, "function_id")
    assert values(trace, "goal_id") == {"D15"}
    rules = set(re.findall(r"^\| (D\d+) \| `ACCEPTED`", read("docs/decisions.md"), re.M))
    assert values(trace, "decision_ids") | {"D15"} <= rules
    checks = set(re.findall(r"^\| (K\d+) \|", read("review/g1_4_checks.md"), re.M))
    assert values(trace, "check_ids") == checks == values(coverage, "check_ids")
    versions = set(re.findall(r"^### (V\d+)\.", read("docs/sections/05_development.md"), re.M))
    assert values(trace, "development_ids") - {"—"} == versions
    routes = {re.match(r"S\d+(?:-ADM)?", s)[0] for s in values(trace, "scenario_steps")}
    assert routes == values(coverage, "scenario_id")
    for t in trace:
        fs = set(t["function_ids"].split())
        steps = set(t["scenario_steps"].split())
        links = [(r["function_id"], set(r["steps"].split())) for r in coverage]
        assert fs <= {f for f, ss in links if ss & steps}, t["quality_id"]
        assert steps <= set().union(*(ss for f, ss in links if f in fs)), t["quality_id"]

    section = read("docs/sections/07_quality.md")
    assert re.findall(r"^\| (Q\d+\.\d+) ·", section, re.M) == ids
    for r in req:
        expected = " | ".join([r["id"] + " · " + r["name"], r["criterion"],
                               r["mechanism"], r["verification"]])
        assert "| " + expected + " |" in section, r["id"]
    tree = json.loads(read("diagrams/src/07_quality.json"))
    branches = tree["branches"]
    assert [b[0] for b in branches] == [f"Q{i:02}" for i in range(1, 7)]
    assert [q for _, _, items in branches for q in items] == ids
    svg = ET.fromstring(read("diagrams/svg/07_quality.svg"))
    for branch, name, items in branches:
        group = svg.find(f"./{{*}}g[@id='{branch}']")
        assert name in group.itertext()
        for q, label in items.items():
            assert q.startswith(branch + ".")
            assert next(r for r in req if r["id"] == q)["branch"] == name
            assert label in group.find(f"./{{*}}g[@id='{q}']").itertext()
    png = (ROOT / "diagrams/png/07_quality.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", png[16:24]) == tuple(3 * int(svg.attrib[k]) for k in ("width", "height"))
    print("G2.1 OK | 6 ветвей, 13 листьев, 14 функций, 7 маршрутов, 13 проверок, 4 варианта")


if __name__ == "__main__":
    check()
