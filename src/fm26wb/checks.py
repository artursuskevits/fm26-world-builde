"""Static checks of a rule set and of two modifications against each other.

These are structural/arithmetical checks. They are NOT the editor's Test Rules and NOT a game test.
Severity: error = internally inconsistent; warn = needs a look; info.
"""
from .ruleset import HI, RuleError, comp_id, items, kid, num, val


def finding(severity, code, text):
    return {"severity": severity, "code": code, "text": text}


def integrity(rs):
    out = []
    divs = rs.divisions()
    known = set(rs.comps)
    if len(set(divs)) != len(divs):
        out.append(finding("error", "dup-level", "a competition appears twice in division_levels"))
    for c in divs:
        if c not in known:
            out.append(finding("error", "missing-comp", f"division {c} has no rules file"))
        elif rs.required(c) is None:
            out.append(finding("warn", "no-required", f"division {c} has no required_teams entry"))
    n_rules = len(items(rs.nation, "fixture_rules"))
    for c, f in rs.comps.items():
        idx = num(f, "fixture_rules_index")
        if idx is not None and idx >= n_rules:
            out.append(finding("error", "bad-rules-index", f"{c}: fixture_rules_index {idx} out of range"))
        for s in items(f, "stages"):
            for key in ("promotion", "relegation"):
                target = comp_id(kid(s, key)) if kid(s, key) is not None else None
                if target and target not in known:
                    out.append(finding("error", "dangling-ref", f"{c}.{key} -> unknown competition {target}"))
            for team in items(s, "teams"):
                target = comp_id(team)
                if target and target not in known:
                    out.append(finding("warn", "external-ref", f"{c} takes teams from {target}, not in this file"))
    ids = [val(r.e, "db_random_id") for r in rs.db if val(r.e, "db_random_id")]
    if len(ids) != len(set(ids)):
        out.append(finding("error", "dup-random-id", "duplicate db_random_id"))
    return out


def pyramid(rs):
    out = []
    formats = [(c, rs.format(c)) for c in rs.divisions() if c in rs.comps]
    for c, f in formats:
        if f is None:
            out.append(finding("warn", "no-league-stage", f"{c}: no league/group stage"))
            continue
        lo, hi = f["min_teams"], f["max_teams"]
        if hi is not None and hi >= 0 and f["teams"] and not lo <= f["teams"] <= hi:
            out.append(finding("error", "team-count", f"{c}: stage {f['teams']} teams outside required {lo}..{hi}"))
        if f["groups"] > 1 and f["teams"] and f["teams"] % f["groups"]:
            out.append(finding("warn", "uneven-groups", f"{c}: {f['teams']} teams do not split into {f['groups']} equal groups"))
        teams, complete = rs.team_list(c)
        if complete and f["teams"] and len(teams) != f["teams"]:
            sev = "error" if len(teams) > max(hi or 0, f["teams"]) else "warn"
            out.append(finding(sev, "slots", f"{c}: file lists {len(teams)} teams for {f['teams']} places"))
        if len(teams) != len(set(teams)):
            out.append(finding("error", "dup-team", f"{c}: a team is listed twice"))
    for (u, fu), (low, fl) in zip(formats, formats[1:]):
        if fu is None or fl is None:
            continue
        down, up = fu["relegation"][0], fl["promotion"][0]
        if down != up:
            out.append(finding("error", "flow", f"{u} relegates {down} but {low} promotes {up}"))
        if fu["bottom_playoff"] and not fl["top_playoff"]:
            out.append(finding("warn", "playoff-pair", f"{u} has a bottom playoff but {low} has no top playoff"))
        if fu["relegation"][1] and fu["relegation"][1] != low:
            out.append(finding("warn", "skip-level", f"{u} relegates to {fu['relegation'][1]}, not the next level {low}"))
    return out


def reserves(rs):
    """Potential reserve-team conflicts. Membership of reserve teams is only partly visible in an export."""
    out = []
    group = kid(rs.root, "rule_group")
    for comp in items(group, "league_comps"):
        if val(comp, "b_teams_cannot_be_promoted") == "false":
            out.append(finding("warn", "b-promotion", f"{comp_id(comp)}: reserve teams are not blocked from promotion"))
    assigned = set()
    for r in rs.db:
        if r.prop == "CSrs" and r.lsop == "1" and val(r.new, "value") == "11":
            assigned.add(r.uid)
    if assigned:
        out.append(finding("info", "reserve-records", f"{len(assigned)} clubs carry a team record of type 11 (probably reserves, unverified)"))
    return out


def audit(rs):
    return integrity(rs) + pyramid(rs) + reserves(rs)


def conflicts(a, b):
    """Overlaps between two exports: same database field, or rules for the same nation/competition."""
    out = []
    index = {}
    for r in a.db:
        index.setdefault((r.table, r.uid, r.prop), []).append(r)
    seen = set()
    for r in b.db:
        key = (r.table, r.uid, r.prop)
        if key not in index or key in seen or r.table == "55":
            continue
        seen.add(key)
        ours = [x.signature() for x in index[key]]
        theirs = [x.signature() for x in b.db if (x.table, x.uid, x.prop) == key]
        ops = {x.lsop for x in index[key]} | {x.lsop for x in b.db if (x.table, x.uid, x.prop) == key}
        if ours == theirs:
            out.append(finding("info", "same-change", f"table {r.table} object {r.uid} field {r.prop}: identical in both"))
        elif "3" in ops or "2" in ops:
            out.append(finding("warn", "order-dependent", f"table {r.table} object {r.uid} list {r.prop}: cleared/removed vs added, load order decides"))
        elif ops <= {"0"}:
            out.append(finding("info", "list-merge", f"table {r.table} object {r.uid} list {r.prop}: both add items"))
        else:
            out.append(finding("error", "field-conflict", f"table {r.table} object {r.uid} field {r.prop}: different values"))

    def scopes(rs):
        return {("nation", val(f, "nation")) if val(f, "file_type") == "nation" else ("comp", comp_id(f)) for f in rs.files}

    for kind, ident in sorted(scopes(a) & scopes(b), key=str):
        out.append(finding("error", "rules-conflict", f"both files carry {kind} rules for {ident}"))
    return out


def base_ref(cid):
    if not str(cid).isdigit():
        raise RuleError(f"not a competition id: {cid}")
    return int(cid) * HI
