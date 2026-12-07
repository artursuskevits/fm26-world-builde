"""Estonia build pipeline: one baseline export + selected modules -> ONE XML, plus static checks and a manifest.

Usage: py -3.14 -I src/fm26wb/estonia/build.py CONFIG.json OUT.xml [--modules registration:D,calendar:B31,economy,club]
                                                                 [--baseline FILE.xml]
Relative paths in the config are resolved against the project root. Output derived from a third-party base stays local.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(ROOT / "src"))
from fm26wb import checks as static  # noqa: E402
from fm26wb.estonia import custom_club, estonia_calendar, estonia_economy, estonia_registration  # noqa: E402
from fm26wb.estonia.estonia_base import Base, BuildError, sha256  # noqa: E402
from fm26wb.ruleset import RuleError  # noqa: E402


def resolve(p):
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def checks(base):
    """Static error texts only. Passing is NOT a Test Rules pass and NOT a game test."""
    return [f["text"] for f in static.integrity(base) + static.pyramid(base) if f["severity"] == "error"]


def run(config, out, modules):
    base = Base(resolve(config["baseline"]))
    if len({m.partition(":")[0] for m in modules}) != len(modules):
        raise BuildError("the same module was requested twice")
    report = {"baseline_sha256": sha256(base.path), "modules": modules, "editor_test_rules": "NOT RUN", "game_test": "NOT RUN"}
    before = checks(base)
    changed = False
    # fixed order, so the same selection always gives the same file
    order = ["registration", "calendar", "economy", "club"]
    unknown = [m for m in modules if m.partition(":")[0] not in order]
    if unknown:
        raise BuildError(f"unknown module {unknown[0]}")
    for m in sorted(modules, key=lambda m: order.index(m.partition(":")[0])):
        name, _, arg = m.partition(":")
        if name == "registration":
            report[m] = estonia_registration.apply(base, config["registration_variants"][arg])
        elif name == "calendar":
            if base.is_split_season():
                raise BuildError("baseline already has a split (autumn-spring) season: calendar patch would be applied twice")
            report[m] = estonia_calendar.apply(base, config["calendar_" + arg if arg else "calendar"])
        elif name == "economy":
            report[m] = estonia_economy.apply(base, config["economy"])
        elif name == "club":
            report[m] = custom_club.apply(base, config["custom_club"])
        changed = changed or "skipped" not in report[m]
    if changed:
        report["verification_marks_removed"] = base.strip_verification()
    base.write(out)
    after = Base(out)
    report["problems"] = checks(after)
    report["new_problems"] = [p for p in report["problems"] if p not in before]
    old, new = set(Base(resolve(config["baseline"])).dump_lines()), set(after.dump_lines())
    report["rule_lines_added"], report["rule_lines_removed"] = len(new - old), len(old - new)
    report["output_sha256"] = sha256(out)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("out")
    ap.add_argument("--modules", default="")
    ap.add_argument("--baseline")
    a = ap.parse_args(argv)
    try:
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
        if a.baseline:
            cfg["baseline"] = str(Path(a.baseline).resolve())
        rep = run(cfg, a.out, [m for m in a.modules.split(",") if m])
    except (BuildError, RuleError, KeyError, json.JSONDecodeError) as e:
        sys.exit(f"BUILD STOPPED: {e!r}" if isinstance(e, KeyError) else f"BUILD STOPPED: {e}")
    Path(a.out).with_suffix(".build.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
