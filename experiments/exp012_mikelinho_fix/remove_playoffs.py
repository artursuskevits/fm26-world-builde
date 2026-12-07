"""Variant 2 of the mikelinho fix: remove every promotion/relegation playoff, keep direct movement.

Test Rules failed on two different playoff stages (II liiga B, then Esiliiga). Direct places already balance on all levels.
Usage: py -3 -I remove_playoffs.py EXPORT.xml OUT.xml
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from fm26wb.estonia.estonia_base import Base  # noqa: E402
from fm26wb.ruleset import items, kid, val  # noqa: E402


def link_iii_iv(base):
    """Editor error "III liiga D: 1 relegated, IV liiga 0 promoted": III C/D and IV A/B point at single groups.
    Point them at the parent competitions, as II liiga B <-> III liiga already does."""
    iii, iv = base.divisions()[5], base.divisions()[6]

    def groups(parent):
        level = val(base.comps[parent], "level")
        return [c for c, f in base.comps.items() if c != parent and val(f, "level") == level and val(f, "type") == "division"]

    def retarget(movement, parent, values):
        ref = kid(movement, "competition")
        assert ref is not None and ref.get("value") is not None
        ref.set("value", parent)
        for key, value in values.items():
            kid(movement, key).set("value", value)

    for cid in groups(iii):
        relegation = kid(base.league_stage(cid), "relegation")
        if relegation is not None:
            retarget(relegation, iv, {"min_places_for_child_comps": "2", "max_places_for_child_comps": "2"})
    for cid in groups(iv):
        retarget(kid(base.league_stage(cid), "promotion"), iii, {"min_places_for_parent_comp": "2"})


def main(src, out):
    base = Base(src)
    stages_removed = keys_removed = 0
    for cid, f in base.comps.items():
        if val(f, "type") != "division":
            continue
        stages = kid(f, "stages")
        for s in list(items(f, "stages")):
            if val(s, "id") in ("rlpl", "prpl"):
                stages.remove(s)
                stages_removed += 1
                continue
            for key in ("top_playoff", "bottom_playoff", "fate_actions"):
                child = kid(s, key)
                if child is not None:
                    s.remove(child)
                    keys_removed += 1
            relegation = kid(s, "relegation")
            limit = kid(relegation, "max_places_for_child_comps")
            if limit is not None:
                limit.set("value", val(relegation, "min_places_for_child_comps"))
        dependency = kid(f, "virtual_stage_dependency")
        if dependency is not None:
            f.remove(dependency)
    link_iii_iv(base)
    print("stages removed:", stages_removed, "stage keys removed:", keys_removed)
    print("verification marks removed:", base.strip_verification())
    base.write(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
