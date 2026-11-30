"""exp007: locate squad_selection_rules 'max_squad_size' entries in an Advanced Rules export and (optionally) change exactly one value.

Usage:  locate_and_modify.py SRC.xml                         -> list all max_squad_size rule entries
        locate_and_modify.py SRC.xml DST.xml OLD NEW         -> change the FIRST entry of group PREM from OLD to NEW (text edit, 1 line)
"""
import re
import sys
import xml.etree.ElementTree as ET

src = sys.argv[1]
root = ET.parse(src).getroot()
files = root.find("list[@id='files']")
hits = []
for fi, f in enumerate(files):
    d = {c.get("id"): c for c in f}
    for grp in f.iter("record"):
        name = next((c.get("value") for c in grp if c.get("id") == "name"), None)
        rules = next((c for c in grp if c.get("id") == "squad_selection_rules"), None)
        if rules is None:
            continue
        for ri, r in enumerate(rules):
            rd = {c.get("id"): c.get("value") for c in r}
            if rd.get("type") == "max_squad_size":
                hits.append((fi, d["file_type"].get("value"), name, ri, rd.get("compare_type"), rd.get("value")))
print(f"{len(hits)} max_squad_size rule entries")
for h in hits:
    print("  file#%d type=%s group=%s rule#%d %s %s" % h)

if len(sys.argv) == 5:
    dst, old, new = sys.argv[2:5]
    text = open(src, "rb").read().decode("utf-8")
    # first max_squad_size entry inside a group named PREM
    pat = r'(<string id="name" value="PREM"/>.*?<string id="type" value="max_squad_size"/>\s*<string id="compare_type" value="[a-z_]+"/>\s*<integer id="value" value=")%s("/>)' % re.escape(old)
    out, n = re.subn(pat, r"\g<1>%s\g<2>" % new, text, count=1, flags=re.S)
    assert n == 1, "pattern not found"
    open(dst, "wb").write(out.encode("utf-8"))
    print("changed 1 value:", old, "->", new, "| bytes", len(text), "->", len(out))
