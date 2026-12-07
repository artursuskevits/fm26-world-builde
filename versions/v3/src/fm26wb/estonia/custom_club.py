"""custom_club: a new club + stadium from JSON, optionally placed into a division of any base.

Only the club and its stadium are created: no players, staff, history or trophies.
A key set to null means "not decided yet" and stops the build; an omitted key keeps the editor default.
Placement ("membership".mode):
  none     club exists, no competition
  slot     add to a division that has a free place        (list-add operation as seen in a third-party export)
  expand   add and raise the division size by one         (HYPOTHESIS: needs Test Rules)
  replace  swap with a named team; it stays in the database (operation VERIFIED earlier in the editor)
"""
import copy
import xml.etree.ElementTree as ET

from .. import world
from ..ruleset import HI, comp_id, items, kid, num, val
from .estonia_base import BuildError

UNSUPPORTED = {"colours": "no colour field seen in any export (home experiment H7)",
               "status": "club professional status (Cprs) values unknown (home experiment H8)",
               "reserve_teams": "creating club teams (CSrs) not verified (home experiment H9)",
               "youth_teams": "creating club teams (CSrs) not verified (home experiment H9)"}


def undecided(node, path=""):
    if isinstance(node, dict):
        return [p for k, v in node.items() if not k.startswith("_") for p in undecided(v, f"{path}.{k}" if path else k)]
    if isinstance(node, list):
        return [p for i, v in enumerate(node) for p in undecided(v, f"{path}[{i}]")]
    return [path] if node is None else []


def _list_add(writer, cid, team_uid):
    value = ('\t\t\t<record id="new_value">\n\t\t\t\t<integer id="lsop" value="0"/>\n\t\t\t\t<record id="value">\n'
             f'\t\t\t\t\t<large id="Ttea" value="{team_uid}"/>\n\t\t\t\t</record>\n\t\t\t</record>')
    writer.record(25, int(cid) * HI, world.fourcc("ctms"), value, None)


def _division_field(writer, club_uid, cid):
    """Club's own division (Cdvi), shape as in third-party exports."""
    value = (f'\t\t\t<record id="new_value">\n\t\t\t\t<large id="competition" value="{int(cid) * HI}"/>\n'
             f'\t\t\t\t<integer id="DBID" value="{cid}"/>\n\t\t\t</record>')
    writer.record(3, club_uid, world.fourcc("Cdvi"), value, '\t\t\t<null id="odvl"/>')


def _expand(base, cid):
    changed = []
    fmt = base.format(cid)
    entries = [r for r in items(base.nation, "required_teams") if comp_id(r) == cid]
    entries += [base.league_stage(cid)]
    entries += [c for c in items(kid(base.root, "rule_group"), "league_comps") if comp_id(c) == cid]
    for e in entries:
        for key in ("number_teams", "minimum_number_teams", "maximum_number_teams", "first_year_backup_teams"):
            if num(e, key) == fmt["teams"]:
                kid(e, key).set("value", str(fmt["teams"] + 1))
                changed.append(key)
            elif key == "maximum_number_teams" and num(e, key, -1) >= 0 and num(e, key) < fmt["teams"] + 1:
                kid(e, key).set("value", str(fmt["teams"] + 1))
                changed.append(key)
    return {"from": fmt["teams"], "to": fmt["teams"] + 1, "groups": fmt["groups"],
            "uneven_groups": (fmt["teams"] + 1) % fmt["groups"] != 0, "fields_changed": len(changed)}


def apply(base, cfg):
    cfg = copy.deepcopy(cfg)
    membership = cfg.pop("membership")
    mode = membership.get("mode")
    for key, why in UNSUPPORTED.items():
        if cfg.get(key) not in (None, False, [], {}):
            raise BuildError(f"{key} is not supported yet: {why}")
        cfg.pop(key, None)
    needed = {"none": [], "slot": ["selector"], "expand": ["selector"], "replace": ["selector", "old_team_id"]}
    gaps = undecided(cfg)
    if mode not in needed:
        gaps.append("membership.mode")
    else:
        gaps += [f"membership.{k}" for k in needed[mode] if membership.get(k) is None]
    if gaps:
        raise BuildError("custom club needs your decisions: " + ", ".join(gaps))
    club = next(o for o in cfg["objects"] if o["table"] == "club")
    club["props"].setdefault("nation", {"db_id": int(base.nation_id)})
    known = copy.deepcopy(world.KNOWN)
    for kind, ids in cfg.get("known_ids", {}).items():
        known[kind] = {**known.get(kind, {}), **ids}
    known["nation"][str(base.nation_id)] = known["nation"].get(str(base.nation_id), "nation of the base file")
    wcfg = {"format": cfg["format"], "currency": cfg["currency"], "objects": cfg["objects"]}
    errors = world.validate(wcfg, known=known)
    if errors:
        raise BuildError("; ".join(errors))

    club_uid = world.full_uid(club)
    for obj in cfg["objects"]:
        for r in base.db:
            if r.uid and (int(r.uid) == world.full_uid(obj) or (r.table == str(world.SCHEMA["tables"][obj["table"]]["table_type"])
                                                              and int(r.uid) & 0xFFFFFFFF == obj["unique_id"])):
                raise BuildError(f"ID CONFLICT: {obj['key']} already used in the baseline (patch applied twice?)")

    report = {"mode": mode, "players_created": 0, "staff_created": 0}
    writer = world.Writer(cfg["format"]["version"], seed=club_uid & 0xFFFFFFFF)
    target = None
    if mode != "none":
        target = base.one(membership["selector"])
        fmt = base.format(target)
        teams, complete = base.team_list(target)
        report["competition"] = target
        if str(club_uid) in teams:
            raise BuildError("club is already in that competition")
        if mode == "slot":
            if complete and len(teams) >= fmt["teams"]:
                raise BuildError(f"no free place: {len(teams)} listed teams for {fmt['teams']} places (use expand or replace)")
            report["free_places_per_file"] = fmt["teams"] - len(teams) if complete else "unknown - check in the editor"
            _list_add(writer, target, club_uid)
        elif mode == "expand":
            report["expansion"] = _expand(base, target)
            if report["expansion"]["uneven_groups"] and not membership.get("allow_uneven_groups"):
                raise BuildError("expansion makes uneven groups; set membership.allow_uneven_groups to accept")
            _list_add(writer, target, club_uid)
        elif mode == "replace":
            wcfg["competition_changes"] = [{"op": "replace_team", "competition_id": int(target),
                                            "old_team_id": membership["old_team_id"], "new_team": "@" + club["key"]}]
            known["competition"][target] = "from base"
            known["team"][str(membership["old_team_id"])] = "given by user"
        _division_field(writer, club_uid, target)

    records = list(kid(ET.fromstring(world.build(wcfg, known=known)), "db_changes"))
    records += [ET.fromstring(x) for x in writer.out]
    holder = kid(base.root, "db_changes")
    if holder is None:
        holder = ET.SubElement(base.root, "list", {"id": "db_changes"})
    used = {val(r, "db_random_id") for r in holder}
    for r in records:
        if val(r, "db_random_id") in used:
            raise BuildError("db_random_id collision with the baseline")
        holder.append(r)
    report["records_added"] = len(records)
    return report
