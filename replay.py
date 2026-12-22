"""Replay the top route decision under two threshold policies."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("expected a finite score or threshold")
    return value


def policy(obj):
    if not isinstance(obj, dict) or set(obj) - {"global", "routes"}:
        raise ValueError("policy accepts only global and routes")
    default = obj.get("global")
    routes = obj.get("routes", {})
    if not isinstance(routes, dict):
        raise ValueError("routes must be an object")
    return (None if default is None else number(default),
            {name: number(val) for name, val in routes.items()})


def ranked(items):
    if not isinstance(items, list):
        raise ValueError("candidates must be an array")
    seen = set()
    candidates = []
    for item in items:
        name = item["name"]
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError("missing or duplicate route name")
        seen.add(name)
        score = number(item["score"])
        confidence = number(item.get("confidence", score))
        if "confidence" in item and not 0 <= confidence <= 1:
            raise ValueError("calibrated confidence outside [0, 1]")
        candidates.append((name, score, confidence))
    if len({"confidence" in item for item in items}) > 1:
        raise ValueError("mixed raw and calibrated candidates")
    # 只按原始分排序。稳定排序保留同分时上游候选的先后顺序。
    return sorted(candidates, key=lambda entry: -entry[1])


def choose(candidates, config, override=None):
    default, routes = config
    if override is not None:
        number(override)
    for name, _, confidence in candidates:
        # 调用级阈值 0 同样有效，不能用真值判断是否传入。
        bar = override if override is not None else routes.get(name, default)
        if bar is None or confidence >= bar:
            return name
    return None


def compare(rows, before, after):
    old, new = policy(before), policy(after)
    changes = []
    counts = Counter()
    ids = set()
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in ids:
            raise ValueError("missing or duplicate query ID")
        ids.add(key)
        order = ranked(row["candidates"])
        override = row.get("threshold")
        a, b = choose(order, old, override), choose(order, new, override)
        if a == b:
            counts["unchanged"] += 1
            continue
        kind = "restored" if a is None else "rejected" if b is None else "rerouted"
        changes.append(dict(id=key, before=a, after=b, kind=kind))
        counts[kind] += 1
    return dict(queries=len(ids), counts=dict(counts), changes=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("queries", "before", "after"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    try:
        configs = [json.loads(p.read_text(encoding="utf-8-sig")) for p in (args.before, args.after)]
        with args.queries.open(encoding="utf-8-sig") as src:
            report = compare((json.loads(line) for line in src if line.strip()), *configs)
        print(json.dumps(report))
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
