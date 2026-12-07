"""World v2 from the editor export of p5_tapa_world: verified registration rules, new lower-league formats,
2 up / 2 down between Premium and Esiliiga, all first teams in the cup, cup final after the leagues.

Rule identifiers were read back from editor exports after choosing them in the UI (2026-12-07).
Usage: py -3 -I build_v2.py EXPORT.xml OUT.xml
"""
import copy
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from fm26wb.estonia.estonia_base import Base  # noqa: E402
from fm26wb.ruleset import comp_id, items, kid, val  # noqa: E402

PL, EL, ELB, II = "7681558", "7681559", "47073317", "47016893"
IIB, III, IV = "1976185459289472274", "3790821476995546389", "3829410091702795546"
IIB_A, IIB_B = "2479447144096709907", "3623827698213567764"
III_A, III_B, III_C, III_D = ("3747929133259013398", "1819668965463276823", "743910830411463960", "1915336321144831257")
IV_A, IV_B = "1600750148764155163", "3637796525293026588"
CUP = "7681867"
OFFSET = 24880  # rules competition id - database unique id for competitions created by the mod
MOVES = {III_C: III_A, III_D: III_B, IV_A: IV, IV_B: IV}
REMOVED = list(MOVES)


def db_uid(cid):
    return str(int(cid) - OFFSET)


def dbid(cid):
    return str(int(db_uid(cid)) & 0xFFFFFFFF)


def set_(e, key, value, tag="integer"):
    c = kid(e, key)
    if c is None:
        c = ET.SubElement(e, tag, {"id": key})
    c.set("value", str(value))


def drop(parent, child):
    if child is not None:
        parent.remove(child)


def movement(stage, key, places, comp, **extra):
    drop(stage, kid(stage, key))
    e = ET.SubElement(stage, "record", {"id": key})
    for name, value in (("number_places", places), ("min_places", places), ("max_places", places), *extra.items()):
        set_(e, name, value)
    ET.SubElement(e, "large" if int(comp) > 2**31 else "integer", {"id": "competition", "value": comp})


def rule(type_, compare, value):
    r = ET.Element("record")
    ET.SubElement(r, "string", {"id": "type", "value": type_})
    ET.SubElement(r, "string", {"id": "compare_type", "value": compare})
    ET.SubElement(r, "integer", {"id": "value", "value": str(value)})
    return r


def registration(base):
    holder = kid(base.nation, "fixture_rules")
    by_comp = {}
    for e in list(holder):
        by_comp.setdefault(comp_id(e), []).append(e)
    for cid, entries in by_comp.items():
        for extra in entries[:-1]:  # the mod's second set is the one without foreigner limits
            holder.remove(extra)
        entry = entries[-1]
        rules = kid(entry, "squad_selection_rules")
        for old in list(rules):
            rules.remove(old)
        rules.append(rule("max_squad_size", "less_than", 30))
        if cid in (PL, EL, ELB):
            rules.append(rule("all_foreign_players_in_starting_11", "less_than", 8))
            rules.append(rule("all_foreign_players_in_11", "less_than", 8))
            rules.append(rule("homegrown_players_15_21_from_nation", "more_than", 10))
        drop(entry, kid(entry, "squad_selection_eligibility_new"))
        eligibility = ET.SubElement(entry, "list", {"id": "squad_selection_eligibility_new"})
        ET.SubElement(eligibility, "string", {"value": "under_21_players_are_always_selected"})
    for group in ("league_comps", "cup_comps"):  # stale foreigner limits of the mod's Basic Rules
        for comp in items(kid(base.root, "rule_group"), group):
            for key in ("match_fixture_rules", "squad_fixture_rules"):
                drop(comp, kid(comp, key))


def formats(base):
    files = kid(base.root, "files")
    # IV: the parent competition becomes the single division, using the group's league stage
    parent, donor = base.comps[IV], base.comps[IV_B]
    for key in ("child_competitions", "sub_league_table"):
        drop(parent, kid(parent, key))
    set_(parent, "file_type", "comp", "string")
    for key in ("stages", "valid_years"):
        if kid(donor, key) is not None:
            parent.append(copy.deepcopy(kid(donor, key)))
    for cid in REMOVED:
        files.remove(base.comps[cid])
    children = kid(base.comps[III], "child_competitions")
    for c in list(children):
        if c.get("value") in (db_uid(III_C), db_uid(III_D)):
            children.remove(c)

    required = kid(base.nation, "required_teams")
    for e in list(required):
        if comp_id(e) in REMOVED:
            required.remove(e)
    sizes = {II: (16, 16), IIB_A: (14, 15), IIB_B: (14, 15), III_A: (15, 16), III_B: (15, 16), IV: (15, 15)}
    found = set()
    for e in required:
        cid = comp_id(e)
        if cid in sizes:
            lo, hi = sizes[cid]
            set_(e, "minimum_number_teams", lo)
            set_(e, "maximum_number_teams", hi)
            set_(e, "first_year_backup_teams", lo)
            found.add(cid)
    if IV not in found:
        e = copy.deepcopy(next(r for r in required if comp_id(r) == II))
        kid(e, "competition").set("value", IV)
        kid(e, "competition").tag = "large"
        for key in ("minimum_number_teams", "maximum_number_teams", "first_year_backup_teams"):
            set_(e, key, 15)
        required.append(e)
    for level in kid(base.nation, "division_levels"):
        if comp_id(level) == III:
            set_(level, "number_child_competitions", 2)
        if comp_id(level) == IV:
            drop(level, kid(level, "number_child_competitions"))

    def stage(cid):
        return next(s for s in items(base.comps[cid], "stages") if val(s, "type") == "league")

    for cid, (lo, hi) in sizes.items():
        s = stage(cid)
        for key in ("number_teams", "minimum_number_teams", "maximum_number_teams"):
            drop(s, kid(s, key))
        if lo == hi:
            set_(s, "number_teams", lo)
        else:
            set_(s, "minimum_number_teams", lo)
            set_(s, "maximum_number_teams", hi)
        set_(s, "number_rounds", 2)
    for cid, (lo, hi) in sizes.items():  # the editor takes the real limits from valid_years
        for entry in items(base.comps[cid], "valid_years"):
            for e in entry.iter("record"):
                if kid(e, "minimum_number_teams") is not None or kid(e, "maximum_number_teams") is not None:
                    set_(e, "minimum_number_teams", lo)
                    set_(e, "maximum_number_teams", hi)
    movement(stage(PL), "relegation", 2, EL)
    movement(stage(EL), "promotion", 2, PL)
    for cid in (III_A, III_B):
        movement(stage(cid), "promotion", 2, IIB, min_places_for_parent_comp=4)
        movement(stage(cid), "relegation", 1, IV, min_places_for_child_comps=2, max_places_for_child_comps=2)
    drop(stage(IV), kid(stage(IV), "relegation"))
    movement(stage(IV), "promotion", 2, III)
    # Basic Rules keep their own team limits per group and the editor still enforces them
    limits = {II: (16, 16), IIB: (14, 15), III: (15, 16), IV: (15, 15)}
    for comp in items(kid(base.root, "rule_group"), "league_comps"):
        if val(comp, "competition") in limits:
            lo, hi = limits[val(comp, "competition")]
            set_(comp, "minimum_number_teams", lo)
            set_(comp, "maximum_number_teams", hi)


def membership(base):
    moved = {}
    for r in base.db:
        if r.prop in ("Cdvi", "C2dv", "C3dv", "C4dv"):
            ref = kid(r.new, "competition")
            if ref is not None and ref.get("value") in MOVES:
                target = MOVES[ref.get("value")]
                ref.set("value", target)
                set_(r.new, "DBID", dbid(target))
                moved[target] = moved.get(target, 0) + 1
    # one reserve team leaves II liiga (17 teams, 16 places): FC Tallinn's, the lowest reputation there
    tallinn = str(2000085398 * 4294967297)
    hits = [r for r in base.db if r.uid == tallinn and r.prop == "C2dv" and val(r.new, "DBID") == II]
    if len(hits) != 1:
        raise SystemExit(f"expected one FC Tallinn reserve record, found {len(hits)}")
    kid(hits[0].new, "competition").set("value", IIB_A)
    set_(hits[0].new, "DBID", dbid(IIB_A))
    holder = kid(base.root, "db_changes")
    dead = {db_uid(c) for c in REMOVED}
    removed = [r for r in base.db if r.uid in dead]
    removed += [r for r in base.db if r not in removed and r.new is not None and val(r.new, "db_unique_id") in dead]
    for r in removed:
        holder.remove(r.e)
    basic = kid(base.root, "rule_group")
    gone = set(REMOVED) | dead
    for comp in items(basic, "league_comps"):
        children = kid(comp, "child_competitions")
        if children is not None:
            for child in list(children):
                if any(x.get("value") in gone for x in child.iter()):
                    children.remove(child)
    return moved, len(removed)


def cup(base):
    f = base.comps[CUP]
    stage = items(f, "stages")[0]
    teams = kid(stage, "teams")
    for e in list(teams):
        cid = comp_id(e)
        if cid in (III_C, III_D, IV_A):
            teams.remove(e)
            continue
        if cid == IV_B:
            kid(e, "competition").set("value", IV)
        drop(e, kid(e, "maximum_number_teams"))
    set_(stage, "maximum_number_teams", 83)
    first, second, third = items(stage, "rounds")[:3]
    set_(first, "number_teams", 38)
    set_(first, "number_extra_teams", 38)
    set_(second, "number_teams", 64)
    set_(second, "number_extra_teams", 45)
    set_(first, "number_matches", 19)
    set_(second, "number_matches", 32)
    set_(third, "number_extra_teams", 0)  # 38 + 45 = all 83 first teams
    final = next(d for d in items(f, "fixture_dates") if val(d, "main_stage_name") == "20")
    set_(final, "day_of_week", "sat", "string")
    set_(final, "day_of_month", 26)

    for comp in items(kid(base.root, "rule_group"), "cup_comps"):
        if comp_id(comp) == CUP:
            drop(comp, kid(comp, "teams"))


def main(src, out):
    base = Base(src)
    registration(base)
    formats(base)
    moved, removed = membership(base)
    cup(base)
    print("teams moved:", moved, "| db records of removed groups:", removed)
    print("verification marks removed:", base.strip_verification())
    base.write(out)
    text = Path(out).read_text(encoding="utf-8")
    for cid in REMOVED:
        for ref in (cid, db_uid(cid)):
            if f'"{ref}"' in text:
                print("WARNING leftover reference", cid, ref, text.count(f'"{ref}"'))


if __name__ == "__main__":
    main(*sys.argv[1:3])
