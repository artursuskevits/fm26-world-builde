"""World v4 on top of p5_world_v3.xml.

- Eesti Karikas: every division entry takes first teams only (fields read from an editor export of
  "Team Type = First Team, No Fall-back"); no per-division limits, so promotions do not matter;
- Tapa founded 2025.
Usage: py -3 -I fix_v4.py p5_world_v3.xml OUT.xml
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from fm26wb.estonia.estonia_base import Base  # noqa: E402
from fm26wb.ruleset import items, kid, val  # noqa: E402

CUP, TAPA, TAPA_STADIUM = "7681867", 2000778311, 2000517811


def fourcc(number):
    return int(number).to_bytes(4, "big").decode("latin-1")


def main(src, out):
    base = Base(src)
    entries = items(items(base.comps[CUP], "stages")[0], "teams")
    assert len(entries) == 9
    for entry in entries:
        assert val(entry, "id") == "get_best_division_teams" and kid(entry, "reserve_type_1") is None
        ET.SubElement(entry, "string", id="reserve_type_1", value="0")
        ET.SubElement(entry, "string", id="use_higher_team_type", value="no_fallback")

    years = []
    for record in kid(base.root, "db_changes"):
        uid = int(val(record, "db_unique_id")) & 0xFFFFFFFF
        if uid not in (TAPA, TAPA_STADIUM):
            continue
        prop = fourcc(val(record, "property"))
        new = kid(record, "new_value")
        print(uid, prop, new.get("value"))
        if uid == TAPA and prop == "Cyfn" and new.get("value") == "2026":
            new.set("value", "2025")
            years.append(record)
    assert len(years) == 1
    print("verification marks removed:", base.strip_verification())
    base.write(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
