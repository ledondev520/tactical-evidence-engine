"""Mergeable sufficient statistics. One Bernoulli observation per team and round."""
from collections import Counter, defaultdict
from math import sqrt

from .grid import SIZE

SMALL = 30
GROUPS = ("all", "setup", "smoke", "recon", "other")


def wilson(k, n):
    if not 0 <= k <= n:
        raise ValueError("Expected 0 <= successes <= observations")
    if not n:
        return None
    z = 1.959963984540054
    center = k + z * z / 2
    radius = z * sqrt(k * (1 - k / n) + z * z / 4)
    return (max(0, (center - radius) / (n + z * z)),
            min(1, (center + radius) / (n + z * z)))


def label(cell):
    return chr(65 + cell % SIZE) + str(1 + cell // SIZE)


class Cohort:
    def __init__(self):
        self.n = self.observed = self.op = 0
        self.holders, self.starts = Counter(), Counter()
        self.hits, self.events, self.heights = Counter(), Counter(), defaultdict(Counter)
        self.missing = Counter()
        self.sources = Counter()

    def add(self, item):
        self.n += 1
        if item["holders"] is not None:
            self.observed += 1
            self.op += bool(item["holders"])
            self.holders.update(agent for agent, _ in item["holders"])
            self.starts.update({point[0] for _, point in item["holders"] if point})
        seen = set()
        for group, point, source in item["casts"]:
            self.sources[source] += 1
            for key in ("all", group):
                if point is None:
                    self.missing[key] += 1
                    continue
                loc = (key, point[0])
                self.events[loc] += 1
                seen.add(loc)
                if point[1] is not None:
                    self.heights[loc][point[1]] += 1
        self.hits.update(seen)

    def export(self, key):
        team, map_name, side, buy = key
        heat = defaultdict(list)
        for group, cell in sorted(self.hits):
            loc = (group, cell)
            heat[group].append([cell, self.hits[loc], self.events[loc], dict(self.heights[loc])])
        return dict(team=team, map=map_name, side=side, buy=buy, n=self.n,
                    observed=self.observed, op=self.op, agents=self.holders, starts=self.starts,
                    heat=heat, missing=self.missing, sources=self.sources)


class Cube:
    def __init__(self):
        self.teams = {}
        self.rows = defaultdict(Cohort)

    def add(self, item):
        self.teams[item["team"]] = item["name"]
        key = tuple(item[k] for k in ("team", "map", "side", "buy"))
        self.rows[key].add(item)

    def export(self):
        return [value.export(key) for key, value in sorted(self.rows.items())]


def summarize(rows, team, map_name, side="all", buy="all", group="all"):
    if group not in GROUPS:
        raise ValueError("Unknown utility family")
    counts = Counter()
    n = op = observed = mapped = missing = 0
    for row in rows:
        if row["team"] != team or row["map"] != map_name:
            continue
        if side not in ("all", row["side"]) or buy not in ("all", row["buy"]):
            continue
        n += row["n"]
        op += row["op"]
        observed += row["observed"]
        missing += row.get("missing", {}).get(group, 0)
        for cell, hits, events, _ in row["heat"].get(group, []):
            mapped += events
            counts[cell] += hits
    return dict(n=n, cells=counts, op=op, observed=observed, op_ci=wilson(op, observed),
                mapped=mapped, missing=missing)


def anti_strat(profile, self_scout=False):
    """Deterministic review cue. Hits are distinct rounds, never raw event totals."""
    n, cells = profile["n"], profile["cells"]
    if not cells:
        return None
    cell = min(cells, key=lambda i: (-cells[i], int(i)))
    k = cells[cell]
    return dict(cell=label(int(cell)), hits=k, n=n, interval=wilson(k, n), small=n < SMALL,
                cue=("Review alternate cast origins" if self_scout else "Check the replay for repeat setups"))


def compare(scout, own):
    card = anti_strat(scout)
    if not card or not own["n"]:
        return None
    cell = min(scout["cells"], key=lambda i: (-scout["cells"][i], i))
    return dict(cell=card["cell"], own=own["cells"][cell] / own["n"],
                opponent=card["hits"] / card["n"])
