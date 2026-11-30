"""exp010: programmatically activate an inactive division level in an Advanced Rules export (Finland, level 3 = Second Division, parent comp 145450).
Edits: (1) append the parent competition to nation.division_levels, (2) parent_comp.comp_inactive true -> false.
Usage: activate_level.py SRC.xml DST.xml [parent_comp_id]"""
import sys
import xml.etree.ElementTree as ET

src, dst = sys.argv[1], sys.argv[2]
pid = sys.argv[3] if len(sys.argv) > 3 else "145450"
tree = ET.parse(src)
files = tree.getroot().find("list[@id='files']")
nation = next(f for f in files if next(c for c in f if c.get("id") == "file_type").get("value") == "nation")
parent = next(f for f in files
              if next(c for c in f if c.get("id") == "file_type").get("value") == "parent_comp"
              and any(c.get("id") == "competition" and c.get("value") == pid for c in f))
flag = next(c for c in parent if c.get("id") == "comp_inactive")
assert flag.get("value") == "true", "already active"
flag.set("value", "false")
dl = next(c for c in nation if c.get("id") == "division_levels")
rec = ET.SubElement(dl, "record")
rec.text, rec.tail = "\n\t\t\t\t\t", "\n\t\t\t\t"
large = ET.SubElement(rec, "large", {"id": "competition", "value": pid})
large.tail = "\n\t\t\t\t"
dl[-2].tail = dl[-2].tail  # keep formatting of previous element
tree.write(dst, encoding="utf-8", xml_declaration=False)
print("done: division_levels now", len(dl), "entries; comp_inactive ->", flag.get("value"))
