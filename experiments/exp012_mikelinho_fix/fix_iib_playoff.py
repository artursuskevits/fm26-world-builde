"""Fix for mikelinho 1-7: Test Rules fails on the II liiga B relegation playoff (2 of 3 teams found).

Removes the II B / III liiga promotion playoff, so movement is direct: 4 down from II B, 4 group winners up from III
(EJL: III liiga group winners are promoted directly). Usage: py -3 -I fix_iib_playoff.py EXPORT.xml OUT.xml
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from fm26wb.estonia.estonia_base import Base  # noqa: E402
from fm26wb.ruleset import comp_id, items, kid, val  # noqa: E402


def remove_child(parent, key):
    child = kid(parent, key)
    if child is not None:
        parent.remove(child)
    return child is not None


def drop_stage(base, cid, stage_id):
    stages = kid(base.comps[cid], "stages")
    for s in list(stages):
        if val(s, "id") == stage_id:
            stages.remove(s)
            return
    raise SystemExit(f"stage {stage_id} not found in {cid}")


def groups_of(base, parent_cid):
    """Group files follow their parent file and share its level."""
    level = val(base.comps[parent_cid], "level")
    return [c for c, f in base.comps.items()
            if c != parent_cid and val(f, "type") == "division" and val(f, "level") == level]


def main(src, out):
    base = Base(src)
    divs = base.divisions()
    iib, iii = divs[4], divs[5]
    drop_stage(base, iib, "rlpl")
    drop_stage(base, iii, "prpl")
    for cid in groups_of(base, iib):
        league = base.league_stage(cid)
        assert remove_child(league, "bottom_playoff")
        remove_child(league, "fate_actions")
        relegation = kid(league, "relegation")
        kid(relegation, "max_places_for_child_comps").set("value", "4")
    for cid in groups_of(base, iii):
        assert remove_child(base.league_stage(cid), "top_playoff")
    print("verification marks removed:", base.strip_verification())
    base.write(out)
    print("II B groups:", len(groups_of(base, iib)), "III groups:", len(groups_of(base, iii)))


if __name__ == "__main__":
    main(*sys.argv[1:3])
