"""Command line for the generic rules tools (works with any nation's export).

  inspect_rules.py audit A.xml                structure table + static findings
  inspect_rules.py compare A.xml B.xml        match two bases level by level
  inspect_rules.py conflicts A.xml B.xml ...  overlaps of A with the others
  inspect_rules.py diff A.xml B.xml           rule-level diff (covers Advanced Rules, unlike `cli.py diff`)
  inspect_rules.py calendar CONFIG BUILT.xml  20-season static calendar check (key "calendar_B31")
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fm26wb import checks  # noqa: E402
from fm26wb.estonia import calendar_check  # noqa: E402
from fm26wb.ruleset import RuleError, RuleSet  # noqa: E402


def table(rs):
    rows = ["level | competition | name | teams | groups | match dates | up | down | playoff up/down | listed teams"]
    for level, c in enumerate(rs.divisions()):
        f = rs.format(c) if c in rs.comps else None
        if f is None:
            rows.append(f"{level} | {c} | no rules")
            continue
        teams, complete = rs.team_list(c)
        rows.append(f"{level} | {c} | {rs.name(c) or '-'} | {f['teams']} | {f['groups']} | {f['match_dates']} | {f['promotion'][0]} | "
                    f"{f['relegation'][0]} | {f['top_playoff']}/{f['bottom_playoff']} | {len(teams) if complete else 'unknown'}")
    rows.append("cups: " + ", ".join(f"{c} {rs.name(c) or ''}".strip() for c in rs.cups()))
    return "\n".join(rows)


def show(findings):
    return "\n".join(f"[{f['severity']}] {f['code']}: {f['text']}" for f in findings) or "no findings"


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    try:
        if cmd == "audit":
            rs = RuleSet(args[0])
            print(table(rs))
            print(show(checks.audit(rs)))
        elif cmd == "compare":
            a, b = RuleSet(args[0]), RuleSet(args[1])
            print("A\n" + table(a) + "\nB\n" + table(b))
            da, db = a.divisions(), b.divisions()
            for i in range(max(len(da), len(db))):
                x, y = (da[i] if i < len(da) else None), (db[i] if i < len(db) else None)
                fx, fy = x and a.format(x), y and b.format(y)
                diff = [k for k in (fx or {}) if fy and k not in ("promotion", "relegation") and fx[k] != fy[k]]
                print(f"level {i}: A={x} B={y} {'only in one base' if not (x and y) else ('differs: ' + ', '.join(diff) if diff else 'same format')}")
        elif cmd == "conflicts":
            a = RuleSet(args[0])
            for other in args[1:]:
                print(f"== {Path(other).name}")
                print(show(checks.conflicts(a, RuleSet(other))))
        elif cmd == "diff":
            a, b = RuleSet(args[0]).dump_lines(), RuleSet(args[1]).dump_lines()
            sa, sb = set(a), set(b)
            for line in a:
                if line not in sb:
                    print("- " + line)
            for line in b:
                if line not in sa:
                    print("+ " + line)
        elif cmd == "calendar":
            cfg = json.loads(Path(args[0]).read_text(encoding="utf-8"))["calendar_B31"]
            print(json.dumps(calendar_check.simulate(RuleSet(args[1]), cfg), indent=1, default=str))
        else:
            print(__doc__)
            return 2
    except RuleError as e:
        print(f"STOPPED: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
