"""Generic reader for Advanced Rules exports of ANY nation/mod: nothing here depends on specific competition ids.

Competitions are found by selector: "level:N", "top", "lowest", "cups", "type:main_cup", "id:123", "name:regex", "all".
"""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

HI = 4294967297  # base-database reference = id * HI


class RuleError(Exception):
    pass


def kid(e, i):
    return None if e is None else next((c for c in e if c.get("id") == i), None)


def val(e, i, default=None):
    c = kid(e, i)
    return default if c is None else c.get("value")


def num(e, i, default=None):
    v = val(e, i)
    return default if v in (None, "") else int(v)


def items(e, i):
    c = kid(e, i)
    return [] if c is None else list(c)


def fourcc(n):
    try:
        return int(n).to_bytes(4, "big").decode("ascii")
    except (ValueError, OverflowError, UnicodeDecodeError, TypeError):
        return str(n)


def comp_id(e):
    """A competition reference is either value="N" or a record {competition=full ref, DBID=N}."""
    c = kid(e, "competition")
    if c is None:
        return None
    return c.get("value") if c.get("value") is not None else val(c, "DBID")


class DbRecord:
    def __init__(self, e):
        self.e = e
        self.table, self.uid = val(e, "database_table_type"), val(e, "db_unique_id")
        self.prop = fourcc(val(e, "property"))
        self.new = kid(e, "new_value")
        self.lsop = val(self.new, "lsop") if self.new is not None and len(self.new) else None

    def signature(self):
        """Value without ids that change between exports."""
        def sig(x):
            return (x.tag, x.get("id"), x.get("value"), tuple(sig(c) for c in x))
        return None if self.new is None else sig(self.new)


class RuleSet:
    def __init__(self, path):
        self.path = Path(path)
        if not self.path.is_file():
            raise RuleError(f"file not found: {path}")
        try:
            self.tree = ET.parse(self.path)
        except ET.ParseError as e:
            raise RuleError(f"damaged or incomplete XML: {path}: {e}") from None
        self.root = self.tree.getroot()
        if self.root.tag != "record":
            raise RuleError(f"not an editor export (root <{self.root.tag}>)")
        self.db = [DbRecord(r) for r in items(self.root, "db_changes")]
        self.files = items(self.root, "files")
        self.nations = [f for f in self.files if val(f, "file_type") == "nation"]
        self.comps = {comp_id(f): f for f in self.files if val(f, "file_type") != "nation" and comp_id(f)}

    # ---- structure ----
    @property
    def nation(self):
        if len(self.nations) != 1:
            raise RuleError(f"expected exactly one nation rules file, found {len(self.nations)}")
        return self.nations[0]

    @property
    def nation_id(self):
        return val(self.nation, "nation")

    def divisions(self):
        return [comp_id(r) for r in items(self.nation, "division_levels")]

    def cups(self):
        return [c for c, f in self.comps.items() if "cup" in (val(f, "type") or "")]

    def name(self, cid):
        ref = str(int(cid) * HI)
        names = [r.new.get("value") for r in self.db if r.uid == ref and r.prop == "cnam" and r.new is not None]
        return names[-1] if names else None

    def select(self, selector):
        divs = self.divisions()
        kind, _, arg = selector.partition(":")
        if kind == "all":
            return list(self.comps)
        if kind == "top":
            return divs[:1]
        if kind == "lowest":
            return divs[-1:]
        if kind == "cups":
            return self.cups()
        if kind == "level":
            return divs[int(arg):int(arg) + 1]
        if kind == "type":
            return [c for c, f in self.comps.items() if val(f, "type") == arg]
        if kind == "id":
            return [arg] if arg in self.comps else []
        if kind == "name":
            return [c for c in self.comps if re.search(arg, self.name(c) or "", re.I)]
        raise RuleError(f"unknown selector {selector!r}")

    def one(self, selector):
        found = self.select(selector)
        if len(found) != 1:
            raise RuleError(f"selector {selector!r} matched {len(found)} competitions, need exactly 1")
        return found[0]

    def required(self, cid):
        for r in items(self.nation, "required_teams"):
            if comp_id(r) == cid:
                return num(r, "minimum_number_teams", -1), num(r, "maximum_number_teams", -1)
        return None

    def league_stage(self, cid):
        stages = items(self.comps.get(cid), "stages")
        return next((s for s in stages if val(s, "type") in ("league", "group")), None)

    def format(self, cid):
        """Teams, groups, rounds and movement of a division. Places in grouped stages are per group."""
        s = self.league_stage(cid)
        if s is None:
            return None
        req = self.required(cid) or (-1, -1)
        teams = num(s, "number_teams") or num(s, "minimum_number_teams") or req[0]
        groups = num(s, "number_groups", 1)
        def places(key):
            e = kid(s, key)
            if e is None:
                return 0, None
            return num(e, "number_places", 0) * groups, comp_id(e)
        per_group = -(-teams // groups) if teams and teams > 0 else None
        rounds = num(s, "number_rounds", 1)
        return {"teams": teams, "min_teams": req[0], "max_teams": req[1], "groups": groups, "group_size": per_group,
                "rounds": rounds,
                "matches_per_team": None if not per_group else rounds * (per_group - 1),
                "match_dates": None if not per_group else rounds * (per_group - 1 + per_group % 2),
                "promotion": places("promotion"), "relegation": places("relegation"),
                "top_playoff": places("top_playoff")[0], "bottom_playoff": places("bottom_playoff")[0]}

    def team_list(self, cid):
        """Teams the file itself puts into a competition. complete=True only if the file cleared the list first."""
        ref = str(int(cid) * HI)
        teams, complete = [], False
        for r in self.db:
            if r.uid != ref or r.prop != "ctms":
                continue
            if r.lsop == "3":
                teams, complete = [], True
            elif r.lsop == "0":
                value = kid(r.new, "value")
                if kid(value, "new_value") is not None:  # swap
                    old = val(kid(value, "odvl"), "Ttea")
                    teams = [t for t in teams if t != old] + [val(kid(value, "new_value"), "Ttea")]
                else:
                    teams.append(val(value, "Ttea"))
        return teams, complete

    def is_split_season(self):
        return any(val(kid(self.comps[c], "date_range"), "end_year_offset") == "1"
                   for c in self.divisions() if c in self.comps)

    # ---- readable dump / diff ----
    def dump_lines(self):
        out = []

        def walk(e, path):
            key = f"{path}/{e.get('id') or e.tag}"
            if len(e) == 0:
                out.append(f"{key}={e.get('value', '')}")
                return
            for i, c in enumerate(e):
                walk(c, key if c.get("id") else f"{key}[{i}]")

        for f in self.files:
            walk(f, comp_id(f) if val(f, "file_type") != "nation" else "nation")
        group = kid(self.root, "rule_group")
        if group is not None:
            walk(group, "basic")
        return out
