"""Optional comparison against semantic-router's top-one decision."""
from itertools import product

from semantic_router.calibration import Calibrator
from semantic_router.route import Route
from semantic_router.routers.base import BaseRouter

from replay import choose, policy, ranked


class RecordedRouter(BaseRouter):
    async def _scores(self, query):
        return self.recorded


def run():
    checked = 0
    mapping = Calibrator("platt", {"a": [2.0], "b": [-1.0]})
    for cal, default, local in product([None, mapping], [None, 0.5, 0.8], [None, 0, 0.7]):
        routes = [Route(name="a", confidence_threshold=local), Route(name="b")]
        router = RecordedRouter(routes, confidence_threshold=default, calibrator=cal)
        cfg = policy({"global": default, "routes": {} if local is None else {"a": local}})
        for x, y, override in product([0.0, 0.5, 0.7], [0.4, 0.5, 0.9], [None, 0, 0.5]):
            router.recorded = {"a": x, "b": y}
            items = [dict(name=n, score=v) for n, v in router.recorded.items()]
            if cal is not None:
                for item in items:
                    item["confidence"] = float(cal(item["score"]))
            expected = router("offline", threshold=override).name
            got = choose(ranked(items), cfg, override)
            if expected != got:
                raise AssertionError((items, cfg, override, expected, got))
            checked += 1
    print("matched decisions", checked)


if __name__ == "__main__":
    run()
