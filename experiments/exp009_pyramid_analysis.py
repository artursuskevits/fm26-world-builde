"""exp009: summarise the competition architecture inside an Advanced-Rules export (works on local copies of any mod).

Prints (compactly): nation file keys, division_levels, competitions, per-competition type/level/year fields, stages (type, teams, rounds),
fate actions (promotion / relegation / qualification), squad_selection_rules, year-dependent fields, reserve rules.
Usage: exp009_pyramid_analysis.py export.xml [max_lines]
"""
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter

root = ET.parse(sys.argv[1]).getroot()
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 400
out = []


def p(s=""):
    out.append(s)


def val(el):
    return el.get("value") if el.get("value") is not None else ""


def brief(el, depth=0, maxd=2, keys=None):
    """one-line summaries of children"""
    parts = []
    for c in el:
        i = c.get("id") or c.tag
        if len(list(c)) == 0:
            parts.append(f"{i}={val(c)}")
        else:
            parts.append(f"{i}[{len(list(c))}]")
    return ", ".join(parts)


files = root.find("list[@id='files']")
if files is None:
    sys.exit("no files list (basic rules only)")
for fi, f in enumerate(files):
    d = {c.get("id"): c for c in f}
    ft = val(d["file_type"])
    p(f"\n### file#{fi} type={ft} " + " ".join(f"{k}={val(d[k])}" for k in ("competition", "nation", "level", "type", "year", "year_interval", "base_year", "comp_inactive") if k in d))
    if ft == "nation":
        p("top keys: " + ", ".join(sorted(d)))
        for key in ("division_levels", "competitions", "reserve_leagues", "reserve_teams", "season_update_day", "required_teams"):
            if key in d:
                kids = list(d[key])
                p(f"- {key}: {len(kids)} entries")
                for k in kids[:14]:
                    p("    " + brief(k)[:230])
        continue
    stages = d.get("stages")
    if stages is not None:
        for si, s in enumerate(stages):
            sd = {c.get("id"): c for c in s}
            p(f"  stage#{si}: " + ", ".join(f"{k}={val(v)}" for k, v in sd.items() if len(list(v)) == 0 and k in ("type", "name", "rounds", "number_rounds", "number_teams", "num_teams", "legs", "points_for_win", "extra_time", "penalties", "stage_type", "use_away_goals")) + " | keys: " + ",".join(sorted(sd))[:200])
    fa = d.get("fate_actions")
    if fa is not None and len(list(fa)):
        c = Counter()
        for a in fa:
            c[tuple(sorted((x.get("id"), val(x)) for x in a if len(list(x)) == 0 and x.get("id") in ("type", "action", "competition", "stage", "min_position", "max_position", "positions", "places")))] += 1
        for k, n in list(c.items())[:8]:
            p(f"  fate_action x{n}: {dict(k)}")
    tx = ET.tostring(f, encoding="unicode")
    sr = re.findall(r'<string id="type" value="([a-z_0-9]+)"/>\s*<string id="compare_type" value="([a-z_]+)"/>\s*<integer id="value" value="(-?\d+)"/>', tx)
    if sr:
        p("  squad_selection_rules: " + "; ".join(f"{t} {c} {v}" for t, c, v in sr[:12]))
    yrs = sorted(set(re.findall(r'id="(?:year|year_2|base_year|valid_years|start_year|end_year)" value="(\d+)"', tx)))
    if yrs:
        p("  year-valued fields: " + ",".join(yrs[:14]))
    subs = sorted(set(re.findall(r'id="subs_rules" value="([a-z_]+)"', tx)))
    if subs:
        p("  subs_rules: " + ",".join(subs))
print("\n".join(out[:LIMIT]))
