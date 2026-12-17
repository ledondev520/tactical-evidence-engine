"""Stream one series. Retain only the state needed to measure completed rounds."""
from math import floor, isfinite

SIZE = 10
SETUP = {"trapwire", "alarmbot", "alarm-bot", "barrier-orb", "rendezvous",
         "trademark", "turret", "shear", "spycam", "sonic-sensor"}
SMOKE = {"dark-cover", "ruse", "cloudburst", "sky-smoke", "poison-cloud",
         "toxic-screen", "nebula", "high-tide", "cascade", "cove"}
RECON = {"recon-bolt", "owl-drone", "haunt", "prowler", "guiding-light",
         "trailblazer", "zero-point", "dizzy", "seekers"}


def family(name):
    for label, members in (("setup", SETUP), ("smoke", SMOKE), ("recon", RECON)):
        if name in members:
            return label
    return "other"


def number(x):
    return type(x) in (int, float) and isfinite(x)


def voxel(position, bounds):
    """Top row = maximum y. Z is an independent two-metre elevation bin."""
    try:
        xy = []
        for axis in ("x", "y"):
            v = position[axis]
            low, high = bounds["min"][axis], bounds["max"][axis]
            if not all(map(number, (v, low, high))) or not low <= v <= high or low == high:
                return None
            xy.append(min(SIZE - 1, floor(SIZE * (v - low) / (high - low))))
        z = position.get("z")
        return (SIZE - 1 - xy[1]) * SIZE + xy[0], floor(z / 200) if number(z) else None
    except (TypeError, KeyError):
        return None


def locate(event, extra, game_id, bounds):
    """Use only a matching cast and a trustworthy position. Never infer a landing."""
    actor = event["actor"]
    if (extra and extra.get("game_id") == game_id and extra.get("player_id") == actor["id"]
            and extra.get("grid_event_id") == event["id"] and extra.get("in_grid") is True):
        if extra.get("quality") == "ok":
            cell = voxel((extra.get("interpolated") or {}).get("position"), bounds)
            if cell:
                return cell, "interpolated"
        frames = [extra.get(key) or {} for key in ("frame_before", "frame_after")]
        close = [f for f in frames if number(f.get("offset_ms")) and abs(f["offset_ms"]) <= 500]
        for frame in sorted(close, key=lambda f: abs(f["offset_ms"])):
            cell = voxel(frame.get("position"), bounds)
            if cell:
                return cell, "nearby"
    pos = ((actor.get("state") or {}).get("game") or {}).get("position")
    cell = voxel(pos, bounds)
    return ((cell[0], None), "feed") if cell else (None, "missing")


def merge(state, patch):
    """Merge keyed entities by ID. Scalars and unkeyed arrays replace old values."""
    for key, value in patch.items():
        if isinstance(value, dict):
            if not isinstance(state.get(key), dict):
                state[key] = {}
            merge(state[key], value)
        elif isinstance(value, list) and value and all(isinstance(x, dict) and "id" in x for x in value):
            existing = {x["id"]: x for x in state.get(key) or []}
            for x in value:
                merge(existing.setdefault(x["id"], {}), x)
            state[key] = list(existing.values())
        else:
            state[key] = value
    return state


def economy(value):
    if not number(value) or value < 0:
        return "unknown"
    return "eco" if value < 10000 else "light" if value < 20000 else "full"


def project(game):
    """Ignore unrelated, deeply nested damage, objective and segment history."""
    out = {k: game[k] for k in ("id", "map") if k in game}
    if "teams" in game:
        out["teams"] = []
        for t in game["teams"]:
            team = {k: t[k] for k in ("id", "name", "side", "loadoutValue") if k in t}
            if "players" in t:
                team["players"] = [
                    {k: player[k] for k in ("id", "character", "inventory", "position") if k in player}
                    for player in t["players"]]
            out["teams"].append(team)
    return out


def snapshot(game):
    """Take the freeze-end observation once, before in-round pickups or deaths."""
    result = {}
    for team in game.get("teams", []):
        players = team.get("players") or []
        observed = len(players) == 5
        holders = []
        for p in players:
            items = (p.get("inventory") or {}).get("items")
            if not isinstance(items, list):
                observed = False
                continue
            for item in items:
                if item.get("id") == "operator":
                    if not number(item.get("quantity")):
                        observed = False
                    elif item["quantity"] > 0:
                        holders.append(((p.get("character") or {}).get("name") or "unknown",
                                        voxel(p.get("position"), game["map"].get("bounds"))))
        result[team["id"]] = {
            "team": team["id"], "name": team.get("name") or team["id"],
            "map": game["map"]["name"], "side": team.get("side") or "unknown",
            "buy": economy(team.get("loadoutValue")),
            "holders": holders if observed else None, "casts": [],
        }
    return result


def stream_series(envelopes, supplements, series_id, eligible, audit):
    """eligible is a set of (session number, game ID) from final metadata."""
    lookup = {}
    for row in supplements:
        if row.get("series_id") == series_id and row.get("in_grid") and row.get("grid_event_id"):
            lookup[row["grid_event_id"]] = row
        else:
            audit["unlinked_supplements"] += 1
    session = 0
    current = None
    state, rounds = {}, {}
    last = 0
    for env in envelopes:
        if env["seriesId"] != series_id:
            raise ValueError("Feed series mismatch")
        seq = env["sequenceNumber"]
        if any(e["type"] == "grid-started-feed" for e in env["events"]):
            session += 1
            state, current, last = {}, None, 0
        if not session or seq <= last:
            raise ValueError("Missing session or non-increasing sequence")
        last = seq
        for e in env["events"]:
            kind = e["type"]
            target = e.get("target") or {}
            actor = e.get("actor") or {}
            if kind == "series-!started-game":
                gid = target["id"]
                state.pop(gid, None)
                rounds = {k: v for k, v in rounds.items() if k[:2] != (session, gid)}
                current = None
                audit["game_rollbacks"] += 1
                continue
            if kind in ("game-started-round", "game-!started-round"):
                key = (session, actor["id"], target["id"])
                if kind == "game-!started-round":
                    rounds.pop(key, None)
                    current = None
                    audit["round_rollbacks"] += 1
                    continue
                current = key if key[:2] in eligible else None
                if current:
                    rounds[current] = {"casts": {}, "teams": {}, "ended": False}
            if kind == "game-!ended-round":
                current = (session, actor["id"], target["id"])
                if current not in rounds:
                    current = None
                else:
                    rounds[current]["ended"] = False
            if current is None:
                continue
            gid = current[1]
            rec = rounds[current]
            # Project only the game fields the pipeline consumes. An omitted patch
            # never erases the current game. A full snapshot replaces it.
            patch = next((g for g in (e.get("seriesState") or {}).get("games", [])
                          if g["id"] == gid), None)
            if patch:
                patch = project(patch)
                if e.get("includesFullState"):
                    state[gid] = patch
                else:
                    merge(state.setdefault(gid, {}), patch)
            game = state.get(gid, {})
            if kind == "round-ended-freezetime" and actor["id"] == current[2]:
                # Do not interpret a stale inventory from round start as freeze-end.
                if e.get("includesFullState") and patch and game.get("map"):
                    rec["teams"] = snapshot(game)
                else:
                    audit["incomplete_freeze"] += 1
            elif kind in ("round-!ended-freezetime", "round-!started-freezetime"):
                rec["teams"] = {}
            elif kind == "player-used-ability":
                team_id = (actor.get("state") or {}).get("teamId")
                if team_id is None:
                    team_id = next((t["id"] for t in game.get("teams", [])
                                    if any(p["id"] == actor["id"] for p in t.get("players", []))), None)
                bounds = (game.get("map") or {}).get("bounds")
                point, source = locate(e, lookup.get(e["id"]), gid, bounds)
                rec["casts"][e["id"]] = (team_id, family(target.get("id")), point, source)
            elif kind == "player-!used-ability":
                # No reliable inverse ID on every correction. Exclude the round.
                rec["ambiguous"] = True
                audit["ambiguous_rollbacks"] += 1
            elif kind == "game-ended-round" and current[1:] == (actor["id"], target["id"]):
                rec["ended"] = True
                current = None
    counted = set()
    for key, rec in rounds.items():
        if not rec["ended"] or rec.get("ambiguous") or len(rec["teams"]) != 2:
            audit["excluded_rounds"] += 1
            continue
        counted.add(key[:2])
        for team_id, group, point, source in rec["casts"].values():
            if team_id not in rec["teams"]:
                audit["unknown_team_casts"] += 1
                continue
            audit[source] += 1
            rec["teams"][team_id]["casts"].append((group, point, source))
        audit["rounds"] += 1
        yield from rec["teams"].values()
    audit["games"] += len(counted)
    audit["eligible_games_unseen"] += len(eligible - counted)
