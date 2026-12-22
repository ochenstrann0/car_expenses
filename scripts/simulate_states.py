"""Исполняемые контрольные пробы. Условия заданы явно для выбранных примеров."""
from check_states import T, X


def move(state, *ids, allowed=True):
    """Единовременная подстановка целевых состояний для одного экземпляра каждого типа."""
    routes = [T[f"TR{i:02}"] for i in ids]
    if not allowed or any(state.get(r["object"], "initial") != r["source"] for r in routes):
        return False
    changes = {r["object"]: r["target"] for r in routes}
    assert len(changes) == len(routes)
    state.update(changes)
    return True


def graph():
    # Только граф. Кратчайший путь до каждого ребра без интерпретации текста условий.
    paths = {"initial": []}
    walked = set()
    for _ in range(len(T)):
        for tr, r in T.items():
            if r["source"] in paths and tr not in walked:
                path = paths[r["source"]] + [int(tr[2:])]
                d = {}
                for i in path:
                    assert move(d, i)
                assert d[r["object"]] == r["target"]
                walked.add(tr)
                paths.setdefault(r["target"], path)
    assert walked == set(T)
    print("Graph paths", len(walked))


def group(d, num, **guards):
    row = X[f"SX{num:02}"]
    ids = [int(t[2:]) for t in row["transitions"].split()]
    if num == 7:
        ids = [i for i in ids if T[f"TR{i:02}"]["source"] == d["C01"]]
        if len(ids) != 1:
            return False
    if num <= 6:
        guards["active"] = d["C02"] == "ST16"
    if num == 6:
        guards["closed"] = d.get("C06") != "ST01"
    if d.get("C14") == "ST21" and num <= 4:
        ids.append(67 if num <= 2 else 68)
    return move(d, *ids, allowed=all(guards.values()))


def totals(d, amount, expected):
    live = d.get("C08") == "ST18"
    assert (d["C06"] == "ST02") == live
    assert not live or d["C03"] == "ST04"
    paid = 6000 + (amount if d.get("C03") == "ST04" else 0)
    plan = 2000 + (5000 if d["C06"] == "ST01" else 0)
    assert (paid, plan, paid + plan) == expected
    print("RUB", *expected)


def combined():
    d = {}
    assert move(d, 1, 53, 61)
    totals(d, 0, (6000, 7000, 13000))
    before = d.copy()
    assert not group(d, 6)
    for work, paid in [(20, 19), (20, 31)]:
        assert not group(d, 1, dates=work <= paid <= 25)
    assert d == before
    assert group(d, 1, dates=20 <= 21 <= 25)
    totals(d, 6200, (12200, 2000, 14200))
    done = d.copy()
    assert not group(d, 1) and d == done  # второе завершение
    taken = dict(before, C03=d["C03"])
    assert not group(taken, 2, free=d["C08"] != "ST18")
    assert taken["C06"] == "ST01"
    snapshot = (("ТО", 5000),)
    version = 1
    movements = [6200]
    for price in (6200, 6500):
        assert group(d, 5)
        version += 1
        delta = price - sum(movements)
        if delta:
            movements.append(delta)
    assert d == done and version == 3 and movements == [6200, 300]
    totals(d, sum(movements), (12500, 2000, 14500))
    for op, expected in [(4, (6000, 7000, 13000)), (3, (12200, 7000, 19200))]:
        branch = done.copy()
        assert group(branch, op)
        assert branch["C08"] == "ST19"
        totals(branch, 6200, expected)
    history = [(branch.pop("C08"), snapshot, 1)]
    assert group(branch, 2)
    assert branch == done and history == [("ST19", (("ТО", 5000),), 1)]
    totals(branch, 6200, (12200, 2000, 14200))
    # Изолированная машина без других открытых событий
    assert group(branch, 6)
    assert not group(branch, 3) and not group(branch, 4)
    assert move(branch, 56) and group(branch, 3) and not group(branch, 6)
    assert move(branch, 7, 67) and not move(branch, 11)
    fuel = {}
    assert move(fuel, 13) and move(fuel, 16) and move(fuel, 17)
    assert 2600 / (40 + 10) == 52
    assert move(fuel, 21) and not move(fuel, 16)


def repetitions():
    # SC02–03. Два разных ключа и повтор после потери ответа.
    initial = {}
    assert move(initial, 1, 53)
    for first, later in (("x", "y"), ("y", "x")):
        d = initial.copy()
        saved = {}

        def submit(key, amount, version, permitted=True):
            if not permitted:
                return "denied"
            if key in saved:
                return "read" if saved[key] == amount else "conflict"
            if not group(d, 1, current=version == len(saved)):
                return "conflict"
            saved[key] = amount
            return "created"

        assert submit(first, 6200, 0) == "created"
        assert submit(later, 6200, 0) == "conflict"
        assert submit(first, 6500, 0) == "conflict"
        assert submit(first, 6200, 0, False) == "denied"
        assert submit(first, 6200, 0) == "read"
        assert sum(saved.values()) == 6200 and len(saved) == 1


def reminder():
    # TR64 меняет версию. После восстановления берутся только будущие сроки.
    d = {}
    assert move(d, 1, 61)
    assert move(d, 5, 64) and move(d, 6, 62) and move(d, 5, 65)
    assert d["C14"] == "ST20" and move(d, 63)
    versions = {1: "ST07", 2: "ST10"}

    def resume(version, due, checked=True, blocked=False):
        return (checked and not blocked and d["C06"] == "ST01" and d["C14"] == "ST21"
                and version == 3 and version not in versions and due > 0)

    assert not resume(1, 1) and not resume(2, 1)
    assert not resume(3, -1) and not resume(3, 0) and resume(3, 1)
    assert not resume(3, 1, False) and not resume(3, 1, blocked=True)
    assert move(d, 7, 67) and not resume(3, 1)


def access():
    d = {}
    assert move(d, 41) and not move(d, 48)
    assert group(d, 7) and move(d, 46) and not move(d, 48)
    assert group(d, 7) and move(d, 43) and not move(d, 48)
    assert move(d, 51) and d["C01"] == "ST15"
    assert move(d, 47)
    sessions = set()
    for action in (45, 50):
        for sid in ("a", "b"):
            assert move(d, 48)
            sessions.add(sid)
        assert len(sessions) == 2
        assert (group(d, 7) if action == 45 else move(d, action))
        sessions.clear()
        if action == 45:
            assert not move(d, 48) and move(d, 47)
        assert not sessions and d["C01"] == "ST13"
    assert move(d, 48) and move(d, 49) and d["C01"] == "ST13"


def mail():
    d = {}
    assert move(d, 23)
    denied = d.copy()
    assert move(d, 24) and move(d, 25)
    assert not move(d, 23) and not move(d, 24)
    assert not move(d, 40, allowed=False) and move(d, 40)
    assert move(d, 29) and not move(d, 27) and move(d, 34)
    assert not move(d, 34) and not move(d, 38)
    assert move(denied, 35)
    for local, current, restored in [(False, True, True), (True, False, True), (True, True, False)]:
        assert not move(denied, 39, allowed=local and current and restored)
    assert move(denied, 39) and move(denied, 24) and move(denied, 26)
    assert not move(denied, 26)


if __name__ == "__main__":
    graph()
    combined()
    repetitions()
    reminder()
    access()
    mail()
    print("OK SX01-SX07, access and mail fixtures")
