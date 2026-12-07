"""World v3 on top of p5_world_v2d.xml, after reading the real team lists in the editor (FM26 database).

- one division record per team (the last one wins, as in the editor), keeping the first record's old value;
- Laagri 3: drop the record that sends it to IV liiga (the editor shows the team without a division);
- FC Tallinn reserve back to II liiga (II had 15 of 16);
- Tapa and stadium records tagged with the same record version as the rest of the file;
- cup sized for 82 first teams.
Usage: py -3 -I fix_v3.py p5_world_v2d.xml OUT.xml
"""
import copy
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from fm26wb.estonia.estonia_base import Base  # noqa: E402
from fm26wb.ruleset import items, kid, val  # noqa: E402

DIVISION_PROPS = ("Cdvi", "C2dv", "C3dv", "C4dv")
LAAGRI, FC_TALLINN = 2000085394, 2000085398
II, II_LARGE, CUP = "47016893", "201936017841548221", "7681867"


def main(src, out):
    base = Base(src)
    holder = kid(base.root, "db_changes")
    groups = {}
    for r in base.db:
        if r.prop in DIVISION_PROPS:
            groups.setdefault((int(r.uid) & 0xFFFFFFFF, r.prop), []).append(r)

    for r in groups.pop((LAAGRI, "C3dv")):
        holder.remove(r.e)
    removed = 0
    for records in groups.values():
        first, last = records[0], records[-1]
        if first is last:
            continue
        old = kid(last.e, "odvl")
        position = list(last.e).index(old)
        last.e.remove(old)
        last.e.insert(position, copy.deepcopy(kid(first.e, "odvl")))
        for r in records[:-1]:
            holder.remove(r.e)
            removed += 1

    (tallinn,) = groups[(FC_TALLINN, "C2dv")]
    kid(tallinn.new, "competition").set("value", II_LARGE)
    kid(tallinn.new, "DBID").set("value", II)

    retagged = 0
    for record in holder:
        version = kid(record, "version")
        if version is not None and version.get("value") == "3733":
            version.set("value", "3721")
            retagged += 1

    stage = items(base.comps[CUP], "stages")[0]
    kid(stage, "maximum_number_teams").set("value", "82")
    first_round, second_round = items(stage, "rounds")[:2]
    for key, value in (("number_teams", 36), ("number_extra_teams", 36), ("number_matches", 18)):
        kid(first_round, key).set("value", str(value))
    assert val(second_round, "number_teams") == "64"
    kid(second_round, "number_extra_teams").set("value", "46")

    print("duplicates removed:", removed, "| records retagged:", retagged)
    print("verification marks removed:", base.strip_verification())
    base.write(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
