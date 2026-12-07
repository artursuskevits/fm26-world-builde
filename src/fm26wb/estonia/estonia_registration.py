"""estonia_registration: configurable squad rules per competition selector.

A variant is {"rules": {selector: spec, ...}} with selectors understood by RuleSet ("level:0", "cups", ...).
spec keys (all optional):
  max_squad_size: N
  foreigners:     {"squad": N, "match_squad": N, "xi": N}        maximum
  nation_trained: {"squad": N, "match_squad": N, "xi": N, "u21_match_squad": N}   minimum
  club_trained:   {"match_squad": N, "xi": N}                    minimum
  loans:          {"in_season": N, "from_one_club_same_division": N, "from_all_clubs_same_division": N, "out_in_season": N}
  on_pitch_foreigners, youth_exempt_under: NOT SUPPORTED yet - reported, never silently applied
Whether "less_than N"/"more_than N" include N is a HYPOTHESIS until checked in the editor.
"""
import xml.etree.ElementTree as ET

from ..ruleset import comp_id, items, kid
from .estonia_base import BuildError

# verified = seen in a real editor export; documented = identifier only found in editor.exe strings
TYPES = {
    ("foreigners", "squad"): ("all_foreign_players_in_squad", "documented"),
    ("foreigners", "match_squad"): ("all_foreign_players_in_match_squad", "documented"),
    ("foreigners", "xi"): ("all_foreign_players_in_11", "documented"),
    ("nation_trained", "squad"): ("homegrown_players_from_nation", "documented"),
    ("nation_trained", "match_squad"): ("homegrown_players_from_nation_in_match_squad", "documented"),
    ("nation_trained", "xi"): ("homegrown_players_from_nation_in_11", "verified"),
    ("nation_trained", "u21_match_squad"): ("homegrown_players_0_21_from_nation_in_match_squad", "verified"),
    ("club_trained", "match_squad"): ("homegrown_players_from_club_in_match_squad", "documented"),
    ("club_trained", "xi"): ("homegrown_players_from_club_in_11", "documented"),
}
LOANS = {"in_season": ("max_players_on_loan_in_season", False),
         "out_in_season": ("max_players_out_on_loan_in_season", False),
         "from_one_club_same_division": ("max_players_on_loan_from_a_club_in_same_division", True),
         "from_all_clubs_same_division": ("max_players_on_loan_from_all_clubs_in_same_division", True)}
UNSUPPORTED = {"on_pitch_foreigners": "no rule type for players on the pitch found (xi covers the starting line-up only)",
               "youth_exempt_under": "no 'under-N need not be registered' setting found yet"}


def _record(fields):
    r = ET.Element("record")
    for tag, i, v in fields:
        ET.SubElement(r, tag, {"id": i, "value": str(v)})
    return r


def build_rules(spec, cid=None):
    """-> (list of rule records, unverified type names, unsupported notes)"""
    rules, unverified, unsupported = [], set(), []
    for key, value in spec.items():
        if key.startswith("_"):
            continue
        if key == "max_squad_size":
            rules.append(_record([("string", "type", key), ("string", "compare_type", "less_than"), ("integer", "value", value)]))
        elif key in ("foreigners", "nation_trained", "club_trained"):
            compare = "less_than" if key == "foreigners" else "more_than"
            for scope, n in value.items():
                if (key, scope) not in TYPES:
                    raise BuildError(f"unknown registration setting {key}.{scope}")
                type_, status = TYPES[(key, scope)]
                if status != "verified":
                    unverified.add(type_)
                rules.append(_record([("string", "type", type_), ("string", "compare_type", compare), ("integer", "value", n)]))
        elif key == "loans":
            for name, n in value.items():
                if name not in LOANS:
                    raise BuildError(f"unknown loan setting {name}")
                subtype, needs_comp = LOANS[name]
                rec = _record([("string", "type", "max_players"), ("string", "subtype", subtype), ("integer", "value", n),
                               ("string", "player_type", "any_player")])
                if needs_comp:
                    if cid is None:
                        raise BuildError(f"loan setting {name} needs a division, not a cup")
                    ref = ET.SubElement(rec, "record", {"id": "competition"})
                    ET.SubElement(ref, "unsigned", {"id": "id", "value": "1668246896"})
                    ET.SubElement(ref, "integer", {"id": "competition", "value": str(cid)})
                rules.append(rec)
        elif key in UNSUPPORTED:
            unsupported.append(f"{key}={value}: {UNSUPPORTED[key]}")
        else:
            raise BuildError(f"unknown registration setting {key}")
    return rules, unverified, unsupported


def apply(base, variant):
    entries = {comp_id(e): e for e in items(base.nation, "fixture_rules") if comp_id(e)}
    report = {"changed_entries": 0, "unverified_types": set(), "unsupported": [], "not_covered": [], "selectors_without_match": []}
    done = set()
    for selector, spec in variant["rules"].items():
        targets = base.select(selector)
        if not targets:
            report["selectors_without_match"].append(selector)
        for cid in targets:
            entry = entries.get(cid)
            holder = kid(entry, "squad_selection_rules")
            if holder is None:
                report["not_covered"].append(cid)
                continue
            rules, unverified, unsupported = build_rules(spec, cid if cid in base.divisions() else None)
            for old in list(holder):
                holder.remove(old)
            holder.extend(rules)
            report["changed_entries"] += 1
            report["unverified_types"] |= unverified
            report["unsupported"] += [u for u in unsupported if u not in report["unsupported"]]
            done.add(cid)
    report["not_covered"] += [c for c in entries if c in base.comps and c not in done and c not in report["not_covered"]]
    report["unverified_types"] = sorted(report["unverified_types"])
    return report
