"""Add JK Tapa Podrad (club + stadium only, no people) to a mikelinho-based export, group IV liiga B.

Values come from the three real IV liiga B clubs in db 26.2.0 (reputation / balance GBP / training):
FC Wise 500/8642/3, Tallinna Olympic 250/17284/1, Tallinna Wolves 350/5185/2.
Reputation = group minimum, balance = group median, facilities = 1; budgets left to the game, as for those clubs.
Usage: py -3 -I add_tapa.py EXPORT.xml OUT.xml
"""
import copy
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from fm26wb import world  # noqa: E402
from fm26wb.estonia.estonia_base import Base  # noqa: E402
from fm26wb.ruleset import kid, val  # noqa: E402

NATION, CITY_TAPA = 766, 31000294
GROUP_COMP, GROUP_DBID = 3637796525293026588, 2000509932  # IV liiga B, as the mod's own Cdvi records
CFG = {
    "format": {"version": 3733, "rule_group_version": 1639, "db_version": "2620"},
    "currency": {"input": "GBP", "eur_per_gbp": 1.157, "stored": "GBP"},
    "objects": [
        {"key": "arena", "table": "stadium", "unique_id": 2000517811, "random_id": 618373477,
         "props": {"name": "Tapa linnastaadion", "capacity": 500, "seating_capacity": 100, "city": {"db_id": CITY_TAPA}}},
        {"key": "club", "table": "club", "unique_id": 2000778311, "random_id": 867550691,
         "props": {"name": "JK Tapa Põdrad", "short_name": "Tapa Põdrad", "six_letter_name": "Põdrad",
                   "three_letter_name": "TAP", "nation": {"db_id": NATION}, "city": {"db_id": CITY_TAPA},
                   "stadium": "@arena", "year_founded": 2026, "reputation": 250, "balance": 8642,
                   "training_facilities": 1, "youth_facilities": 1, "youth_coaching": 1,
                   "youth_recruitment": 1, "youth_importance": 1}},
    ],
}


def main(src, out):
    base = Base(src)
    known = copy.deepcopy(world.KNOWN)
    known["nation"][str(NATION)] = "Estonia"
    known["city"][str(CITY_TAPA)] = "Tapa"
    errors = world.validate(CFG, known=known)
    if errors:
        raise SystemExit("; ".join(errors))
    club_uid = world.full_uid(CFG["objects"][1])
    holder = kid(base.root, "db_changes")
    if any(val(r, "db_unique_id") == str(club_uid) for r in holder):
        raise SystemExit("club is already in this file")

    writer = world.Writer(CFG["format"]["version"], seed=867550691)
    writer.record(3, club_uid, world.fourcc("Cdvi"),
                  f'\t\t\t<record id="new_value">\n\t\t\t\t<large id="competition" value="{GROUP_COMP}"/>\n'
                  f'\t\t\t\t<integer id="DBID" value="{GROUP_DBID}"/>\n\t\t\t</record>', '\t\t\t<null id="odvl"/>')
    writer.record(3, club_uid, world.fourcc("Cprs"), '\t\t\t<integer id="new_value" value="3"/>',
                  '\t\t\t<integer id="odvl" value="2"/>')

    records = list(kid(ET.fromstring(world.build(CFG, known=known)), "db_changes"))
    records += [ET.fromstring(x) for x in writer.out]
    used = {val(r, "db_random_id") for r in holder}
    if any(val(r, "db_random_id") in used for r in records):
        raise SystemExit("db_random_id collision")
    for r in records:
        holder.append(r)
    base.write(out)
    print("records added:", len(records))


if __name__ == "__main__":
    main(*sys.argv[1:3])
