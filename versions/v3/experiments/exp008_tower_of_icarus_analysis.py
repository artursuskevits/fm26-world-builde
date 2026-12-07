"""exp008: structural summary of a Tower-of-Icarus-style export (research only, input not redistributed)."""
import sys, collections
sys.path.insert(0, "src")
from fm26wb import xmlmodel as X
import xml.etree.ElementTree as ET
e = X.parse(sys.argv[1]); st = X.effective_state(e)
print("records:", len(e.records), "| created objects by table:", collections.Counter(t for t, _ in st.created))
c = collections.Counter((r.table, X.fourcc(r.prop), "listop" if r.list_op() is not None else "set") for r in e.records)
for k, n in c.most_common(14): print("  ", k, n)
root = ET.parse(sys.argv[1]).getroot()
files = root.find("list[@id='files']")
print("files:", [(next(ch.get('value') for ch in f if ch.get('id') == 'file_type'),) for f in files])
coms = root.find("list[@id='Coms']")
print("Coms records:", len(coms) if coms is not None else None, [c.tag + ':' + str(c.get('id')) for c in (list(coms)[0] if coms is not None and len(coms) else [])][:12])
# swiss / rules vocabulary inside files
txt = ET.tostring(files, encoding="unicode")
import re
for kw in ("swiss", "stage_type", "squad_selection_rules", "max_squad_size", "foreign", "subs_rules", "promotion_places", "relegation_places", "team_pool", "league_fixtures"):
    print(f"  {kw}: {len(re.findall(kw, txt))} occurrences")
print("stage types:", collections.Counter(re.findall(r'<string id="type" value="([a-z_]+)"', txt)).most_common(12))
