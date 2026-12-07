"""estonia_calendar: move a spring-autumn rule set to autumn-spring.

All dated records ({day_of_month, month, year}) inside Advanced-Rules files are re-mapped monotonically:
original season [orig_start, orig_end] -> playable segments of the new season (autumn part, winter break, spring part).
Encoding (VERIFIED from Portugal export): year is an offset from base 2000; spring dates of a split season use 2001.
Day of week is preserved. Windows / season_update_day are set explicitly from the config.
Whether FM schedules fixtures, UEFA places and youth intakes correctly afterwards is PENDING (Test Rules + game).
"""
import datetime as dt
import xml.etree.ElementTree as ET

from .estonia_base import BuildError, kid, val

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WEEKDAYS = "mon tue wed thu fri sat sun".split()
REF = 2001  # non-leap reference year used for arithmetic


def _d(spec, year_offset=0):
    day, month = spec.split()
    return dt.date(REF + year_offset, MONTHS.index(month) + 1, int(day))


class Mapper:
    def __init__(self, cfg):
        self.o0, self.o1 = _d(cfg["original_season"][0]), _d(cfg["original_season"][1])
        segs = []
        for a, b in cfg["new_segments"]:
            s = _d(a, 0 if MONTHS.index(a.split()[1]) >= 6 else 1)
            e = _d(b, 0 if MONTHS.index(b.split()[1]) >= 6 else 1)
            if e <= s:
                raise BuildError(f"segment {a}..{b} is not increasing")
            segs.append((s, e))
        if any(segs[i][1] >= segs[i + 1][0] for i in range(len(segs) - 1)):
            raise BuildError("segments overlap or are out of order")
        self.segs = segs
        self.total = sum((e - s).days for s, e in segs)

    def __call__(self, date):
        if date < self.o0:  # pre-season events (supercup, cup draws) keep their lead before the start
            return self.segs[0][0] - (self.o0 - date)
        p = (date - self.o0).days / (self.o1 - self.o0).days
        p = min(max(p, 0.0), 1.0)
        x = round(p * self.total)
        for s, e in self.segs:
            n = (e - s).days
            if x <= n:
                return s + dt.timedelta(days=x)
            x -= n
        return self.segs[-1][1]


def snap_weekday(date, weekday):
    if weekday not in WEEKDAYS:
        return date
    delta = (WEEKDAYS.index(weekday) - date.weekday()) % 7
    return date + dt.timedelta(days=delta - 7 if delta > 3 else delta)


def set_date(rec, date):
    kid(rec, "day_of_month").set("value", str(date.day))
    kid(rec, "month").set("value", MONTHS[date.month - 1])
    y = kid(rec, "year")
    if y is not None:
        y.set("value", str(2000 + date.year - REF))


def dated_records(file_el):
    """Records that carry day_of_month + month + year, excluding nation-level windows (handled separately)."""
    skip = set()
    for key in ("season_windows", "transfer_windows", "season_update_day", "invalid_fixture_date_range"):
        e = kid(file_el, key)
        if e is not None:
            skip.update(e.iter())
    for r in file_el.iter():
        if r not in skip and kid(r, "month") is not None and kid(r, "day_of_month") is not None and kid(r, "year") is not None:
            yield r


def read_date(rec):
    month = val(rec, "month")
    if month not in MONTHS:
        return None
    return dt.date(REF + int(val(rec, "year")) - 2000, MONTHS.index(month) + 1, int(val(rec, "day_of_month")))


def apply(base, cfg):
    mapper = Mapper(cfg)
    report = {"moved_dates": 0, "files": 0}
    for f in base.files:
        n, prev_old, prev_new = 0, None, None
        items = [(read_date(r), r) for r in dated_records(f)]
        for d, rec in sorted((i for i in items if i[0]), key=lambda i: i[0]):
            new = snap_weekday(mapper(d.replace(year=REF)), val(rec, "day_of_week"))
            # weekday snapping must not reorder events (e.g. two playoff legs a few days apart)
            while prev_old is not None and d > prev_old and new <= prev_new:
                new += dt.timedelta(days=7)
            set_date(rec, new)
            prev_old, prev_new = d, new
            n += 1
        report["moved_dates"] += n
        report["files"] += bool(n)
        yr = kid(f, "year")
        if yr is not None and val(f, "file_type") != "nation" and yr.get("value") == "2025":
            report.setdefault("year_2025_files_kept", 0)
            report["year_2025_files_kept"] += 1
    nation = base.nation
    sud = kid(nation, "season_update_day")
    if sud is not None:
        day, month = cfg["season_update_day"].split()
        kid(sud, "day_of_month").set("value", day)
        kid(sud, "month").set("value", month)
    for key, wanted in (("season_windows", [cfg["season_window"]]), ("transfer_windows", cfg["transfer_windows"])):
        windows = kid(nation, key)
        if windows is None:
            continue
        if len(windows) != len(wanted):
            raise BuildError(f"{key}: baseline has {len(windows)} entries, config provides {len(wanted)}")
        for rec, (a, b) in zip(windows, wanted):
            for field, spec in (("start_date", a), ("end_date", b)):
                target = kid(rec, field)
                day, month = spec.split()
                kid(target, "day_of_month").set("value", day)
                kid(target, "month").set("value", month)
                y = kid(target, "year")
                if y is not None:
                    # a season window crosses the new year; transfer windows keep their own calendar year offset
                    y.set("value", "2001" if key == "season_windows" and field == "end_date" else "2000")
    report["winter_break"] = _winter_break(nation, cfg)
    report["date_ranges"] = _season_ranges(base, cfg)
    report["reserve_leagues"] = _reserve_leagues(nation, cfg)
    report["basic_rules"] = _basic_rules(base, cfg)
    return report


def _winter_break(nation, cfg):
    """League schedules only have start/end, so a break needs an explicit invalid_fixture_date_range
    (structure copied from a real autumn-spring editor export)."""
    if "winter_break" not in cfg:
        return False
    old = kid(nation, "invalid_fixture_date_range")
    if old is not None:
        nation.remove(old)
    holder = ET.SubElement(nation, "list", {"id": "invalid_fixture_date_range"})
    rec = ET.SubElement(holder, "record")
    ET.SubElement(rec, "string", {"id": "type", "value": "all_domestic_matches"})
    for field, fourcc, spec in (("start_date", "1937007732", cfg["winter_break"][0]), ("end_date", "1701733492", cfg["winter_break"][1])):
        day, month = spec.split()
        d = ET.SubElement(rec, "record", {"id": field})
        ET.SubElement(d, "unsigned", {"id": "id", "value": fourcc})
        ET.SubElement(d, "null", {"id": "day_of_week"})
        ET.SubElement(d, "integer", {"id": "day_of_month", "value": day})
        ET.SubElement(d, "string", {"id": "month", "value": month})
        ET.SubElement(d, "integer", {"id": "year", "value": "2000" if MONTHS.index(month) >= 6 else "2001"})
    return True


def _set_day_month(el, spec):
    day, month = spec.split()
    kid(el, "day_of_month").set("value", day)
    kid(el, "month").set("value", month)
    weekday = kid(el, "day_of_week")
    if weekday is not None and weekday.get("value"):
        weekday.set("value", "")


def _season_ranges(base, cfg):
    """Competition date_range: split season ends in the following year (encoding seen in autumn-spring exports)."""
    n = 0
    for f in base.files:
        rng = kid(f, "date_range")
        if rng is None:
            continue
        for key, value in (("start_month", cfg["season_window"][0].split()[1]), ("start_year_offset", "0"),
                           ("end_month", cfg["season_window"][1].split()[1]), ("end_year_offset", "1")):
            kid(rng, key).set("value", value)
        n += 1
    return n


def _reserve_leagues(nation, cfg):
    """Youth shadow leagues carry their own start/end dates (no year field)."""
    leagues = kid(nation, "reserve_leagues")
    for league in (leagues if leagues is not None else []):
        _set_day_month(kid(league, "start_date"), cfg["season_window"][0])
        _set_day_month(kid(league, "end_date"), cfg["season_window"][1])
    return 0 if leagues is None else len(leagues)


def _basic_rules(base, cfg):
    """Keep the basic nation rules (rule_group) consistent with the advanced ones."""
    group = kid(base.root, "rule_group")
    if group is None:
        return False
    if kid(group, "season_update_day") is not None:
        _set_day_month(kid(group, "season_update_day"), cfg["season_update_day"])
    windows = kid(group, "transfer_windows")
    if windows is not None:
        if len(windows) != len(cfg["transfer_windows"]):
            raise BuildError("rule_group transfer_windows do not match the config")
        for rec, (a, b) in zip(windows, cfg["transfer_windows"]):
            _set_day_month(kid(rec, "start_date"), a)
            _set_day_month(kid(rec, "end_date"), b)
    return True
