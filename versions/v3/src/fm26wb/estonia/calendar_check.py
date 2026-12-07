"""Static/arithmetical calendar check over many seasons. NOT a simulation of the FM engine.

Assumption: template dates repeat every season on the same day/month, moved to the nearest same weekday.
International windows: FIFA Men's International Match Calendar 2023-2030 (April 2026 version) for 2027-2030;
later seasons repeat that pattern (extrapolation). European dates: 2027/28 only, secondary source (Wikipedia).
"""
import datetime as dt

from ..ruleset import comp_id, items, kid, num, val
from .estonia_calendar import MONTHS, WEEKDAYS, snap_weekday

D = dt.date
FIFA = {2027: [((3, 22), (3, 30)), ((6, 7), (6, 15)), ((9, 20), (10, 5)), ((11, 8), (11, 16))],
        2028: [((3, 20), (3, 28)), ((5, 29), (6, 6)), ((9, 18), (10, 3)), ((11, 13), (11, 21))],
        2029: [((3, 19), (3, 27)), ((6, 4), (6, 12)), ((9, 24), (10, 9)), ((11, 12), (11, 20))],
        2030: [((3, 18), (3, 26)), ((6, 3), (6, 11)), ((9, 23), (10, 8)), ((11, 11), (11, 19))]}

# 2027/28 club dates (first day of each leg/matchday week), secondary source
EURO_2027 = {"qualifying": [D(2027, 7, 6), D(2027, 7, 13), D(2027, 7, 20), D(2027, 7, 27), D(2027, 8, 3), D(2027, 8, 10), D(2027, 8, 17), D(2027, 8, 24)],
             "league_phase": [D(2027, 9, 7), D(2027, 10, 12), D(2027, 10, 19), D(2027, 11, 2), D(2027, 11, 23), D(2027, 12, 7)]}


def windows(year):
    base = FIFA.get(year) or FIFA[2029 if year % 2 else 2028]
    return [(D(year, *a), D(year, *b)) for a, b in base]


def template_date(rec, season):
    """Real date of a template record in season `season`/`season+1`."""
    month = val(rec, "month")
    if month not in MONTHS:
        return None
    year = season + num(rec, "year", 2000) - 2000
    m, d = MONTHS.index(month) + 1, int(val(rec, "day_of_month"))
    try:
        date = D(year, m, d)
    except ValueError:  # 29 Feb in a non-leap year
        date = D(year, 2, 28)
    wd = val(rec, "day_of_week")
    return snap_weekday(date, wd) if wd in WEEKDAYS else date


def _spec(spec, season):
    day, month = spec.split()
    m = MONTHS.index(month) + 1
    year = season if m >= 7 else season + 1
    try:
        return D(year, m, int(day))
    except ValueError:
        return D(year, 2, 28)


def _window(a, b, season):
    """A window starting June-September belongs to the summer that opens the season."""
    month = MONTHS.index(a.split()[1]) + 1
    year = season if 6 <= month <= 12 else season + 1
    return tuple(D(year, MONTHS.index(m) + 1, min(int(d), 28 if m == "feb" else 31)) for d, m in (a.split(), b.split()))


def days(a, b, weekday):
    d = a + dt.timedelta((weekday - a.weekday()) % 7)
    while d <= b:
        yield d
        d += dt.timedelta(7)


def comp_events(rs, cid, season):
    """(schedules, playoff dates, cup match dates, draw dates) of a competition."""
    f = rs.comps[cid]
    schedules, rounds, fixtures, draws = [], [], [], []
    for s in items(f, "stages"):
        for sch in items(s, "schedule"):
            if kid(sch, "start_date") is not None:
                schedules.append((template_date(kid(sch, "start_date"), season), template_date(kid(sch, "end_date"), season)))
        for r in items(s, "rounds"):
            rounds += [template_date(kid(r, k), season) for k in ("date", "date_2") if kid(r, k) is not None and val(kid(r, k), "month")]
            dd = kid(r, "draw_date")
            if dd is not None and val(dd, "month"):
                draws.append(template_date(dd, season))
    fixtures = [template_date(r, season) for r in items(f, "fixture_dates")]
    return schedules, [d for d in rounds if d], [d for d in fixtures if d], draws


def check_season(rs, cfg, season):
    out = []
    issue = lambda sev, code, text: out.append({"severity": sev, "code": code, "text": text})
    start, end = _spec(cfg["season_window"][0], season), _spec(cfg["season_window"][1], season)
    brk = (_spec(cfg["winter_break"][0], season), _spec(cfg["winter_break"][1], season)) if "winter_break" in cfg else None
    intl = windows(season) + windows(season + 1)
    in_intl = lambda d: any(a <= d <= b for a, b in intl)
    in_break = lambda d: brk is not None and brk[0] <= d <= brk[1]
    cup_days = set()
    for c in rs.cups():
        _, rounds, fixtures, draws = comp_events(rs, c, season)
        for d in fixtures + rounds:
            cup_days.add(d)
            if not start <= d <= end:
                issue("error", "out-of-season", f"cup {c}: {d} outside {start}..{end}")
            if in_break(d):
                issue("error", "winter-break", f"cup {c}: match {d} inside the winter break")
            if in_intl(d):
                issue("warn", "cup-international", f"cup {c}: match {d} inside a FIFA window")
        if fixtures != sorted(fixtures):
            issue("error", "cup-order", f"cup {c}: rounds out of order")
        if draws and fixtures and min(draws) >= min(fixtures):
            issue("error", "draw-order", f"cup {c}: first draw not before first match")
        if season == 2027:
            for d in fixtures:
                if any(abs((d - e).days) <= 1 for e in EURO_2027["qualifying"] + EURO_2027["league_phase"]):
                    issue("warn", "cup-europe", f"cup {c}: {d} next to a European match week")
    summary = {}
    for level, c in enumerate(rs.divisions()):
        schedules, playoffs, _, _ = comp_events(rs, c, season)
        fmt = rs.format(c)
        if not schedules or fmt is None or not fmt["match_dates"]:
            issue("warn", "no-schedule", f"division {c}: no schedule or team count")
            continue
        a, b = schedules[0]
        if not start <= a < b <= end:
            issue("error", "out-of-season", f"division {c}: {a}..{b} outside the season window")
            continue
        usable = lambda d: not in_break(d) and not in_intl(d)
        weekends = [d for d in days(a, b, 5) if usable(d)]
        midweeks = [d for d in days(a, b, 2) if usable(d) and d not in cup_days]
        need = fmt["match_dates"]
        extra = max(0, need - len(weekends))
        summary[c] = {"level": level, "rounds": need, "weekends": len(weekends), "midweek_needed": extra, "free_midweeks": len(midweeks)}
        if extra > len(midweeks):
            issue("error", "not-enough-dates", f"division {c}: {need} rounds, only {len(weekends)} weekends + {len(midweeks)} midweeks")
        elif extra > 6:
            issue("warn", "congestion", f"division {c}: {extra} of {need} rounds must be midweek")
        for d in playoffs:
            if d <= b:
                issue("error", "playoff-order", f"division {c}: playoff {d} not after league end {b}")
            if d > end:
                issue("error", "out-of-season", f"division {c}: playoff {d} after season end {end}")
            if in_intl(d):
                issue("warn", "playoff-international", f"division {c}: playoff {d} inside a FIFA window")
    for league in items(rs.nation, "reserve_leagues"):
        s, e = kid(league, "start_date"), kid(league, "end_date")
        if s is not None and (val(s, "month"), val(e, "month")) != (cfg["season_window"][0].split()[1], cfg["season_window"][1].split()[1]):
            issue("error", "youth-calendar", "a youth league does not follow the season window")
    windows_cfg = [_window(a, b, season) for a, b in cfg["transfer_windows"]]
    for a, b in windows_cfg:
        if a > b:
            issue("error", "window-order", f"transfer window {a}..{b} is inverted")
    ordered = sorted(windows_cfg)
    if any(x[1] >= y[0] for x, y in zip(ordered, ordered[1:])):
        issue("error", "window-overlap", "transfer windows overlap")
    top = summary.get(rs.divisions()[0])
    if top:
        champion_known = comp_events(rs, rs.divisions()[0], season)[0][0][1]
        if champion_known >= D(season + 1, 6, 15):
            issue("error", "europe-entry", f"champion decided {champion_known}, after the first qualifying draw (about 15 June)")
    if season == 2027 and rs.divisions():
        for c in rs.select("type:super_cup"):
            for d in comp_events(rs, c, season)[2]:
                if any(abs((d - e).days) <= 1 for e in EURO_2027["qualifying"]):
                    issue("warn", "supercup-europe", f"supercup {d} clashes with a European qualifying week")
    return out, summary


def simulate(rs, cfg, first=2027, seasons=20):
    report = {"note": "static calendar arithmetic, not a game test", "seasons": [], "codes": {}}
    for season in range(first, first + seasons):
        issues, summary = check_season(rs, cfg, season)
        top = summary.get(rs.divisions()[0], {})
        report["seasons"].append({"season": f"{season}/{season + 1}", "leap": (season + 1) % 4 == 0,
                                  "top_weekends": top.get("weekends"), "top_midweek_needed": top.get("midweek_needed"),
                                  "errors": [i for i in issues if i["severity"] == "error"],
                                  "warnings": [i for i in issues if i["severity"] == "warn"]})
        for i in issues:
            key = f"{i['severity']}:{i['code']}"
            report["codes"].setdefault(key, set()).add(season)
    report["codes"] = {k: len(v) for k, v in sorted(report["codes"].items())}
    return report
