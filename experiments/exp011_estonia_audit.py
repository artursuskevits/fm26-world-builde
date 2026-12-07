"""exp011: audit an Estonia Advanced-Rules export: per competition format, money, dates, windows, fate actions.

Usage: exp011_estonia_audit.py export.xml     (read-only; prints derived facts, never copies raw XML)
"""
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
root = ET.parse(sys.argv[1]).getroot()
files = root.find("list[@id='files']")
MONTH = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def kid(e, i):
    return next((c for c in e if c.get("id") == i), None)


def v(e, i, default=None):
    c = kid(e, i)
    return default if c is None else c.get("value")


def date(e):
    if e is None:
        return None
    if e.tag == "date":
        return f"{e.get('day')}/{e.get('month')}/{e.get('year')}"
    d, m, y = v(e, "day_of_month"), v(e, "month"), v(e, "year")
    return f"{d} {m} {y}" if d else None


def money(listel):
    out = []
    for r in listel if listel is not None else []:
        vals = [(c.get("id"), c.get("value")) for c in r if len(c) == 0]
        out.append(dict(vals))
    return out


for fi, f in enumerate(files):
    ft = v(f, "file_type")
    if ft == "nation":
        print("== NATION file")
        for key in ("season_update_day",):
            e = kid(f, key)
            print(f"  {key}: {date(e)}")
        for key in ("season_windows", "transfer_windows", "start_date_rules"):
            e = kid(f, key)
            if e is None:
                continue
            print(f"  {key} ({len(e)}):")
            for r in e:
                parts = []
                for c in r:
                    if len(c) == 0 and c.get("value") is not None:
                        parts.append(f"{c.get('id')}={c.get('value')}")
                    elif c.tag == "date" or kid(c, "month") is not None:
                        parts.append(f"{c.get('id')}={date(c)}")
                print("     ", ", ".join(parts)[:220])
        continue
    comp = v(f, "competition") or "?"
    print(f"== file#{fi} comp={comp} type={v(f, 'type')} level={v(f, 'level')} year={v(f, 'year')}")
    dr = kid(f, "date_range")
    if dr is not None:
        print("  date_range:", {c.get("id"): date(c) for c in dr if c.get("id") in ("start_date", "end_date")})
    for key in ("initial_tv_money", "typical_prize_money", "parachute_money"):
        e = kid(f, key)
        if e is not None and len(e):
            print(f"  {key}: {money(e)[:6]}")
    stages = kid(f, "stages")
    for si, s in enumerate(stages if stages is not None else []):
        info = [f"type={v(s, 'type')}", f"teams={v(s, 'number_teams') or (v(s, 'minimum_number_teams'), v(s, 'maximum_number_teams'))}"]
        for k in ("number_rounds", "number_groups", "points_for_win"):
            if v(s, k) is not None:
                info.append(f"{k}={v(s, k)}")
        rounds = kid(s, "rounds")
        if rounds is not None:
            info.append(f"cup_rounds={len(rounds)}")
            ds = [date(kid(r, "date")) for r in rounds if kid(r, "date") is not None]
            if ds:
                info.append(f"first_round={ds[0]} last_round={ds[-1]}")
        text = ET.tostring(s, encoding="unicode")
        dates = re.findall(r'id="day_of_month" value="(\d+)" />\s*<string id="month" value="([a-z]+)"', text)
        if dates:
            order = sorted(dates, key=lambda x: (MONTH.get(x[1], 0), int(x[0])))
            info.append(f"dates_span={order[0][0]} {order[0][1]}..{order[-1][0]} {order[-1][1]} (n={len(dates)})")
        pm = kid(s, "prize_money")
        if pm is not None and len(pm):
            info.append(f"prize_money_entries={len(pm)} e.g. {money(pm)[:3]}")
        print(f"  stage#{si}: " + "; ".join(info))
tx = ET.tostring(files, encoding="unicode")
print("money-ish ids:", Counter(re.findall(r'id="([a-z_]*(?:money|prize|fee|tv)[a-z_]*)"', tx)).most_common(10))
