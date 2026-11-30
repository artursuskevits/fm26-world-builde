"""Dump db_changes of an FM26 Editor XML export as a readable table (VERIFIED format)."""
import sys, xml.etree.ElementTree as ET

def fourcc(n):
    b = n.to_bytes(4, "big")
    return b.decode("ascii") if all(32 <= c < 127 for c in b) else "?"

def main(path):
    root = ET.parse(path).getroot()
    for i, rec in enumerate(root.find("list[@id='db_changes']")):
        d = {c.get("id"): c for c in rec}
        tbl = d["database_table_type"].get("value")
        uid = int(d["db_unique_id"].get("value"))
        prop = int(d["property"].get("value"))
        nv = d["new_value"]
        val = nv.get("value") if nv.tag != "record" else "<record " + ",".join(f"{c.get('id')}={c.get('value')}" for c in nv) + ">"
        odvl = d["odvl"].get("value") if "odvl" in d else ""
        extra = [k for k in d if k not in ("database_table_type","db_unique_id","property","new_value","version","db_random_id","odvl")]
        print(f"{i:02d} tbl={tbl:>3} uid={uid&0xffffffff:<11} prop={prop:<11} {fourcc(prop)} {nv.tag:<9} new={val!r} old={odvl!r} {extra}")

if __name__ == "__main__":
    main(sys.argv[1])
