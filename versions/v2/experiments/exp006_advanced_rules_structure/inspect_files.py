"""exp006: structure of <list id="files"> (Advanced Rules) in an editor export. Usage: inspect_files.py a6_advanced.xml"""
import sys
import xml.etree.ElementTree as ET
from collections import Counter

root = ET.parse(sys.argv[1]).getroot()
files = root.find("list[@id='files']")
print("files records:", len(files))
types = Counter()
for r in files:
    d = {c.get("id"): c for c in r}
    types[(d["file_type"].get("value"))] += 1
print("file_type counts:", dict(types))
seen = set()
for r in files:
    d = {c.get("id"): c for c in r}
    ft = d["file_type"].get("value")
    name = None
    for key in ("name", "competition", "filename", "xml_file"):
        if key in d and d[key].get("value"):
            name = d[key].get("value")
    if ft in seen:
        continue
    seen.add(ft)
    print(f"\n== first record of file_type={ft} name={name}\n   keys:", [(c.tag, c.get("id")) for c in r][:60])
# keyword hunt across all of files
text = ET.tostring(files, encoding="unicode")
import re
for kw in ("squad_selection", "foreign", "homegrown", "max_squad", "min_squad", "subs_rules", "number_of_subs", "registration", "nationality", "work_permit", "eligib"):
    ids = sorted(set(re.findall(r'id="([a-z_0-9]*%s[a-z_0-9]*)"' % kw, text)))
    vals = sorted(set(re.findall(r'value="([a-z_0-9]*%s[a-z_0-9]*)"' % kw, text)))
    print(f"\n[{kw}] ids: {ids[:12]}\n        values: {vals[:12]}")
