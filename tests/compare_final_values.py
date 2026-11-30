"""Compare the *effective* (last-write-wins) property values of two editor XML files.

Usage: py -3.14 -I tests/compare_final_values.py generated.xml editor_roundtrip.xml
Used to prove that what the editor re-exports after importing our generated XML equals what we generated.
"""
import sys
import xml.etree.ElementTree as ET


def final_values(path):
    out = {}
    for rec in ET.parse(path).getroot().find("list[@id='db_changes']"):
        d = {c.get("id"): c for c in rec}
        nv = d["new_value"]
        if nv.tag == "record":
            val = tuple((c.get("id"), c.get("value")) for c in nv)
        elif nv.tag == "real":
            continue  # "enable optional field" marker, followed by the real value record
        else:
            val = nv.get("value")
        out[(d["database_table_type"].get("value"), d["db_unique_id"].get("value"), d["property"].get("value"))] = val
    return out


if __name__ == "__main__":
    a, b = final_values(sys.argv[1]), final_values(sys.argv[2])
    bad = 0
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            bad += 1
            print("DIFF", k, "generated=", a.get(k), "roundtrip=", b.get(k))
    print(f"{len(a)} generated props, {len(b)} roundtrip props, {bad} differences")
    sys.exit(1 if bad else 0)
